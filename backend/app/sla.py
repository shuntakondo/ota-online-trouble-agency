"""Service Level Agreement (SLA) targets and breach calculations.

A real online trouble agency commits to response and resolution times that
scale with severity. These targets drive the SLA badges, breach warnings, and
the compliance metric on the dashboard.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Optional

# Minutes allowed to *acknowledge* an incident, by severity.
ACK_TARGET_MINUTES: Dict[str, int] = {
    "SEV1": 5,
    "SEV2": 15,
    "SEV3": 60,
    "SEV4": 240,
}

# Minutes allowed to *resolve* an incident, by severity.
RESOLVE_TARGET_MINUTES: Dict[str, int] = {
    "SEV1": 60,
    "SEV2": 240,
    "SEV3": 1440,
    "SEV4": 4320,
}


def _as_utc(value: datetime) -> datetime:
    """Normalize naive timestamps (SQLite) to UTC-aware for safe arithmetic."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _minutes_between(start: datetime, end: datetime) -> float:
    return (_as_utc(end) - _as_utc(start)).total_seconds() / 60.0


def ack_target(severity: str) -> int:
    return ACK_TARGET_MINUTES.get(severity, 60)


def resolve_target(severity: str) -> int:
    return RESOLVE_TARGET_MINUTES.get(severity, 1440)


def time_to_acknowledge(created_at: datetime, acknowledged_at: Optional[datetime]) -> Optional[float]:
    if acknowledged_at is None:
        return None
    return round(_minutes_between(created_at, acknowledged_at), 1)


def time_to_resolve(created_at: datetime, resolved_at: Optional[datetime]) -> Optional[float]:
    if resolved_at is None:
        return None
    return round(_minutes_between(created_at, resolved_at), 1)


def sla_status(
    severity: str,
    created_at: datetime,
    acknowledged_at: Optional[datetime],
    resolved_at: Optional[datetime],
    now: Optional[datetime] = None,
) -> Dict[str, object]:
    """Return SLA budget, elapsed time, and breach state for an incident."""
    now = now or datetime.now(timezone.utc)
    target = resolve_target(severity)

    if resolved_at is not None:
        elapsed = _minutes_between(created_at, resolved_at)
        breached = elapsed > target
        remaining = round(target - elapsed, 1)
        state = "met" if not breached else "breached"
    else:
        elapsed = _minutes_between(created_at, now)
        remaining = round(target - elapsed, 1)
        breached = elapsed > target
        if breached:
            state = "breached"
        elif remaining <= target * 0.2:
            state = "at_risk"
        else:
            state = "on_track"

    return {
        "target_minutes": target,
        "elapsed_minutes": round(elapsed, 1),
        "remaining_minutes": remaining,
        "breached": breached,
        "state": state,
    }
