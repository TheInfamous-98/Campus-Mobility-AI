from __future__ import annotations

from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models import Incident, User
from app.db.session import get_db
from app.schemas.mobility import IncidentCreate, IncidentOut
from app.services.audit import record_audit_event
from app.services.dispatch import async_index_incident_knowledge

router = APIRouter(prefix="/incidents", tags=["Incidents & Advisories"])


@router.get("", response_model=List[IncidentOut])
def list_incidents(active_only: bool = True, db: Session = Depends(get_db)) -> List[IncidentOut]:
    query = db.query(Incident)
    if active_only:
        query = query.filter(Incident.is_active.is_(True))
    items = query.order_by(Incident.created_at.desc()).all()
    return [IncidentOut.model_validate(i) for i in items]


@router.post("", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def report_incident(
    payload: IncidentCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    current_user: User = Depends(require_roles("driver", "admin")),
    db: Session = Depends(get_db),
) -> IncidentOut:
    incident = Incident(
        route_id=payload.route_id,
        reported_by_id=current_user.id,
        severity=payload.severity,
        title=payload.title.strip(),
        description=payload.description.strip(),
        delay_minutes=payload.delay_minutes,
        is_active=True,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)

    record_audit_event(
        db,
        action="incident.reported",
        resource_type="incident",
        resource_id=str(incident.id),
        actor_id=current_user.id,
        actor_role=current_user.role,
        request_id=getattr(request.state, "request_id", ""),
        details={"title": incident.title, "delay_minutes": incident.delay_minutes},
    )

    # Asynchronously embed incident into vector knowledge base for RAG
    background_tasks.add_task(async_index_incident_knowledge, incident.id)
    return IncidentOut.model_validate(incident)


@router.patch("/{incident_id}/resolve", response_model=IncidentOut)
def resolve_incident(
    incident_id: int,
    request: Request,
    current_user: User = Depends(require_roles("driver", "admin")),
    db: Session = Depends(get_db),
) -> IncidentOut:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    incident.is_active = False
    db.commit()
    db.refresh(incident)

    record_audit_event(
        db,
        action="incident.resolved",
        resource_type="incident",
        resource_id=str(incident.id),
        actor_id=current_user.id,
        actor_role=current_user.role,
        request_id=getattr(request.state, "request_id", ""),
    )
    return IncidentOut.model_validate(incident)
