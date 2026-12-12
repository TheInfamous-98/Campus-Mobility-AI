from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.ai.embeddings import cosine_similarity, embed_text
from app.db.models import Incident, KnowledgeChunk, Route, Shuttle, Stop


def tool_search_knowledge_base(db: Session, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Vector similarity retrieval over campus transit policies and live advisories."""
    q_vec = embed_text(query)
    chunks = db.query(KnowledgeChunk).all()
    scored = []
    for chunk in chunks:
        try:
            c_vec = json.loads(chunk.embedding_json)
        except Exception:
            c_vec = embed_text(chunk.content)
        score = cosine_similarity(q_vec, c_vec)
        # Small lexical boost for exact domain term overlap
        q_terms = set(query.lower().split())
        c_terms = set(chunk.content.lower().split())
        lexical_overlap = len(q_terms & c_terms) / max(1, len(q_terms))
        combined = round(min(1.0, 0.75 * score + 0.25 * lexical_overlap), 3)
        scored.append((combined, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "source_title": chunk.source_title,
            "category": chunk.category,
            "relevance_score": score,
            "excerpt": chunk.content[:240],
            "full_content": chunk.content,
        }
        for score, chunk in scored[:top_k]
        if score > 0.08
    ]


def tool_extract_stops_from_query(db: Session, query: str) -> Tuple[Optional[Stop], Optional[Stop]]:
    """Identify origin and destination campus stops mentioned in natural language."""
    lower = query.lower()
    stops = db.query(Stop).all()
    matches: List[Tuple[int, Stop]] = []

    alias_map = {
        "MG": ["main gate", "metro", "south entrance", "mg"],
        "LIB": ["central library", "library", "lib"],
        "ENG": ["engineering", "engineering block", "eng"],
        "NH": ["north hostel", "hostel", "hostels", "nh"],
        "IH": ["innovation", "research hub", "research park", "ih"],
        "SC": ["sports", "sports complex", "gym", "sc"],
    }

    for stop in stops:
        aliases = alias_map.get(stop.code, [stop.name.lower(), stop.code.lower()])
        best_pos = None
        for alias in aliases:
            idx = lower.find(alias)
            if idx != -1 and (best_pos is None or idx < best_pos):
                best_pos = idx
        if best_pos is not None:
            matches.append((best_pos, stop))

    matches.sort(key=lambda item: item[0])
    if len(matches) >= 2:
        return matches[0][1], matches[1][1]
    if len(matches) == 1:
        return matches[0][1], None
    return None, None


def tool_estimate_route_eta(
    db: Session,
    origin_stop: Optional[Stop],
    destination_stop: Optional[Stop],
    requires_wheelchair: bool = False,
) -> List[Dict[str, Any]]:
    """Deterministic SQL tool: find matching routes, live delays, occupancy, and ETA."""
    routes = db.query(Route).filter(Route.is_active.is_(True)).all()
    results: List[Dict[str, Any]] = []

    stops_accessible = all(
        stop.wheelchair_accessible for stop in (origin_stop, destination_stop) if stop is not None
    )
    for route in routes:
        wheelchair_accessible = route.wheelchair_accessible and stops_accessible
        if requires_wheelchair and not wheelchair_accessible:
            continue
        stop_map = {rs.stop_id: (rs.stop_order, rs.minutes_from_start) for rs in route.route_stops}
        if origin_stop and destination_stop:
            if origin_stop.id not in stop_map or destination_stop.id not in stop_map:
                continue
            travel_min = abs(stop_map[destination_stop.id][1] - stop_map[origin_stop.id][1])
        elif origin_stop:
            if origin_stop.id not in stop_map:
                continue
            travel_min = 6
        else:
            travel_min = route.headway_minutes

        delay = sum(
            inc.delay_minutes
            for inc in db.query(Incident)
            .filter(Incident.route_id == route.id, Incident.is_active.is_(True))
            .all()
        )
        wait_min = max(3, route.headway_minutes // 2 + delay)
        shuttles = db.query(Shuttle).filter(Shuttle.route_id == route.id, Shuttle.status == "active").all()
        vehicle_codes = [s.vehicle_code for s in shuttles]

        results.append(
            {
                "route_code": route.code,
                "route_name": route.name,
                "headway_minutes": route.headway_minutes,
                "active_delay_minutes": delay,
                "estimated_wait_minutes": wait_min,
                "estimated_travel_minutes": travel_min,
                "total_eta_minutes": wait_min + travel_min,
                "wheelchair_accessible": wheelchair_accessible,
                "active_shuttles": vehicle_codes,
            }
        )

    results.sort(key=lambda item: item["total_eta_minutes"])
    return results


def tool_check_active_incidents(db: Session) -> List[Dict[str, Any]]:
    """Return all currently active campus transit incidents and delays."""
    incidents = db.query(Incident).filter(Incident.is_active.is_(True)).all()
    output = []
    for inc in incidents:
        route_code = None
        if inc.route_id:
            route = db.query(Route).filter(Route.id == inc.route_id).first()
            route_code = route.code if route else None
        output.append(
            {
                "id": inc.id,
                "route_code": route_code,
                "severity": inc.severity,
                "title": inc.title,
                "description": inc.description,
                "delay_minutes": inc.delay_minutes,
            }
        )
    return output
