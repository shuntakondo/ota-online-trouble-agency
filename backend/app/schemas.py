"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from .models import (
    IncidentSource,
    IncidentStatus,
    ServiceStatus,
    Severity,
    TimelineKind,
)

# --------------------------------------------------------------------------- #
# Services
# --------------------------------------------------------------------------- #


class ServiceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = ""
    status: ServiceStatus = ServiceStatus.OPERATIONAL
    owner: Optional[str] = None


class ServiceCreate(ServiceBase):
    pass


class ServiceRead(ServiceBase):
    id: int
    created_at: datetime
    open_incident_count: int = 0

    model_config = {"from_attributes": True}


# --------------------------------------------------------------------------- #
# Timeline / comments
# --------------------------------------------------------------------------- #


class TimelineEventRead(BaseModel):
    id: int
    incident_id: int
    kind: TimelineKind
    author: str
    body: str
    meta: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CommentCreate(BaseModel):
    author: str = Field("operator", max_length=120)
    body: str = Field(..., min_length=1)


# --------------------------------------------------------------------------- #
# Incidents
# --------------------------------------------------------------------------- #


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = ""
    impact: str = ""
    severity: Severity = Severity.SEV3
    source: IncidentSource = IncidentSource.INTERNAL
    service_id: Optional[int] = None
    assignee: Optional[str] = None
    reporter: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    # When true and AI is configured, run triage on creation.
    auto_triage: bool = False


class IncidentUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    description: Optional[str] = None
    impact: Optional[str] = None
    severity: Optional[Severity] = None
    status: Optional[IncidentStatus] = None
    service_id: Optional[int] = None
    assignee: Optional[str] = None
    tags: Optional[List[str]] = None
    actor: str = "operator"  # who is making the change (for the timeline)


class SlaInfo(BaseModel):
    target_minutes: int
    elapsed_minutes: float
    remaining_minutes: float
    breached: bool
    state: str  # on_track | at_risk | breached | met


class ServiceSummary(BaseModel):
    id: int
    name: str
    status: ServiceStatus

    model_config = {"from_attributes": True}


class IncidentRead(BaseModel):
    id: int
    reference: str
    title: str
    description: str
    impact: str
    severity: Severity
    status: IncidentStatus
    source: IncidentSource
    service: Optional[ServiceSummary] = None
    assignee: Optional[str] = None
    reporter: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    ai_triage: Optional[dict] = None
    postmortem: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    is_open: bool
    time_to_acknowledge_minutes: Optional[float] = None
    time_to_resolve_minutes: Optional[float] = None
    sla: SlaInfo


class IncidentDetail(IncidentRead):
    events: List[TimelineEventRead] = Field(default_factory=list)
    similar: List["SimilarIncident"] = Field(default_factory=list)


class SimilarIncident(BaseModel):
    id: int
    reference: str
    title: str
    severity: Severity
    status: IncidentStatus
    score: float
    resolved_at: Optional[datetime] = None


IncidentDetail.model_rebuild()


# --------------------------------------------------------------------------- #
# Stats / dashboard
# --------------------------------------------------------------------------- #


class TrendPoint(BaseModel):
    date: str
    opened: int
    resolved: int


class StatsResponse(BaseModel):
    total: int
    open: int
    resolved_last_7d: int
    by_severity: dict
    by_status: dict
    mtta_minutes: Optional[float] = None
    mttr_minutes: Optional[float] = None
    sla_compliance: Optional[float] = None
    open_breaching: int
    trend: List[TrendPoint] = Field(default_factory=list)
    services: List[ServiceRead] = Field(default_factory=list)
    ai_enabled: bool = False


# --------------------------------------------------------------------------- #
# AI
# --------------------------------------------------------------------------- #


class TriageRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


class TriageResult(BaseModel):
    severity: Severity
    category: str
    summary: str
    suggested_actions: List[str]
    likely_root_causes: List[str] = Field(default_factory=list)
    confidence: float


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    incident_id: Optional[int] = None


class PostmortemResponse(BaseModel):
    incident_id: int
    postmortem: str
