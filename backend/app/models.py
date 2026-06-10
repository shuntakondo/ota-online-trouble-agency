"""SQLAlchemy ORM models and domain enums for the trouble-agency platform."""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Severity(str, enum.Enum):
    """Incident severity, SEV1 (most critical) to SEV4 (lowest)."""

    SEV1 = "SEV1"
    SEV2 = "SEV2"
    SEV3 = "SEV3"
    SEV4 = "SEV4"


class IncidentStatus(str, enum.Enum):
    """Lifecycle of an incident, following common SRE practice."""

    TRIAGE = "triage"
    INVESTIGATING = "investigating"
    IDENTIFIED = "identified"
    MONITORING = "monitoring"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ServiceStatus(str, enum.Enum):
    OPERATIONAL = "operational"
    DEGRADED = "degraded"
    PARTIAL_OUTAGE = "partial_outage"
    MAJOR_OUTAGE = "major_outage"


class IncidentSource(str, enum.Enum):
    MONITORING = "monitoring"
    CUSTOMER = "customer"
    INTERNAL = "internal"
    AI = "ai"


class TimelineKind(str, enum.Enum):
    CREATED = "created"
    COMMENT = "comment"
    STATUS_CHANGE = "status_change"
    SEVERITY_CHANGE = "severity_change"
    ASSIGNMENT = "assignment"
    AI_TRIAGE = "ai_triage"
    AI_NOTE = "ai_note"
    RESOLVED = "resolved"
    POSTMORTEM = "postmortem"


OPEN_STATUSES = {
    IncidentStatus.TRIAGE,
    IncidentStatus.INVESTIGATING,
    IncidentStatus.IDENTIFIED,
    IncidentStatus.MONITORING,
}


class Service(Base):
    """A monitored service / component that incidents can impact."""

    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default=ServiceStatus.OPERATIONAL.value)
    owner: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    incidents: Mapped[List["Incident"]] = relationship(back_populates="service")


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    impact: Mapped[str] = mapped_column(Text, default="")

    severity: Mapped[str] = mapped_column(String(8), default=Severity.SEV3.value, index=True)
    status: Mapped[str] = mapped_column(
        String(20), default=IncidentStatus.TRIAGE.value, index=True
    )
    source: Mapped[str] = mapped_column(String(20), default=IncidentSource.INTERNAL.value)

    service_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("services.id"), nullable=True
    )
    assignee: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    reporter: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)

    # AI-generated triage suggestion (structured), and a postmortem draft.
    ai_triage: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    postmortem: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    service: Mapped[Optional[Service]] = relationship(back_populates="incidents")
    events: Mapped[List["TimelineEvent"]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="TimelineEvent.created_at",
    )

    @property
    def reference(self) -> str:
        return f"INC-{self.id:04d}"

    @property
    def is_open(self) -> bool:
        return self.status in {s.value for s in OPEN_STATUSES}


class TimelineEvent(Base):
    """Append-only activity feed: comments, status changes, AI notes, etc."""

    __tablename__ = "timeline_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(20), default=TimelineKind.COMMENT.value)
    author: Mapped[str] = mapped_column(String(120), default="system")
    body: Mapped[str] = mapped_column(Text, default="")
    meta: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )

    incident: Mapped[Incident] = relationship(back_populates="events")
