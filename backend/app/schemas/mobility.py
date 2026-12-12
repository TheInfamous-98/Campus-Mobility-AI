from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class StopOut(BaseModel):
    id: int
    code: str
    name: str
    zone: str
    latitude: float
    longitude: float
    wheelchair_accessible: bool

    model_config = {"from_attributes": True}


class RouteStopOut(BaseModel):
    stop_order: int
    minutes_from_start: int
    stop: StopOut


class ShuttleOut(BaseModel):
    id: int
    vehicle_code: str
    capacity: int
    current_occupancy: int
    wheelchair_accessible: bool
    status: str

    model_config = {"from_attributes": True}


class RouteOut(BaseModel):
    id: int
    code: str
    name: str
    description: str
    headway_minutes: int
    is_active: bool
    wheelchair_accessible: bool
    stops: List[RouteStopOut] = Field(default_factory=list)
    shuttles: List[ShuttleOut] = Field(default_factory=list)
    active_delay_minutes: int = 0


class RideRequestCreate(BaseModel):
    origin_stop_id: int
    destination_stop_id: int
    requires_wheelchair: bool = False
    notes: str = Field(default="", max_length=300)


class RideStatusUpdate(BaseModel):
    status: Literal["assigned", "in_progress", "completed", "cancelled"]


class RideRequestOut(BaseModel):
    id: int
    rider_id: int
    origin_stop: StopOut
    destination_stop: StopOut
    assigned_route_code: Optional[str] = None
    assigned_shuttle_code: Optional[str] = None
    requires_wheelchair: bool
    status: str
    estimated_wait_minutes: Optional[int] = None
    notes: str
    created_at: datetime
    updated_at: datetime


class IncidentCreate(BaseModel):
    route_id: Optional[int] = None
    severity: Literal["low", "medium", "high"] = "medium"
    title: str = Field(..., min_length=4, max_length=200)
    description: str = Field(..., min_length=8, max_length=1000)
    delay_minutes: int = Field(default=5, ge=0, le=120)


class IncidentOut(BaseModel):
    id: int
    route_id: Optional[int]
    reported_by_id: int
    severity: str
    title: str
    description: str
    delay_minutes: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
