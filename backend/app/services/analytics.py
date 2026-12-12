from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import AIInteraction, Incident, RideRequest, User
from app.schemas.admin import AnalyticsSummaryOut


def compute_analytics_summary(db: Session) -> AnalyticsSummaryOut:
    total_users = db.query(User).count()
    rides = db.query(RideRequest).all()
    total_rides = len(rides)
    completed_rides = sum(1 for r in rides if r.status == "completed")
    active_rides = sum(1 for r in rides if r.status in ("pending", "assigned", "in_progress"))
    completion_rate = round((completed_rides / total_rides) * 100, 1) if total_rides else 0.0

    waits = [r.estimated_wait_minutes for r in rides if r.estimated_wait_minutes is not None]
    avg_wait = round(sum(waits) / len(waits), 1) if waits else 0.0

    active_incidents = db.query(Incident).filter(Incident.is_active.is_(True)).count()

    interactions = db.query(AIInteraction).all()
    total_ai = len(interactions)
    blocked = sum(1 for i in interactions if i.guardrail_status.startswith("blocked"))
    block_rate = round((blocked / total_ai) * 100, 1) if total_ai else 0.0
    avg_conf = (
        round(sum(i.confidence_score for i in interactions) / total_ai, 3) if total_ai else 0.0
    )
    avg_lat = (
        round(sum(i.latency_ms for i in interactions) / total_ai, 1) if total_ai else 0.0
    )

    return AnalyticsSummaryOut(
        total_users=total_users,
        total_rides=total_rides,
        completed_rides=completed_rides,
        active_rides=active_rides,
        completion_rate=completion_rate,
        avg_estimated_wait_minutes=avg_wait,
        active_incidents=active_incidents,
        total_ai_queries=total_ai,
        ai_guardrail_block_rate=block_rate,
        ai_avg_confidence=avg_conf,
        ai_avg_latency_ms=avg_lat,
    )
