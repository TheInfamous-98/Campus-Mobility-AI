from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AIQueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=600)
    requires_wheelchair: bool = False


class AICitation(BaseModel):
    source_title: str
    category: str
    relevance_score: float
    excerpt: str


class AIToolTrace(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    summary: str


class AIRecommendedAction(BaseModel):
    label: str
    action_type: str
    origin_stop_id: Optional[int] = None
    destination_stop_id: Optional[int] = None
    route_code: Optional[str] = None
    requires_wheelchair: bool = False


class AITripPlan(BaseModel):
    route_code: str
    route_name: str
    boarding_stop: str
    destination_stop: str
    estimated_wait_minutes: int
    total_eta_minutes: int
    wheelchair_accessible: bool
    active_delay_minutes: int


class AIQueryResponse(BaseModel):
    answer: str
    guardrail_status: str  # passed | blocked_injection | blocked_out_of_scope | sanitized
    guardrail_reason: str = ""
    confidence_score: float
    latency_ms: float
    provider_used: str
    trip_plan: Optional[AITripPlan] = None
    reasoning_steps: List[str] = Field(default_factory=list)
    tools_called: List[AIToolTrace] = Field(default_factory=list)
    citations: List[AICitation] = Field(default_factory=list)
    recommended_actions: List[AIRecommendedAction] = Field(default_factory=list)
