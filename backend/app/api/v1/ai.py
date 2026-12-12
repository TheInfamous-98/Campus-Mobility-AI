from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.ai.engine import run_route_intelligence
from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.ai import AIQueryRequest, AIQueryResponse
from app.services.audit import record_audit_event

router = APIRouter(prefix="/ai", tags=["AI Route Intelligence"])


@router.post("/route-advisor", response_model=AIQueryResponse)
def ask_route_advisor(
    payload: AIQueryRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIQueryResponse:
    result = run_route_intelligence(
        db,
        query=payload.query,
        requires_wheelchair=payload.requires_wheelchair,
        user_id=current_user.id,
        persist_interaction=True,
    )
    record_audit_event(
        db,
        action="ai.route_advisor_query",
        resource_type="ai_engine",
        actor_id=current_user.id,
        actor_role=current_user.role,
        status="blocked" if result.guardrail_status.startswith("blocked") else "success",
        request_id=getattr(request.state, "request_id", ""),
        details={
            "guardrail_status": result.guardrail_status,
            "confidence_score": result.confidence_score,
            "latency_ms": result.latency_ms,
            "tools_count": len(result.tools_called),
        },
    )
    return result
