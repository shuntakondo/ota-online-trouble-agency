"""AI endpoints: ad-hoc triage preview and the streaming copilot chat."""

from __future__ import annotations

import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from .. import ai, crud
from ..config import get_settings
from ..database import get_db
from ..schemas import ChatRequest, TriageRequest, TriageResult

router = APIRouter(prefix="/api/ai", tags=["ai"])
settings = get_settings()


@router.get("/status")
async def ai_status():
    return {
        "enabled": settings.ai_enabled,
        "provider": settings.ai_provider,
        "model": settings.ai_model,
    }


@router.post("/triage", response_model=TriageResult)
async def triage_preview(payload: TriageRequest):
    if not settings.ai_enabled:
        raise HTTPException(status_code=503, detail="AI features require ANTHROPIC_API_KEY.")
    if not payload.title:
        raise HTTPException(status_code=422, detail="A title is required for triage.")
    try:
        result = await ai.triage(payload.title, payload.description or "")
    except ai.AIUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return TriageResult(**result)


@router.post("/chat")
async def chat(payload: ChatRequest, db: AsyncSession = Depends(get_db)):
    if not settings.ai_enabled:
        raise HTTPException(status_code=503, detail="AI features require ANTHROPIC_API_KEY.")

    context = None
    if payload.incident_id:
        incident = await crud.get_incident(db, payload.incident_id)
        if incident:
            context = (
                f"{incident.reference}: {incident.title}\n"
                f"Severity: {incident.severity} | Status: {incident.status}\n"
                f"Service: {incident.service.name if incident.service else 'n/a'}\n"
                f"Impact: {incident.impact or 'n/a'}\n"
                f"Description: {incident.description or 'n/a'}\n"
                f"Recent activity:\n"
                + "\n".join(f"- [{e.kind}] {e.author}: {e.body}" for e in incident.events[-8:])
            )

    messages = [m.model_dump() for m in payload.messages]

    async def event_stream() -> AsyncIterator[bytes]:
        try:
            async for chunk in ai.chat_stream(messages, context):
                yield f"data: {json.dumps({'text': chunk})}\n\n".encode("utf-8")
        except ai.AIUnavailable as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n".encode("utf-8")
        except Exception as exc:  # noqa: BLE001 — surface streaming errors to the client
            yield f"data: {json.dumps({'error': f'AI error: {exc}'})}\n\n".encode("utf-8")
        yield b"data: {\"done\": true}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
