"""Pluggable AI provider: triage, copilot chat, and postmortems.

Providers (set ``AI_PROVIDER``):
  - ``ollama``    — free, local, no key (default). OpenAI-compatible endpoint.
  - ``openai``    — any OpenAI-compatible API (Groq / OpenRouter / Gemini / ...).
  - ``anthropic`` — Claude via the Anthropic SDK.

All functions raise ``AIUnavailable`` when the configured provider isn't usable,
so the rest of the platform keeps working without AI.
"""

from __future__ import annotations

import json
from typing import AsyncIterator, Dict, List, Optional

from .config import get_settings

settings = get_settings()


class AIUnavailable(RuntimeError):
    """Raised when AI features are requested but the provider isn't usable."""


# --------------------------------------------------------------------------- #
# Clients
# --------------------------------------------------------------------------- #


def _openai_client():
    """An AsyncOpenAI client pointed at Ollama or any OpenAI-compatible API."""
    from openai import AsyncOpenAI

    if settings.ai_provider == "ollama":
        # Ollama needs no real key; any non-empty string works.
        return AsyncOpenAI(base_url=settings.ollama_base_url, api_key="ollama")
    if settings.ai_provider == "openai":
        if not settings.openai_api_key:
            raise AIUnavailable(
                "Set OPENAI_API_KEY (and OPENAI_BASE_URL for a free provider like Groq) to enable AI."
            )
        return AsyncOpenAI(
            base_url=settings.openai_base_url or None, api_key=settings.openai_api_key
        )
    raise AIUnavailable(f"Provider '{settings.ai_provider}' is not OpenAI-compatible.")


def _anthropic_client():
    if not settings.anthropic_api_key:
        raise AIUnavailable("Set ANTHROPIC_API_KEY to use the Anthropic provider.")
    from anthropic import AsyncAnthropic

    return AsyncAnthropic(api_key=settings.anthropic_api_key)


def _connection_error(exc: Exception) -> AIUnavailable:
    hint = (
        "Is Ollama running? Start it with `ollama serve` and `ollama pull "
        f"{settings.ollama_model}`."
        if settings.ai_provider == "ollama"
        else "Check the provider URL/key."
    )
    return AIUnavailable(f"Cannot reach the AI provider. {hint} ({exc})")


# --------------------------------------------------------------------------- #
# Prompts & schema
# --------------------------------------------------------------------------- #

TRIAGE_SYSTEM = (
    "You are the triage engine for an online trouble agency (an incident-response "
    "operations desk). Given a raw incident report, classify its severity, categorize it, "
    "summarize it for an on-call operator, and propose concrete first-responder actions and "
    "likely root causes. Be decisive and practical. Severity guidance: SEV1 = complete outage, "
    "data loss, or security breach; SEV2 = major functionality broken for many users; "
    "SEV3 = partial or minor degradation; SEV4 = cosmetic or negligible impact."
)

TRIAGE_JSON_HINT = (
    'Respond with ONLY a JSON object, no prose, with exactly these keys:\n'
    '{\n'
    '  "severity": "SEV1" | "SEV2" | "SEV3" | "SEV4",\n'
    '  "category": string,                       // e.g. "Database", "Networking", "Auth"\n'
    '  "summary": string,                        // 1-2 sentence operator summary\n'
    '  "suggested_actions": string[],            // ordered first-responder steps\n'
    '  "likely_root_causes": string[],           // causes to investigate\n'
    '  "confidence": number                      // 0..1\n'
    '}'
)

TRIAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "severity": {"type": "string", "enum": ["SEV1", "SEV2", "SEV3", "SEV4"]},
        "category": {"type": "string"},
        "summary": {"type": "string"},
        "suggested_actions": {"type": "array", "items": {"type": "string"}},
        "likely_root_causes": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
    },
    "required": [
        "severity",
        "category",
        "summary",
        "suggested_actions",
        "likely_root_causes",
        "confidence",
    ],
    "additionalProperties": False,
}

POSTMORTEM_SYSTEM = (
    "You are a staff site-reliability engineer writing a blameless postmortem for an online "
    "trouble agency. Use clear, factual language and a constructive, blameless tone. Output "
    "GitHub-flavored Markdown with these sections: '## Summary', '## Impact', '## Timeline', "
    "'## Root Cause', '## Resolution', '## Action Items' (as a checklist), and "
    "'## Lessons Learned'. Keep it concise and specific to the data provided."
)

COPILOT_SYSTEM = (
    "You are OTA Copilot, the AI assistant inside an online trouble agency — an incident-response "
    "operations platform. You help on-call operators triage, investigate, and resolve incidents. "
    "Be concise and action-oriented. When given incident context, ground your answers in it. "
    "Offer concrete next steps, likely causes, and mitigation ideas. If asked for runbooks or "
    "communications (status-page updates, customer messages), produce ready-to-use drafts."
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _extract_json(text: str) -> Dict:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    return json.loads(text)


def _coerce_triage(data: Dict) -> Dict:
    severity = str(data.get("severity", "SEV3")).upper()
    if severity not in {"SEV1", "SEV2", "SEV3", "SEV4"}:
        severity = "SEV3"

    def _as_list(v):
        if isinstance(v, list):
            return [str(x) for x in v if str(x).strip()]
        if isinstance(v, str) and v.strip():
            return [v.strip()]
        return []

    try:
        confidence = max(0.0, min(1.0, float(data.get("confidence", 0.6))))
    except (TypeError, ValueError):
        confidence = 0.6

    return {
        "severity": severity,
        "category": str(data.get("category") or "Uncategorized"),
        "summary": str(data.get("summary") or "No summary produced."),
        "suggested_actions": _as_list(data.get("suggested_actions")) or ["Investigate and gather more signal."],
        "likely_root_causes": _as_list(data.get("likely_root_causes")),
        "confidence": confidence,
    }


def _triage_user_prompt(title: str, description: str) -> str:
    return f"Incident title: {title}\n\nDetails:\n{description or '(no additional details provided)'}"


# --------------------------------------------------------------------------- #
# Triage
# --------------------------------------------------------------------------- #


async def triage(title: str, description: str = "") -> Dict:
    if settings.ai_provider == "anthropic":
        return await _triage_anthropic(title, description)
    return await _triage_openai(title, description)


async def _triage_openai(title: str, description: str) -> Dict:
    client = _openai_client()
    system = f"{TRIAGE_SYSTEM}\n\n{TRIAGE_JSON_HINT}"
    try:
        resp = await client.chat.completions.create(
            model=settings.ai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": _triage_user_prompt(title, description)},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=900,
        )
    except Exception as exc:  # noqa: BLE001
        raise _connection_error(exc)
    text = resp.choices[0].message.content or "{}"
    return _coerce_triage(_extract_json(text))


async def _triage_anthropic(title: str, description: str) -> Dict:
    client = _anthropic_client()
    resp = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1024,
        system=TRIAGE_SYSTEM,
        output_config={"format": {"type": "json_schema", "schema": TRIAGE_SCHEMA}},
        messages=[{"role": "user", "content": _triage_user_prompt(title, description)}],
    )
    text = next((b.text for b in resp.content if b.type == "text"), "{}")
    return _coerce_triage(_extract_json(text))


# --------------------------------------------------------------------------- #
# Postmortem
# --------------------------------------------------------------------------- #


def _postmortem_user_prompt(incident: Dict, events: List[Dict]) -> str:
    timeline = "\n".join(
        f"- {e.get('created_at')} [{e.get('kind')}] {e.get('author')}: {e.get('body')}"
        for e in events
    )
    return (
        f"Incident {incident.get('reference')}: {incident.get('title')}\n"
        f"Severity: {incident.get('severity')} | Status: {incident.get('status')}\n"
        f"Service: {incident.get('service_name') or 'n/a'}\n"
        f"Impact: {incident.get('impact') or 'n/a'}\n"
        f"Description: {incident.get('description') or 'n/a'}\n\n"
        f"Timeline:\n{timeline or '(no timeline events)'}"
    )


async def generate_postmortem(incident: Dict, events: List[Dict]) -> str:
    if settings.ai_provider == "anthropic":
        return await _postmortem_anthropic(incident, events)
    client = _openai_client()
    try:
        resp = await client.chat.completions.create(
            model=settings.ai_model,
            messages=[
                {"role": "system", "content": POSTMORTEM_SYSTEM},
                {"role": "user", "content": _postmortem_user_prompt(incident, events)},
            ],
            temperature=0.4,
            max_tokens=2000,
        )
    except Exception as exc:  # noqa: BLE001
        raise _connection_error(exc)
    return (resp.choices[0].message.content or "").strip()


async def _postmortem_anthropic(incident: Dict, events: List[Dict]) -> str:
    client = _anthropic_client()
    chunks: List[str] = []
    async with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=4000,
        thinking={"type": "adaptive"},
        system=POSTMORTEM_SYSTEM,
        messages=[{"role": "user", "content": _postmortem_user_prompt(incident, events)}],
    ) as stream:
        async for text in stream.text_stream:
            chunks.append(text)
    return "".join(chunks).strip()


# --------------------------------------------------------------------------- #
# Copilot chat (streaming)
# --------------------------------------------------------------------------- #


async def chat_stream(
    messages: List[Dict[str, str]], context: Optional[str] = None
) -> AsyncIterator[str]:
    system = COPILOT_SYSTEM
    if context:
        system = f"{COPILOT_SYSTEM}\n\nActive incident context:\n{context}"

    valid = [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m.get("content")
    ]
    if not valid:
        valid = [{"role": "user", "content": "How can you help me with this incident?"}]

    if settings.ai_provider == "anthropic":
        async for text in _chat_anthropic(system, valid):
            yield text
        return

    client = _openai_client()
    try:
        stream = await client.chat.completions.create(
            model=settings.ai_model,
            messages=[{"role": "system", "content": system}, *valid],
            stream=True,
            temperature=0.4,
            max_tokens=1024,
        )
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
    except Exception as exc:  # noqa: BLE001
        raise _connection_error(exc)


async def _chat_anthropic(system: str, messages: List[Dict[str, str]]) -> AsyncIterator[str]:
    client = _anthropic_client()
    async with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=2048,
        system=system,
        messages=messages,
    ) as stream:
        async for text in stream.text_stream:
            yield text
