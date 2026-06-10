"""Data-access and business logic: incidents, timeline, services, and metrics."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from . import sla
from .models import (
    Incident,
    IncidentStatus,
    OPEN_STATUSES,
    Service,
    Severity,
    TimelineEvent,
    TimelineKind,
    utcnow,
)
from .schemas import (
    CommentCreate,
    IncidentCreate,
    IncidentDetail,
    IncidentRead,
    IncidentUpdate,
    ServiceCreate,
    ServiceRead,
    ServiceSummary,
    SimilarIncident,
    SlaInfo,
    StatsResponse,
    TimelineEventRead,
    TrendPoint,
)

OPEN_STATUS_VALUES = {s.value for s in OPEN_STATUSES}


# --------------------------------------------------------------------------- #
# Services
# --------------------------------------------------------------------------- #


async def list_services(db: AsyncSession) -> List[ServiceRead]:
    services = (await db.execute(select(Service).order_by(Service.name))).scalars().all()
    incidents = (await db.execute(select(Incident))).scalars().all()
    open_counts: Dict[int, int] = defaultdict(int)
    for inc in incidents:
        if inc.service_id and inc.status in OPEN_STATUS_VALUES:
            open_counts[inc.service_id] += 1
    out: List[ServiceRead] = []
    for s in services:
        read = ServiceRead.model_validate(s)
        read.open_incident_count = open_counts.get(s.id, 0)
        out.append(read)
    return out


async def create_service(db: AsyncSession, data: ServiceCreate) -> Service:
    service = Service(
        name=data.name,
        description=data.description,
        status=data.status.value,
        owner=data.owner,
    )
    db.add(service)
    await db.commit()
    await db.refresh(service)
    return service


# --------------------------------------------------------------------------- #
# Incidents
# --------------------------------------------------------------------------- #


async def list_incidents(
    db: AsyncSession,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    service_id: Optional[int] = None,
    open_only: bool = False,
    search: Optional[str] = None,
) -> List[Incident]:
    stmt = (
        select(Incident)
        .options(selectinload(Incident.service))
        .order_by(Incident.created_at.desc())
    )
    if status:
        stmt = stmt.where(Incident.status == status)
    if severity:
        stmt = stmt.where(Incident.severity == severity)
    if service_id:
        stmt = stmt.where(Incident.service_id == service_id)
    if open_only:
        stmt = stmt.where(Incident.status.in_(OPEN_STATUS_VALUES))
    incidents = (await db.execute(stmt)).scalars().all()
    if search:
        needle = search.lower()
        incidents = [i for i in incidents if needle in i.title.lower() or needle in (i.description or "").lower()]
    return incidents


async def get_incident(db: AsyncSession, incident_id: int) -> Optional[Incident]:
    stmt = (
        select(Incident)
        .where(Incident.id == incident_id)
        .options(selectinload(Incident.service), selectinload(Incident.events))
    )
    return (await db.execute(stmt)).scalars().first()


async def create_incident(db: AsyncSession, data: IncidentCreate) -> Incident:
    incident = Incident(
        title=data.title,
        description=data.description,
        impact=data.impact,
        severity=data.severity.value,
        source=data.source.value,
        service_id=data.service_id,
        assignee=data.assignee,
        reporter=data.reporter,
        tags=list(data.tags),
    )
    # If an assignee is set at creation, treat it as acknowledged.
    if data.assignee:
        incident.acknowledged_at = utcnow()
    db.add(incident)
    await db.commit()
    await db.refresh(incident)

    db.add(
        TimelineEvent(
            incident_id=incident.id,
            kind=TimelineKind.CREATED.value,
            author=data.reporter or "system",
            body=f"Incident opened at {data.severity.value} from {data.source.value}.",
        )
    )
    await db.commit()
    return incident


async def update_incident(db: AsyncSession, incident: Incident, data: IncidentUpdate) -> Incident:
    actor = data.actor or "operator"
    events: List[TimelineEvent] = []

    if data.title is not None:
        incident.title = data.title
    if data.description is not None:
        incident.description = data.description
    if data.impact is not None:
        incident.impact = data.impact
    if data.service_id is not None:
        incident.service_id = data.service_id
    if data.tags is not None:
        incident.tags = list(data.tags)

    if data.assignee is not None and data.assignee != incident.assignee:
        incident.assignee = data.assignee
        events.append(_event(incident.id, TimelineKind.ASSIGNMENT, actor, f"Assigned to {data.assignee}."))
        if incident.acknowledged_at is None:
            incident.acknowledged_at = utcnow()

    if data.severity is not None and data.severity.value != incident.severity:
        old = incident.severity
        incident.severity = data.severity.value
        events.append(
            _event(
                incident.id,
                TimelineKind.SEVERITY_CHANGE,
                actor,
                f"Severity changed {old} -> {data.severity.value}.",
            )
        )

    if data.status is not None and data.status.value != incident.status:
        old = incident.status
        incident.status = data.status.value
        # Leaving triage acknowledges the incident.
        if old == IncidentStatus.TRIAGE.value and incident.acknowledged_at is None:
            incident.acknowledged_at = utcnow()
        # Resolution / re-open timestamps.
        if data.status in (IncidentStatus.RESOLVED, IncidentStatus.CLOSED):
            if incident.resolved_at is None:
                incident.resolved_at = utcnow()
            events.append(
                _event(incident.id, TimelineKind.RESOLVED, actor, f"Incident {data.status.value}.")
            )
        else:
            incident.resolved_at = None
            events.append(
                _event(
                    incident.id,
                    TimelineKind.STATUS_CHANGE,
                    actor,
                    f"Status changed {old} -> {data.status.value}.",
                )
            )

    for ev in events:
        db.add(ev)
    await db.commit()
    await db.refresh(incident)
    return incident


async def add_comment(db: AsyncSession, incident: Incident, comment: CommentCreate) -> TimelineEvent:
    event = _event(incident.id, TimelineKind.COMMENT, comment.author, comment.body)
    db.add(event)
    incident.updated_at = utcnow()
    await db.commit()
    await db.refresh(event)
    return event


async def set_ai_triage(db: AsyncSession, incident: Incident, triage: Dict) -> Incident:
    incident.ai_triage = triage
    db.add(
        _event(
            incident.id,
            TimelineKind.AI_TRIAGE,
            "OTA Copilot",
            f"AI triage: {triage.get('severity')} · {triage.get('category')} — {triage.get('summary')}",
            meta=triage,
        )
    )
    await db.commit()
    await db.refresh(incident)
    return incident


async def set_postmortem(db: AsyncSession, incident: Incident, text: str) -> Incident:
    incident.postmortem = text
    db.add(
        _event(
            incident.id,
            TimelineKind.POSTMORTEM,
            "OTA Copilot",
            "AI generated a postmortem draft.",
        )
    )
    await db.commit()
    await db.refresh(incident)
    return incident


def _event(incident_id: int, kind: TimelineKind, author: str, body: str, meta: Optional[Dict] = None) -> TimelineEvent:
    return TimelineEvent(
        incident_id=incident_id, kind=kind.value, author=author, body=body, meta=meta
    )


# --------------------------------------------------------------------------- #
# Similar incidents (lightweight, no external calls)
# --------------------------------------------------------------------------- #


def similar_incidents(target: Incident, candidates: List[Incident], limit: int = 5) -> List[SimilarIncident]:
    target_tags = set(target.tags or [])
    results: List[SimilarIncident] = []
    for c in candidates:
        if c.id == target.id:
            continue
        title_ratio = SequenceMatcher(None, target.title.lower(), c.title.lower()).ratio()
        tag_overlap = len(target_tags & set(c.tags or [])) / max(1, len(target_tags)) if target_tags else 0.0
        service_match = 1.0 if (target.service_id and target.service_id == c.service_id) else 0.0
        score = 0.6 * title_ratio + 0.25 * tag_overlap + 0.15 * service_match
        if score >= 0.2:
            results.append(
                SimilarIncident(
                    id=c.id,
                    reference=c.reference,
                    title=c.title,
                    severity=Severity(c.severity),
                    status=IncidentStatus(c.status),
                    score=round(score, 3),
                    resolved_at=c.resolved_at,
                )
            )
    results.sort(key=lambda r: r.score, reverse=True)
    return results[:limit]


# --------------------------------------------------------------------------- #
# Serialization helpers
# --------------------------------------------------------------------------- #


def to_incident_read(incident: Incident) -> IncidentRead:
    sla_info = sla.sla_status(
        incident.severity,
        incident.created_at,
        incident.acknowledged_at,
        incident.resolved_at,
    )
    service_summary = None
    if incident.service is not None:
        service_summary = ServiceSummary.model_validate(incident.service)
    return IncidentRead(
        id=incident.id,
        reference=incident.reference,
        title=incident.title,
        description=incident.description,
        impact=incident.impact,
        severity=Severity(incident.severity),
        status=IncidentStatus(incident.status),
        source=incident.source,
        service=service_summary,
        assignee=incident.assignee,
        reporter=incident.reporter,
        tags=incident.tags or [],
        ai_triage=incident.ai_triage,
        postmortem=incident.postmortem,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        acknowledged_at=incident.acknowledged_at,
        resolved_at=incident.resolved_at,
        is_open=incident.is_open,
        time_to_acknowledge_minutes=sla.time_to_acknowledge(
            incident.created_at, incident.acknowledged_at
        ),
        time_to_resolve_minutes=sla.time_to_resolve(incident.created_at, incident.resolved_at),
        sla=SlaInfo(**sla_info),
    )


def to_incident_detail(incident: Incident, similar: List[SimilarIncident]) -> IncidentDetail:
    base = to_incident_read(incident)
    events = [TimelineEventRead.model_validate(e) for e in incident.events]
    return IncidentDetail(**base.model_dump(), events=events, similar=similar)


# --------------------------------------------------------------------------- #
# Stats / dashboard
# --------------------------------------------------------------------------- #


async def compute_stats(db: AsyncSession, ai_enabled: bool) -> StatsResponse:
    # Demo-scale aggregation in Python. A production system would push these
    # group-bys and percentiles down into SQL.
    incidents = (await db.execute(select(Incident))).scalars().all()
    now = datetime.now(timezone.utc)

    total = len(incidents)
    open_incidents = [i for i in incidents if i.status in OPEN_STATUS_VALUES]
    open_count = len(open_incidents)

    by_severity: Dict[str, int] = {s.value: 0 for s in Severity}
    by_status: Dict[str, int] = {s.value: 0 for s in IncidentStatus}
    for i in incidents:
        by_severity[i.severity] = by_severity.get(i.severity, 0) + 1
        by_status[i.status] = by_status.get(i.status, 0) + 1

    seven_days_ago = now - timedelta(days=7)
    resolved_last_7d = sum(
        1 for i in incidents if i.resolved_at and sla._as_utc(i.resolved_at) >= seven_days_ago
    )

    ttas = [
        sla.time_to_acknowledge(i.created_at, i.acknowledged_at)
        for i in incidents
        if i.acknowledged_at
    ]
    ttrs = [
        sla.time_to_resolve(i.created_at, i.resolved_at) for i in incidents if i.resolved_at
    ]
    mtta = round(sum(ttas) / len(ttas), 1) if ttas else None
    mttr = round(sum(ttrs) / len(ttrs), 1) if ttrs else None

    resolved = [i for i in incidents if i.resolved_at]
    if resolved:
        met = sum(
            1
            for i in resolved
            if sla.time_to_resolve(i.created_at, i.resolved_at) <= sla.resolve_target(i.severity)
        )
        sla_compliance = round(100.0 * met / len(resolved), 1)
    else:
        sla_compliance = None

    open_breaching = sum(
        1
        for i in open_incidents
        if sla.sla_status(i.severity, i.created_at, i.acknowledged_at, i.resolved_at, now)["breached"]
    )

    # 14-day trend.
    opened_by_day: Dict[str, int] = defaultdict(int)
    resolved_by_day: Dict[str, int] = defaultdict(int)
    for i in incidents:
        opened_by_day[sla._as_utc(i.created_at).date().isoformat()] += 1
        if i.resolved_at:
            resolved_by_day[sla._as_utc(i.resolved_at).date().isoformat()] += 1
    trend: List[TrendPoint] = []
    for offset in range(13, -1, -1):
        day = (now - timedelta(days=offset)).date().isoformat()
        trend.append(
            TrendPoint(date=day, opened=opened_by_day.get(day, 0), resolved=resolved_by_day.get(day, 0))
        )

    services = await list_services(db)

    return StatsResponse(
        total=total,
        open=open_count,
        resolved_last_7d=resolved_last_7d,
        by_severity=by_severity,
        by_status=by_status,
        mtta_minutes=mtta,
        mttr_minutes=mttr,
        sla_compliance=sla_compliance,
        open_breaching=open_breaching,
        trend=trend,
        services=services,
        ai_enabled=ai_enabled,
    )
