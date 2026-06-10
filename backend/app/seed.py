"""Deterministic demo data so the dashboard looks alive on first run."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Incident, Service, ServiceStatus, TimelineEvent, TimelineKind

SERVICES = [
    ("API Gateway", "Edge routing, TLS termination, rate limiting.", ServiceStatus.DEGRADED, "Platform"),
    ("Payments", "Checkout, billing, and payment-provider webhooks.", ServiceStatus.OPERATIONAL, "Commerce"),
    ("Auth", "Login, sessions, and identity.", ServiceStatus.OPERATIONAL, "Platform"),
    ("Search", "Catalog indexing and query serving.", ServiceStatus.OPERATIONAL, "Discovery"),
    ("Notifications", "Email, push, and SMS delivery.", ServiceStatus.OPERATIONAL, "Growth"),
    ("Database", "Primary OLTP cluster and replicas.", ServiceStatus.DEGRADED, "Platform"),
]

# (title, severity, status, service, tags, source, assignee, reporter, impact,
#  description, created_days, created_hours, ack_min, resolve_min)
INCIDENTS = [
    ("Checkout API returning 500s for ~30% of requests", "SEV1", "resolved", "Payments",
     ["payments", "api", "5xx"], "monitoring", "Mei Tanaka", "Datadog",
     "About 30% of checkout attempts failed for ~50 minutes.",
     "Error rate on POST /checkout jumped to 30%. Traced to a bad deploy of the pricing service.",
     12, 0, 4, 52),
    ("Login latency spike above 3s", "SEV2", "resolved", "Auth",
     ["auth", "latency"], "monitoring", "Diego Ramirez", "Grafana",
     "Logins were slow (p95 > 3s) for ~3 hours.",
     "Session store connection pool exhausted under load; raised pool size and added backpressure.",
     11, 0, 12, 180),
    ("Search results stale by ~10 minutes", "SEV3", "resolved", "Search",
     ["search", "indexing"], "internal", "Priya Nair", "on-call",
     "Recently updated catalog items took ~10 min to appear in search.",
     "Indexing worker fell behind after a queue backlog; scaled consumers and drained the queue.",
     9, 0, 40, 600),
    ("Push notifications delayed up to 15 minutes", "SEV3", "resolved", "Notifications",
     ["notifications", "push"], "customer", "Sam Lee", "Support",
     "Push notifications delivered with up to 15 min delay.",
     "APNs throttling due to malformed payloads from a new release; fixed payload and replayed.",
     8, 0, 30, 300),
    ("Database CPU at 95% during peak traffic", "SEV2", "monitoring", "Database",
     ["database", "capacity"], "monitoring", "Mei Tanaka", "CloudWatch",
     "Primary DB CPU sustained at 95%, risk of query timeouts.",
     "A missing index caused full scans on the orders table during peak. Index added; monitoring impact.",
     2, 0, 9, None),
    ("Intermittent 502 from API gateway", "SEV2", "investigating", "API Gateway",
     ["gateway", "5xx"], "monitoring", "Diego Ramirez", "Datadog",
     "~2% of requests returning 502 intermittently.",
     "Upstream health checks flapping. Investigating connection draining during rolling restarts.",
     0, 6, 7, None),
    ("Payment webhook retries failing for one provider", "SEV3", "identified", "Payments",
     ["payments", "webhook", "third-party"], "internal", "Priya Nair", "on-call",
     "Webhook callbacks from Provider X failing signature validation.",
     "Provider rotated their signing secret without notice. Identified; rolling out the new secret.",
     1, 0, 20, None),
    ("Image uploads failing on mobile clients", "SEV3", "triage", None,
     ["mobile", "uploads"], "customer", None, "Support",
     "Some mobile users cannot attach images.",
     "Multiple reports of failed image uploads on iOS. Needs reproduction and ownership.",
     0, 3, None, None),
    ("Elevated error rate on /profile endpoint", "SEV4", "resolved", "Auth",
     ["profile"], "monitoring", "Sam Lee", "Grafana",
     "Minor elevated 4xx on profile reads.",
     "A feature flag returned null for a small cohort; flag corrected.",
     5, 0, 60, 1200),
    ("Scheduled DB failover test", "SEV4", "closed", "Database",
     ["maintenance"], "internal", "Mei Tanaka", "Platform",
     "Planned failover validation; brief read-only window.",
     "Quarterly failover drill executed successfully within the maintenance window.",
     4, 0, 5, 90),
    ("TLS certificate for api.example.com expiring in 3 days", "SEV3", "investigating", "API Gateway",
     ["security", "tls"], "monitoring", "Diego Ramirez", "cert-monitor",
     "Cert expiry would cause a full outage if missed.",
     "Auto-renew did not trigger. Investigating the ACME client and preparing a manual renewal.",
     1, 12, 15, None),
    ("Customers report missing order-confirmation emails", "SEV2", "resolved", "Notifications",
     ["email", "notifications"], "customer", "Priya Nair", "Support",
     "Order confirmation emails not delivered for ~4 hours.",
     "SES suppression list incorrectly grew due to a bounce-handling bug; purged and reprocessed.",
     7, 0, 11, 240),
    ("Cache hit rate dropped after deploy", "SEV3", "resolved", "Search",
     ["cache", "deploy"], "monitoring", "Sam Lee", "Datadog",
     "Cache hit rate fell from 92% to 60% after a deploy.",
     "A cache-key change invalidated warm entries. Reverted the key format; hit rate recovered.",
     0, 10, 18, 120),
    ("Rate limiter rejecting valid API keys", "SEV2", "monitoring", "API Gateway",
     ["ratelimit", "api"], "customer", "Mei Tanaka", "Support",
     "Some partners hitting 429s despite being under their quota.",
     "A counter reset bug double-counted requests near the window boundary. Patched; watching error rate.",
     0, 5, 6, None),
]

# Stored AI-triage results (as if the copilot had already run), keyed by title.
# These let the AI features render without a live API key in a fresh demo.
AI_TRIAGE: Dict[str, dict] = {
    "Intermittent 502 from API gateway": {
        "severity": "SEV2",
        "category": "Networking",
        "summary": "Edge gateway is returning intermittent 502s, likely from upstream "
        "connections being dropped during rolling restarts.",
        "suggested_actions": [
            "Enable connection draining on the gateway before pod termination.",
            "Increase upstream keep-alive timeout above the load-balancer idle timeout.",
            "Roll back the most recent gateway deploy if 502s started right after it.",
        ],
        "likely_root_causes": [
            "Connection draining not configured for rolling restarts.",
            "Keep-alive/idle timeout mismatch between LB and upstream.",
        ],
        "confidence": 0.78,
    },
    "Database CPU at 95% during peak traffic": {
        "severity": "SEV2",
        "category": "Database",
        "summary": "Primary database CPU is saturated at peak due to full table scans on "
        "the orders table; a missing composite index is the most likely cause.",
        "suggested_actions": [
            "Add a composite index on orders(status, created_at).",
            "Confirm the new query plan uses the index via EXPLAIN ANALYZE.",
            "Shift heavy read queries to a replica during peak.",
        ],
        "likely_root_causes": [
            "Missing index causing sequential scans under load.",
            "A recent query change removed an index-friendly predicate.",
        ],
        "confidence": 0.83,
    },
}

# A stored postmortem draft for a resolved incident.
POSTMORTEMS: Dict[str, str] = {
    "Checkout API returning 500s for ~30% of requests": """## Summary
For roughly 50 minutes, about 30% of checkout attempts failed with HTTP 500 after a
deploy of the pricing service shipped a regression in currency handling.

## Impact
~30% of `POST /checkout` requests failed between 14:02 and 14:54 UTC. Estimated 1,200
abandoned checkouts. No data loss or incorrect charges occurred.

## Timeline
- 14:02 — Pricing service v2.7.0 deployed.
- 14:05 — Datadog error-rate monitor paged on-call (SEV1).
- 14:09 — On-call acknowledged and opened the incident.
- 14:30 — Root cause traced to a null currency code path.
- 14:52 — Rollback to v2.6.4 completed.
- 14:54 — Error rate returned to baseline; incident resolved.

## Root Cause
A refactor in the pricing service assumed every order carried a currency code. Orders
created via a legacy mobile path omitted it, triggering an unhandled exception that
surfaced as a 500 at the checkout API.

## Resolution
Rolled back the pricing service to the previous version. Error rate recovered within
two minutes of the rollback completing.

## Action Items
- [ ] Add a contract test for orders missing a currency code.
- [ ] Make the pricing service default to the account's currency when absent.
- [ ] Add a canary stage that catches elevated 5xx before full rollout.

## Lessons Learned
The change was correct for the common case but unvalidated against a legacy input shape.
A canary deploy with automated rollback would have contained the blast radius.
""",
}

# Extra timeline comments keyed by incident title.
COMMENTS: Dict[str, List[tuple]] = {
    "Database CPU at 95% during peak traffic": [
        ("Mei Tanaka", "Confirmed full table scans on `orders` via slow-query log."),
        ("Mei Tanaka", "Added composite index (status, created_at). CPU down to 70%, monitoring."),
    ],
    "Intermittent 502 from API gateway": [
        ("Diego Ramirez", "502s correlate with pod restarts. Checking connection draining config."),
    ],
    "Payment webhook retries failing for one provider": [
        ("Priya Nair", "Provider X confirmed they rotated the signing secret last night."),
    ],
}


def _utc(days: int, hours: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days, hours=hours)


async def seed_if_empty(db: AsyncSession) -> None:
    existing = (await db.execute(select(Incident.id).limit(1))).first()
    if existing:
        return

    services_by_name: Dict[str, Service] = {}
    for name, desc, status, owner in SERVICES:
        svc = Service(name=name, description=desc, status=status.value, owner=owner)
        db.add(svc)
        services_by_name[name] = svc
    await db.commit()
    for svc in services_by_name.values():
        await db.refresh(svc)

    title_to_incident: Dict[str, Incident] = {}
    for spec in INCIDENTS:
        (title, severity, status, service_name, tags, source, assignee, reporter,
         impact, description, c_days, c_hours, ack_min, resolve_min) = spec
        created = _utc(c_days, c_hours)
        incident = Incident(
            title=title,
            description=description,
            impact=impact,
            severity=severity,
            status=status,
            source=source,
            service_id=services_by_name[service_name].id if service_name else None,
            assignee=assignee,
            reporter=reporter,
            tags=tags,
            created_at=created,
            updated_at=created,
            acknowledged_at=created + timedelta(minutes=ack_min) if ack_min is not None else None,
            resolved_at=created + timedelta(minutes=resolve_min) if resolve_min is not None else None,
        )
        db.add(incident)
        title_to_incident[title] = incident
    await db.commit()

    for title, incident in title_to_incident.items():
        await db.refresh(incident)
        db.add(
            TimelineEvent(
                incident_id=incident.id,
                kind=TimelineKind.CREATED.value,
                author=incident.reporter or "system",
                body=f"Incident opened at {incident.severity} from {incident.source}.",
                created_at=incident.created_at,
            )
        )
        if title in AI_TRIAGE:
            incident.ai_triage = AI_TRIAGE[title]
            db.add(
                TimelineEvent(
                    incident_id=incident.id,
                    kind=TimelineKind.AI_TRIAGE.value,
                    author="OTA Copilot",
                    body=f"AI triage: {incident.ai_triage['severity']} · "
                    f"{incident.ai_triage['category']} — {incident.ai_triage['summary']}",
                    meta=incident.ai_triage,
                    created_at=incident.created_at + timedelta(minutes=2),
                )
            )
        if title in POSTMORTEMS:
            incident.postmortem = POSTMORTEMS[title]
            db.add(
                TimelineEvent(
                    incident_id=incident.id,
                    kind=TimelineKind.POSTMORTEM.value,
                    author="OTA Copilot",
                    body="AI generated a postmortem draft.",
                    created_at=(incident.resolved_at or incident.created_at) + timedelta(minutes=5),
                )
            )
        for author, body in COMMENTS.get(title, []):
            db.add(
                TimelineEvent(
                    incident_id=incident.id,
                    kind=TimelineKind.COMMENT.value,
                    author=author,
                    body=body,
                    created_at=incident.created_at + timedelta(minutes=15),
                )
            )
    await db.commit()
