"""Incident endpoints: CRUD, timeline comments, AI triage, and postmortems."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from .. import ai, crud
from ..config import get_settings
from ..database import get_db
from ..models import Severity
from ..schemas import (
    CommentCreate,
    IncidentCreate,
    IncidentDetail,
    IncidentRead,
    IncidentUpdate,
    PostmortemResponse,
    TimelineEventRead,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"])
settings = get_settings()


async def _detail(db: AsyncSession, incident) -> IncidentDetail:
    candidates = await crud.list_incidents(db)
    similar = crud.similar_incidents(incident, candidates)
    return crud.to_incident_detail(incident, similar)


@router.get("", response_model=List[IncidentRead])
async def list_incidents(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    service_id: Optional[int] = None,
    open_only: bool = False,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    incidents = await crud.list_incidents(
        db, status=status, severity=severity, service_id=service_id, open_only=open_only, search=search
    )
    return [crud.to_incident_read(i) for i in incidents]


@router.post("", response_model=IncidentDetail, status_code=201)
async def create_incident(payload: IncidentCreate, db: AsyncSession = Depends(get_db)):
    incident = await crud.create_incident(db, payload)
    if payload.auto_triage and settings.ai_enabled:
        try:
            result = await ai.triage(payload.title, payload.description)
            incident.severity = Severity(result["severity"]).value
            await crud.set_ai_triage(db, incident, result)
        except Exception:  # noqa: BLE001 — triage is best-effort on creation
            pass
    incident = await crud.get_incident(db, incident.id)
    return await _detail(db, incident)


@router.get("/{incident_id}", response_model=IncidentDetail)
async def get_incident(incident_id: int, db: AsyncSession = Depends(get_db)):
    incident = await crud.get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return await _detail(db, incident)


@router.patch("/{incident_id}", response_model=IncidentDetail)
async def update_incident(
    incident_id: int, payload: IncidentUpdate, db: AsyncSession = Depends(get_db)
):
    incident = await crud.get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    await crud.update_incident(db, incident, payload)
    incident = await crud.get_incident(db, incident_id)
    return await _detail(db, incident)


@router.post("/{incident_id}/comments", response_model=TimelineEventRead, status_code=201)
async def add_comment(
    incident_id: int, payload: CommentCreate, db: AsyncSession = Depends(get_db)
):
    incident = await crud.get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    event = await crud.add_comment(db, incident, payload)
    return TimelineEventRead.model_validate(event)


@router.post("/{incident_id}/triage", response_model=IncidentDetail)
async def triage_incident(incident_id: int, db: AsyncSession = Depends(get_db)):
    incident = await crud.get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if not settings.ai_enabled:
        raise HTTPException(status_code=503, detail="AI features require ANTHROPIC_API_KEY.")
    try:
        result = await ai.triage(incident.title, incident.description)
    except ai.AIUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    await crud.set_ai_triage(db, incident, result)
    incident = await crud.get_incident(db, incident_id)
    return await _detail(db, incident)


@router.post("/{incident_id}/postmortem", response_model=PostmortemResponse)
async def generate_postmortem(incident_id: int, db: AsyncSession = Depends(get_db)):
    incident = await crud.get_incident(db, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if not settings.ai_enabled:
        raise HTTPException(status_code=503, detail="AI features require ANTHROPIC_API_KEY.")
    payload = {
        "reference": incident.reference,
        "title": incident.title,
        "severity": incident.severity,
        "status": incident.status,
        "impact": incident.impact,
        "description": incident.description,
        "service_name": incident.service.name if incident.service else None,
    }
    events = [
        {
            "created_at": e.created_at.isoformat(),
            "kind": e.kind,
            "author": e.author,
            "body": e.body,
        }
        for e in incident.events
    ]
    try:
        text = await ai.generate_postmortem(payload, events)
    except ai.AIUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    await crud.set_postmortem(db, incident, text)
    return PostmortemResponse(incident_id=incident.id, postmortem=text)
