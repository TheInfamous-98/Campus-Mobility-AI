from __future__ import annotations

from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import RideRequest, Stop, User
from app.db.session import get_db
from app.schemas.mobility import RideRequestCreate, RideRequestOut, RideStatusUpdate, StopOut
from app.services.audit import record_audit_event
from app.services.dispatch import async_dispatch_ride

router = APIRouter(prefix="/rides", tags=["Ride Request Workflow"])


def _serialize_ride(ride: RideRequest) -> RideRequestOut:
    return RideRequestOut(
        id=ride.id,
        rider_id=ride.rider_id,
        origin_stop=StopOut.model_validate(ride.origin_stop),
        destination_stop=StopOut.model_validate(ride.destination_stop),
        assigned_route_code=ride.assigned_route.code if ride.assigned_route else None,
        assigned_shuttle_code=ride.assigned_shuttle.vehicle_code if ride.assigned_shuttle else None,
        requires_wheelchair=ride.requires_wheelchair,
        status=ride.status,
        estimated_wait_minutes=ride.estimated_wait_minutes,
        notes=ride.notes,
        created_at=ride.created_at,
        updated_at=ride.updated_at,
    )


@router.post("", response_model=RideRequestOut, status_code=status.HTTP_201_CREATED)
def create_ride_request(
    payload: RideRequestCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RideRequestOut:
    if payload.origin_stop_id == payload.destination_stop_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Origin and destination stops must be different.",
        )

    origin = db.query(Stop).filter(Stop.id == payload.origin_stop_id).first()
    dest = db.query(Stop).filter(Stop.id == payload.destination_stop_id).first()
    if not origin or not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Origin or destination stop not found.",
        )

    ride = RideRequest(
        rider_id=current_user.id,
        origin_stop_id=origin.id,
        destination_stop_id=dest.id,
        requires_wheelchair=payload.requires_wheelchair,
        notes=payload.notes.strip(),
        status="pending",
    )
    db.add(ride)
    db.commit()
    db.refresh(ride)

    req_id = getattr(request.state, "request_id", "")
    record_audit_event(
        db,
        action="ride.created",
        resource_type="ride_request",
        resource_id=str(ride.id),
        actor_id=current_user.id,
        actor_role=current_user.role,
        request_id=req_id,
        details={
            "origin": origin.code,
            "destination": dest.code,
            "requires_wheelchair": ride.requires_wheelchair,
        },
    )

    # Trigger asynchronous shuttle matching & ETA calculation
    background_tasks.add_task(async_dispatch_ride, ride.id, req_id)
    return _serialize_ride(ride)


@router.get("", response_model=List[RideRequestOut])
def list_ride_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RideRequestOut]:
    query = db.query(RideRequest)
    if current_user.role == "student":
        query = query.filter(RideRequest.rider_id == current_user.id)
    rides = query.order_by(RideRequest.created_at.desc()).limit(50).all()
    return [_serialize_ride(r) for r in rides]


@router.patch("/{ride_id}/status", response_model=RideRequestOut)
def update_ride_status(
    ride_id: int,
    payload: RideStatusUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RideRequestOut:
    ride = db.query(RideRequest).filter(RideRequest.id == ride_id).first()
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride request not found.")

    if current_user.role == "student":
        if ride.rider_id != current_user.id or payload.status != "cancelled":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Students can only cancel their own ride requests.",
            )

    previous_status = ride.status
    ride.status = payload.status
    db.commit()
    db.refresh(ride)

    record_audit_event(
        db,
        action="ride.status_updated",
        resource_type="ride_request",
        resource_id=str(ride.id),
        actor_id=current_user.id,
        actor_role=current_user.role,
        request_id=getattr(request.state, "request_id", ""),
        details={"from": previous_status, "to": ride.status},
    )
    return _serialize_ride(ride)
