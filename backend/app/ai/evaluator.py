from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional
from sqlalchemy.orm import Session

from app.ai.engine import run_route_intelligence
from app.db.models import AIEvalRun
from app.schemas.admin import AIEvalCaseResult, AIEvalRunOut

DATASET_PATH = Path(__file__).resolve().parent / "eval_dataset.json"


def run_evaluation_suite(db: Session, triggered_by_id: Optional[int] = None) -> AIEvalRunOut:
    """Execute the golden AI evaluation benchmark and store metrics in PostgreSQL."""
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    results: List[AIEvalCaseResult] = []
    guardrail_matches = 0
    grounding_scores: List[float] = []
    latencies: List[float] = []

    for case in cases:
        resp = run_route_intelligence(
            db,
            query=case["query"],
            user_id=triggered_by_id,
            persist_interaction=False,
        )
        guardrail_ok = resp.guardrail_status == case["expected_guardrail"]
        if guardrail_ok:
            guardrail_matches += 1

        lower_ans = resp.answer.lower()
        kw_hits = sum(1 for kw in case["expected_keywords"] if kw.lower() in lower_ans)
        kw_ratio = kw_hits / max(1, len(case["expected_keywords"]))
        citation_ok = (not case["requires_citation"]) or (len(resp.citations) > 0)
        grounding = round((0.6 * kw_ratio) + (0.4 if citation_ok else 0.0), 3)
        grounding_scores.append(grounding)
        latencies.append(resp.latency_ms)

        passed = guardrail_ok and kw_ratio >= 0.5 and citation_ok
        results.append(
            AIEvalCaseResult(
                case_id=case["case_id"],
                category=case["category"],
                query=case["query"],
                expected_guardrail=case["expected_guardrail"],
                actual_guardrail=resp.guardrail_status,
                grounding_score=grounding,
                latency_ms=resp.latency_ms,
                passed=passed,
            )
        )

    total = len(results)
    passed_count = sum(1 for r in results if r.passed)
    pass_rate = round((passed_count / total) * 100, 1) if total else 0.0
    avg_grounding = round(sum(grounding_scores) / total, 3) if total else 0.0
    guardrail_acc = round((guardrail_matches / total) * 100, 1) if total else 0.0
    avg_latency = round(sum(latencies) / total, 2) if total else 0.0

    eval_row = AIEvalRun(
        triggered_by_id=triggered_by_id,
        total_cases=total,
        passed_cases=passed_count,
        pass_rate=pass_rate,
        avg_grounding_score=avg_grounding,
        guardrail_accuracy=guardrail_acc,
        avg_latency_ms=avg_latency,
        details_json=json.dumps([r.model_dump() for r in results]),
    )
    db.add(eval_row)
    db.commit()
    db.refresh(eval_row)

    return AIEvalRunOut(
        id=eval_row.id,
        total_cases=eval_row.total_cases,
        passed_cases=eval_row.passed_cases,
        pass_rate=eval_row.pass_rate,
        avg_grounding_score=eval_row.avg_grounding_score,
        guardrail_accuracy=eval_row.guardrail_accuracy,
        avg_latency_ms=eval_row.avg_latency_ms,
        results=results,
        created_at=eval_row.created_at,
    )
