from __future__ import annotations

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import Incident, Route, Stop
from app.db.session import get_db
from app.schemas.mobility import RouteOut, RouteStopOut, ShuttleOut, StopOut

router = APIRouter(prefix="/mobility", tags=["Campus Routes & Stops"])


@router.get("/stops", response_model=List[StopOut])
def list_stops(db: Session = Depends(get_db)) -> List[StopOut]:
    stops = db.query(Stop).order_by(Stop.name.asc()).all()
    return [StopOut.model_validate(s) for s in stops]


@router.get("/routes", response_model=List[RouteOut])
def list_routes(db: Session = Depends(get_db)) -> List[RouteOut]:
    routes = db.query(Route).filter(Route.is_active.is_(True)).order_by(Route.code.asc()).all()
    output: List[RouteOut] = []
    for route in routes:
        delay = sum(
            inc.delay_minutes
            for inc in db.query(Incident)
            .filter(Incident.route_id == route.id, Incident.is_active.is_(True))
            .all()
        )
        output.append(
            RouteOut(
                id=route.id,
                code=route.code,
                name=route.name,
                description=route.description,
                headway_minutes=route.headway_minutes,
                is_active=route.is_active,
                wheelchair_accessible=route.wheelchair_accessible,
                stops=[
                    RouteStopOut(
                        stop_order=rs.stop_order,
                        minutes_from_start=rs.minutes_from_start,
                        stop=StopOut.model_validate(rs.stop),
                    )
                    for rs in route.route_stops
                ],
                shuttles=[ShuttleOut.model_validate(sh) for sh in route.shuttles],
                active_delay_minutes=delay,
            )
        )
    return output
