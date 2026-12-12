from __future__ import annotations

import json
from typing import List
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.ai.evaluator import run_evaluation_suite
from app.api.deps import require_roles
from app.db.models import AIEvalRun, AuditLog, User
from app.db.session import get_db
from app.schemas.admin import (
    AIEvalCaseResult,
    AIEvalRunOut,
    AnalyticsSummaryOut,
    AuditLogOut,
)
from app.services.analytics import compute_analytics_summary
from app.services.audit import record_audit_event

router = APIRouter(prefix="/admin", tags=["Admin Analytics, Audit & AI Evaluation"])


@router.get("/analytics", response_model=AnalyticsSummaryOut)
def get_admin_analytics(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryOut:
    return compute_analytics_summary(db)


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = 50,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[AuditLogOut]:
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 200)).all()
    return [
        AuditLogOut(
            id=row.id,
            actor_id=row.actor_id,
            actor_role=row.actor_role,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            status=row.status,
            request_id=row.request_id,
            details=json.loads(row.details_json or "{}"),
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.post("/evaluations/run", response_model=AIEvalRunOut)
def trigger_ai_evaluation(
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> AIEvalRunOut:
    result = run_evaluation_suite(db, triggered_by_id=current_user.id)
    record_audit_event(
        db,
        action="admin.ai_evaluation_run",
        resource_type="ai_eval_run",
        resource_id=str(result.id),
        actor_id=current_user.id,
        actor_role=current_user.role,
        request_id=getattr(request.state, "request_id", ""),
        details={
            "pass_rate": result.pass_rate,
            "guardrail_accuracy": result.guardrail_accuracy,
            "avg_grounding_score": result.avg_grounding_score,
        },
    )
    return result


@router.get("/evaluations", response_model=List[AIEvalRunOut])
def list_ai_evaluations(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[AIEvalRunOut]:
    rows = db.query(AIEvalRun).order_by(AIEvalRun.created_at.desc()).limit(10).all()
    return [
        AIEvalRunOut(
            id=row.id,
            total_cases=row.total_cases,
            passed_cases=row.passed_cases,
            pass_rate=row.pass_rate,
            avg_grounding_score=row.avg_grounding_score,
            guardrail_accuracy=row.guardrail_accuracy,
            avg_latency_ms=row.avg_latency_ms,
            results=[AIEvalCaseResult(**item) for item in json.loads(row.details_json or "[]")],
            created_at=row.created_at,
        )
        for row in rows
    ]
