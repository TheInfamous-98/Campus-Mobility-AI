from __future__ import annotations

import json
import logging
from sqlalchemy.orm import Session

from app.ai.embeddings import embed_text
from app.db.models import Incident, KnowledgeChunk, RideRequest, Route, RouteStop, Shuttle
from app.db.session import SessionLocal
from app.services.audit import record_audit_event

logger = logging.getLogger("campusflow.dispatch")


def find_best_route_and_shuttle(
    db: Session,
    origin_stop_id: int,
    destination_stop_id: int,
    requires_wheelchair: bool = False,
) -> tuple[Route | None, Shuttle | None, int]:
    """Select the optimal active route and shuttle serving origin -> destination."""
    routes = db.query(Route).filter(Route.is_active.is_(True)).all()
    best_candidate: tuple[int, Route, Shuttle | None] | None = None

    for route in routes:
        if requires_wheelchair and not route.wheelchair_accessible:
            continue
        stop_map = {
            rs.stop_id: (rs.stop_order, rs.minutes_from_start)
            for rs in route.route_stops
        }
        if origin_stop_id not in stop_map or destination_stop_id not in stop_map:
            continue

        origin_order, origin_min = stop_map[origin_stop_id]
        dest_order, dest_min = stop_map[destination_stop_id]
        travel_time = abs(dest_min - origin_min)

        active_delay = sum(
            inc.delay_minutes
            for inc in db.query(Incident)
            .filter(Incident.route_id == route.id, Incident.is_active.is_(True))
            .all()
        )
        est_wait = max(3, route.headway_minutes // 2 + active_delay)
        score = est_wait + travel_time + (0 if origin_order < dest_order else 4)

        shuttle_q = db.query(Shuttle).filter(
            Shuttle.route_id == route.id, Shuttle.status == "active"
        )
        if requires_wheelchair:
            shuttle_q = shuttle_q.filter(Shuttle.wheelchair_accessible.is_(True))
        shuttle = shuttle_q.order_by(Shuttle.current_occupancy.asc()).first()

        if best_candidate is None or score < best_candidate[0]:
            best_candidate = (score, route, shuttle)

    if best_candidate:
        _, route, shuttle = best_candidate
        active_delay = sum(
            inc.delay_minutes
            for inc in db.query(Incident)
            .filter(Incident.route_id == route.id, Incident.is_active.is_(True))
            .all()
        )
        est_wait = max(3, route.headway_minutes // 2 + active_delay)
        return route, shuttle, est_wait

    # Fallback: assign any active accessible shuttle for on-demand pickup
    fallback_q = db.query(Shuttle).filter(Shuttle.status == "active")
    if requires_wheelchair:
        fallback_q = fallback_q.filter(Shuttle.wheelchair_accessible.is_(True))
    shuttle = fallback_q.order_by(Shuttle.current_occupancy.asc()).first()
    route = db.query(Route).filter(Route.id == shuttle.route_id).first() if shuttle and shuttle.route_id else None
    return route, shuttle, 12


def async_dispatch_ride(ride_id: int, request_id: str = "") -> None:
    """Background task: match a pending ride request to the optimal route/shuttle and compute ETA."""
    db: Session = SessionLocal()
    try:
        ride = db.query(RideRequest).filter(RideRequest.id == ride_id).first()
        if not ride or ride.status != "pending":
            return

        route, shuttle, est_wait = find_best_route_and_shuttle(
            db,
            ride.origin_stop_id,
            ride.destination_stop_id,
            ride.requires_wheelchair,
        )
        ride.assigned_route_id = route.id if route else None
        ride.assigned_shuttle_id = shuttle.id if shuttle else None
        ride.estimated_wait_minutes = est_wait
        ride.status = "assigned"
        db.commit()

        record_audit_event(
            db,
            action="ride.async_dispatched",
            resource_type="ride_request",
            resource_id=str(ride.id),
            actor_role="system",
            request_id=request_id,
            details={
                "assigned_route": route.code if route else None,
                "assigned_shuttle": shuttle.vehicle_code if shuttle else None,
                "estimated_wait_minutes": est_wait,
            },
        )
        logger.info(
            "Ride asynchronously dispatched",
            extra={"request_id": request_id, "actor_id": ride.rider_id},
        )
    finally:
        db.close()


def async_index_incident_knowledge(incident_id: int) -> None:
    """Background task: embed a newly reported incident into knowledge_chunks for live RAG retrieval."""
    db: Session = SessionLocal()
    try:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident:
            return
        route_code = "Campus-Wide"
        if incident.route_id:
            route = db.query(Route).filter(Route.id == incident.route_id).first()
            if route:
                route_code = f"Route {route.code} ({route.name})"

        content = (
            f"Live Service Advisory [{incident.severity.upper()}] on {route_code}: "
            f"{incident.title}. {incident.description} "
            f"Estimated delay: {incident.delay_minutes} minutes."
        )
        chunk = KnowledgeChunk(
            source_title=f"Live Advisory: {incident.title}",
            category="live_incident",
            content=content,
            embedding_json=json.dumps(embed_text(content)),
        )
        db.add(chunk)
        db.commit()
    finally:
        db.close()
