from __future__ import annotations

import json
import time
from typing import List, Optional
import httpx
from sqlalchemy.orm import Session

from app.ai.guardrails import evaluate_input_guardrails, verify_output_grounding
from app.ai.tools import (
    tool_check_active_incidents,
    tool_estimate_route_eta,
    tool_extract_stops_from_query,
    tool_search_knowledge_base,
)
from app.core.config import settings
from app.db.models import AIInteraction, Route
from app.schemas.ai import (
    AICitation,
    AIQueryResponse,
    AIRecommendedAction,
    AIToolTrace,
    AITripPlan,
)


def _optional_llm_polish(query: str, grounded_draft: str) -> tuple[str, str]:
    """
    Optionally refine the grounded draft using OpenAI or Gemini API when configured.
    Falls back cleanly to local deterministic synthesis if no key is provided or call fails.
    """
    if settings.ai_provider == "openai" and settings.openai_api_key:
        try:
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": settings.openai_model,
                    "temperature": 0.1,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are CampusFlow AI. Rewrite the grounded transit facts clearly in 2-4 concise sentences. "
                                "Do NOT invent any route codes, times, or policies not present in the provided facts."
                            ),
                        },
                        {"role": "user", "content": f"Question: {query}\nGrounded Facts:\n{grounded_draft}"},
                    ],
                },
                timeout=12.0,
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"].strip()
                if content:
                    return content, f"openai:{settings.openai_model}"
        except Exception:
            pass

    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
            )
            resp = httpx.post(
                url,
                json={
                    "contents": [
                        {
                            "parts": [
                                {
                                    "text": (
                                        "You are CampusFlow AI. Summarize these verified campus transit facts concisely "
                                        "without adding any unverified route codes or times.\n"
                                        f"Question: {query}\nFacts:\n{grounded_draft}"
                                    )
                                }
                            ]
                        }
                    ]
                },
                timeout=12.0,
            )
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    return text, f"gemini:{settings.gemini_model}"
        except Exception:
            pass

    return grounded_draft, "local:grounded-rag-tool-engine"


def run_route_intelligence(
    db: Session,
    *,
    query: str,
    requires_wheelchair: bool = False,
    user_id: Optional[int] = None,
    persist_interaction: bool = True,
) -> AIQueryResponse:
    """Execute the full guardrailed RAG + Tool-Calling Route Intelligence pipeline."""
    start = time.perf_counter()
    reasoning_steps: List[str] = []
    tools_called: List[AIToolTrace] = []
    citations: List[AICitation] = []
    recommended_actions: List[AIRecommendedAction] = []

    # 1. Input Guardrails
    decision = evaluate_input_guardrails(query)
    reasoning_steps.append(f"Input guardrail check: {decision.status} ({decision.reason})")

    if not decision.allowed:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        answer = (
            f"Request blocked by safety/domain guardrail: {decision.reason} "
            "Please ask about campus shuttle routes (R1, R2, R3), stop ETAs, wheelchair accessibility, "
            "night-safe escorts, or live service delays."
        )
        if persist_interaction:
            db.add(
                AIInteraction(
                    user_id=user_id,
                    query=query,
                    response_summary=answer[:400],
                    guardrail_status=decision.status,
                    guardrail_reason=decision.reason,
                    tools_called_json="[]",
                    citations_json="[]",
                    confidence_score=1.0,
                    latency_ms=latency_ms,
                )
            )
            db.commit()
        return AIQueryResponse(
            answer=answer,
            guardrail_status=decision.status,
            guardrail_reason=decision.reason,
            confidence_score=1.0,
            latency_ms=latency_ms,
            provider_used="guardrail-enforcer",
            reasoning_steps=reasoning_steps,
            tools_called=[],
            citations=[],
            recommended_actions=[],
        )

    clean_query = decision.sanitized_query
    lower_q = clean_query.lower()
    needs_wheelchair = requires_wheelchair or ("wheelchair" in lower_q or "accessible" in lower_q)

    # 2. Vector RAG Search
    rag_hits = tool_search_knowledge_base(db, clean_query, top_k=3)
    tools_called.append(
        AIToolTrace(
            tool_name="search_knowledge_base",
            arguments={"query": clean_query, "top_k": 3},
            summary=f"Retrieved {len(rag_hits)} grounded policy/advisory chunks.",
        )
    )
    for hit in rag_hits:
        citations.append(
            AICitation(
                source_title=hit["source_title"],
                category=hit["category"],
                relevance_score=hit["relevance_score"],
                excerpt=hit["excerpt"],
            )
        )
    reasoning_steps.append(f"Vector RAG retrieved {len(rag_hits)} relevant campus transit documents.")

    # 3. Deterministic Tool Calling: Stops, Live Route ETA, Active Incidents
    origin_stop, dest_stop = tool_extract_stops_from_query(db, clean_query)
    route_options = tool_estimate_route_eta(db, origin_stop, dest_stop, needs_wheelchair)
    tools_called.append(
        AIToolTrace(
            tool_name="estimate_route_eta",
            arguments={
                "origin": origin_stop.code if origin_stop else None,
                "destination": dest_stop.code if dest_stop else None,
                "requires_wheelchair": needs_wheelchair,
            },
            summary=f"Evaluated {len(route_options)} matching active campus shuttle route(s).",
        )
    )

    incidents = tool_check_active_incidents(db)
    tools_called.append(
        AIToolTrace(
            tool_name="check_active_incidents",
            arguments={},
            summary=f"Found {len(incidents)} active campus service incident(s).",
        )
    )

    # 4. Grounded Synthesis
    parts: List[str] = []
    trip_plan = None
    if origin_stop and dest_stop and route_options:
        best = route_options[0]
        trip_plan = AITripPlan(
            route_code=best["route_code"],
            route_name=best["route_name"],
            boarding_stop=origin_stop.name,
            destination_stop=dest_stop.name,
            estimated_wait_minutes=best["estimated_wait_minutes"],
            total_eta_minutes=best["total_eta_minutes"],
            wheelchair_accessible=best["wheelchair_accessible"],
            active_delay_minutes=best["active_delay_minutes"],
        )
        parts.append(
            f"Best option from {origin_stop.name} to {dest_stop.name}: "
            f"Route {best['route_code']} ({best['route_name']}), with an estimated wait of "
            f"{best['estimated_wait_minutes']} min and total trip ETA of {best['total_eta_minutes']} min "
            f"(active shuttles: {', '.join(best['active_shuttles']) or 'dispatch pool'})."
        )
        if best["active_delay_minutes"] > 0:
            parts.append(
                f"Note: Route {best['route_code']} currently has a {best['active_delay_minutes']}-minute reported delay."
            )
        recommended_actions.append(
            AIRecommendedAction(
                label=f"Book Route {best['route_code']} ({origin_stop.code} -> {dest_stop.code})",
                action_type="create_ride_request",
                origin_stop_id=origin_stop.id,
                destination_stop_id=dest_stop.id,
                route_code=best["route_code"],
                requires_wheelchair=needs_wheelchair,
            )
        )
        reasoning_steps.append(
            f"Selected Route {best['route_code']} as fastest grounded match ({best['total_eta_minutes']} min total)."
        )
    elif origin_stop and dest_stop and not route_options:
        parts.append(
            f"No single direct shuttle route links {origin_stop.name} to {dest_stop.name}"
            f"{' with wheelchair accessibility' if needs_wheelchair else ''}. "
            "You can transfer at Central Library (Route R1 / R2) or submit an on-demand pickup request for priority dispatch."
        )
        recommended_actions.append(
            AIRecommendedAction(
                label=f"Request On-Demand Pickup ({origin_stop.code} -> {dest_stop.code})",
                action_type="create_ride_request",
                origin_stop_id=origin_stop.id,
                destination_stop_id=dest_stop.id,
                requires_wheelchair=needs_wheelchair,
            )
        )
    else:
        if "delay" in lower_q or "incident" in lower_q or "disruption" in lower_q:
            if incidents:
                inc_text = "; ".join(
                    f"Route {i['route_code'] or 'Campus'}: {i['title']} (+{i['delay_minutes']} min)"
                    for i in incidents
                )
                parts.append(f"Active campus transit incidents: {inc_text}.")
            else:
                parts.append("All campus shuttle routes (R1, R2, R3) are currently operating with no reported delays.")
        elif needs_wheelchair:
            acc_routes = [r["route_code"] for r in route_options if r["wheelchair_accessible"]]
            parts.append(
                f"Wheelchair-accessible low-floor shuttles operate on Routes {', '.join(acc_routes) or 'R1, R2'} "
                "(vehicles EV-101 and EV-102). Enable 'Wheelchair Accessible' in the Ride Request form for priority dispatch."
            )
        elif rag_hits:
            parts.append(rag_hits[0]["full_content"])
        else:
            parts.append(
                "Active campus routes include R1 (Academic Core Loop, 8 min headway), "
                "R2 (Hostel-Library Express, 10 min headway), and R3 (Research Park & Metro Connector, 15 min headway)."
            )

    if rag_hits and len(parts) == 1 and origin_stop and dest_stop:
        parts.append(f"Policy reference ({rag_hits[0]['source_title']}): {rag_hits[0]['excerpt']}")

    grounded_draft = " ".join(parts)
    final_answer, provider_used = _optional_llm_polish(clean_query, grounded_draft)

    # 5. Output Guardrail (Anti-Hallucination Check)
    valid_codes = {r.code for r in db.query(Route).all()}
    ok_grounding, grounding_note = verify_output_grounding(final_answer, valid_codes)
    reasoning_steps.append(f"Output grounding verification: {grounding_note}")
    if not ok_grounding:
        final_answer = grounded_draft
        provider_used = "local:grounded-fallback-after-guardrail"

    top_rel = rag_hits[0]["relevance_score"] if rag_hits else 0.55
    confidence = round(min(0.98, 0.65 + 0.3 * top_rel + (0.08 if route_options else 0.0)), 3)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    if persist_interaction:
        db.add(
            AIInteraction(
                user_id=user_id,
                query=clean_query,
                response_summary=final_answer[:500],
                guardrail_status=decision.status,
                guardrail_reason=decision.reason,
                tools_called_json=json.dumps([t.model_dump() for t in tools_called]),
                citations_json=json.dumps([c.model_dump() for c in citations]),
                confidence_score=confidence,
                latency_ms=latency_ms,
            )
        )
        db.commit()

    return AIQueryResponse(
        answer=final_answer,
        guardrail_status=decision.status,
        guardrail_reason=decision.reason,
        confidence_score=confidence,
        latency_ms=latency_ms,
        provider_used=provider_used,
        trip_plan=trip_plan,
        reasoning_steps=reasoning_steps,
        tools_called=tools_called,
        citations=citations,
        recommended_actions=recommended_actions,
    )
