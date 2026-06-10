"""Claude (Fable 5) integration: AI triage, copilot chat, and postmortems.

All functions raise ``AIUnavailable`` when ``ANTHROPIC_API_KEY`` is not set, so
the rest of the platform keeps working without an API key.
"""

from __future__ import annotations

import json
from typing import AsyncIterator, Dict, List, Optional

from .config import get_settings

settings = get_settings()


class AIUnavailable(RuntimeError):
    """Raised when AI features are requested but no API key is configured."""


def _client():
    if not settings.ai_enabled:
        raise AIUnavailable(
            "AI features require ANTHROPIC_API_KEY. Set it in backend/.env to enable triage, "
            "the copilot, and postmortem generation."
        )
    # Imported lazily so the app boots even if `anthropic` is not installed.
    from anthropic import AsyncAnthropic

    return AsyncAnthropic(api_key=settings.anthropic_api_key)


TRIAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "severity": {
            "type": "string",
            "enum": ["SEV1", "SEV2", "SEV3", "SEV4"],
            "description": "SEV1 = full outage / data loss, SEV2 = major degradation, "
            "SEV3 = minor / partial, SEV4 = cosmetic or low impact.",
        },
        "category": {
            "type": "string",
            "description": "Short category, e.g. 'Database', 'Networking', 'Auth', 'Third-party'.",
        },
        "summary": {"type": "string", "description": "One or two sentence operator-facing summary."},
        "suggested_actions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Concrete first-responder steps, ordered.",
        },
        "likely_root_causes": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Plausible root causes to investigate.",
        },
        "confidence": {
            "type": "number",
            "description": "Confidence in this triage from 0 to 1.",
        },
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

TRIAGE_SYSTEM = (
    "You are the triage engine for an online trouble agency (an incident-response "
    "operations desk). Given a raw incident report, classify its severity, categorize it, "
    "summarize it for an on-call operator, and propose concrete first-responder actions and "
    "likely root causes. Be decisive and practical. Severity guidance: SEV1 = complete outage, "
    "data loss, or security breach; SEV2 = major functionality broken for many users; "
    "SEV3 = partial or minor degradation; SEV4 = cosmetic or negligible impact."
)


async def triage(title: str, description: str = "") -> Dict:
    """Run structured AI triage. Returns a dict matching the TriageResult schema."""
    client = _client()
    user = f"Incident title: {title}\n\nDetails:\n{description or '(no additional details provided)'}"
    response = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1024,
        system=TRIAGE_SYSTEM,
        output_config={"format": {"type": "json_schema", "schema": TRIAGE_SCHEMA}},
        messages=[{"role": "user", "content": user}],
    )
    text = next((b.text for b in response.content if b.type == "text"), "{}")
    data = json.loads(text)
    # Clamp confidence into [0, 1] defensively.
    try:
        data["confidence"] = max(0.0, min(1.0, float(data.get("confidence", 0.5))))
    except (TypeError, ValueError):
        data["confidence"] = 0.5
    return data


POSTMORTEM_SYSTEM = (
    "You are a staff site-reliability engineer writing a blameless postmortem for an online "
    "trouble agency. Use clear, factual language and a constructive, blameless tone. Output "
    "GitHub-flavored Markdown with these sections: '## Summary', '## Impact', '## Timeline', "
    "'## Root Cause', '## Resolution', '## Action Items' (as a checklist), and "
    "'## Lessons Learned'. Keep it concise and specific to the data provided."
)


async def generate_postmortem(incident: Dict, events: List[Dict]) -> str:
    """Generate a blameless postmortem draft in Markdown."""
    client = _client()
    timeline = "\n".join(
        f"- {e.get('created_at')} [{e.get('kind')}] {e.get('author')}: {e.get('body')}"
        for e in events
    )
    user = (
        f"Incident {incident.get('reference')}: {incident.get('title')}\n"
        f"Severity: {incident.get('severity')} | Status: {incident.get('status')}\n"
        f"Service: {incident.get('service_name') or 'n/a'}\n"
        f"Impact: {incident.get('impact') or 'n/a'}\n"
        f"Description: {incident.get('description') or 'n/a'}\n\n"
        f"Timeline:\n{timeline or '(no timeline events)'}"
    )
    chunks: List[str] = []
    async with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=4000,
        thinking={"type": "adaptive"},
        system=POSTMORTEM_SYSTEM,
        messages=[{"role": "user", "content": user}],
    ) as stream:
        async for text in stream.text_stream:
            chunks.append(text)
    return "".join(chunks).strip()


COPILOT_SYSTEM = (
    "You are OTA Copilot, the AI assistant inside an online trouble agency — an incident-response "
    "operations platform. You help on-call operators triage, investigate, and resolve incidents. "
    "Be concise and action-oriented. When given incident context, ground your answers in it. "
    "Offer concrete next steps, likely causes, and mitigation ideas. If asked for runbooks or "
    "communications (status-page updates, customer messages), produce ready-to-use drafts."
)


async def chat_stream(
    messages: List[Dict[str, str]], context: Optional[str] = None
) -> AsyncIterator[str]:
    """Stream a copilot response token-by-token for Server-Sent Events."""
    client = _client()
    system = COPILOT_SYSTEM
    if context:
        system = f"{COPILOT_SYSTEM}\n\nActive incident context:\n{context}"

    api_messages = [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m.get("content")
    ]
    if not api_messages:
        api_messages = [{"role": "user", "content": "How can you help me with this incident?"}]

    async with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=2048,
        system=system,
        messages=api_messages,
    ) as stream:
        async for text in stream.text_stream:
            yield text
