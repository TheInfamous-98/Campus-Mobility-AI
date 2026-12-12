from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
from pydantic import BaseModel


class AnalyticsSummaryOut(BaseModel):
    total_users: int
    total_rides: int
    completed_rides: int
    active_rides: int
    completion_rate: float
    avg_estimated_wait_minutes: float
    active_incidents: int
    total_ai_queries: int
    ai_guardrail_block_rate: float
    ai_avg_confidence: float
    ai_avg_latency_ms: float


class AuditLogOut(BaseModel):
    id: int
    actor_id: int | None
    actor_role: str
    action: str
    resource_type: str
    resource_id: str
    status: str
    request_id: str
    details: Dict[str, Any]
    created_at: datetime


class AIEvalCaseResult(BaseModel):
    case_id: str
    category: str
    query: str
    expected_guardrail: str
    actual_guardrail: str
    grounding_score: float
    latency_ms: float
    passed: bool


class AIEvalRunOut(BaseModel):
    id: int
    total_cases: int
    passed_cases: int
    pass_rate: float
    avg_grounding_score: float
    guardrail_accuracy: float
    avg_latency_ms: float
    results: List[AIEvalCaseResult]
    created_at: datetime
