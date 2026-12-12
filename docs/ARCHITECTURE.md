# CampusFlow AI — System Architecture, Design Thinking & Engineering Guide

## 1. Design Thinking & Problem Framing

### Problem Statement
Large university campuses experience peak-hour shuttle congestion, unclear transfer connections, accessibility barriers for riders needing wheelchair-equipped vehicles, and uncommunicated service disruptions (weather, construction, campus events). Existing static PDF timetables do not adapt to live delays or answer operational questions reliably.

### Target Personas & User Stories
- **Student / Commuter (`student`)**: Needs a secure end-to-end workflow to check live routes, ask grounded route questions (with citations and clear ETAs), request a ride or accessible pickup, and track assignment status.
- **Shuttle Driver (`driver`)**: Needs a live dispatch queue to accept/start/complete ride requests and report route incidents that immediately inform riders and the AI engine.
- **Transport Admin / Mentor (`admin`)**: Needs operational KPIs, an immutable audit trail, and an AI evaluation dashboard to verify grounding, guardrail effectiveness, and latency.

---

## 2. High-Level Architecture

```mermaid
flowchart LR
    UI["Next.js 14 Frontend (React + Tailwind)"] -->|REST / OpenAPI + JWT| API["FastAPI Backend"]
    API --> AUTH["Auth & RBAC Layer (JWT + Roles)"]
    API --> WORKFLOW["Mobility Workflow & Async Dispatch"]
    API --> AI["AI Route Intelligence Engine"]
    AI --> GUARD["Input & Output Guardrails"]
    AI --> RAG["Vector Search (pgvector / Cosine)"]
    AI --> TOOLS["Domain Tool Caller (Routes, ETA, Incidents)"]
    API --> DB[("PostgreSQL 16 + pgvector")]
    API --> AUDIT["Structured Logs & Audit Trail"]
    API --> EVAL["AI Evaluation Runner"]
```

---

## 3. Data Model (ERD Summary)

Full DDL is provided in `docs/ERD.sql`. Core tables:
- `users` (`id`, `email`, `full_name`, `password_hash`, `role`, `is_active`, `created_at`)
- `stops` (`id`, `code`, `name`, `zone`, `latitude`, `longitude`, `wheelchair_accessible`)
- `routes` (`id`, `code`, `name`, `description`, `headway_minutes`, `is_active`, `wheelchair_accessible`)
- `route_stops` (`id`, `route_id`, `stop_id`, `stop_order`, `minutes_from_start`)
- `shuttles` (`id`, `vehicle_code`, `route_id`, `driver_id`, `capacity`, `current_occupancy`, `wheelchair_accessible`, `status`)
- `ride_requests` (`id`, `rider_id`, `origin_stop_id`, `destination_stop_id`, `assigned_route_id`, `assigned_shuttle_id`, `requires_wheelchair`, `status`, `estimated_wait_minutes`, `notes`, `created_at`, `updated_at`)
- `incidents` (`id`, `route_id`, `reported_by_id`, `severity`, `title`, `description`, `delay_minutes`, `is_active`, `created_at`)
- `knowledge_chunks` (`id`, `source_title`, `category`, `content`, `embedding_json`, `updated_at`)
- `ai_interactions` (`id`, `user_id`, `query`, `response_summary`, `guardrail_status`, `guardrail_reason`, `tools_called_json`, `citations_json`, `confidence_score`, `latency_ms`, `created_at`)
- `ai_eval_runs` (`id`, `triggered_by_id`, `total_cases`, `passed_cases`, `pass_rate`, `avg_grounding_score`, `guardrail_accuracy`, `avg_latency_ms`, `details_json`, `created_at`)
- `audit_logs` (`id`, `actor_id`, `actor_role`, `action`, `resource_type`, `resource_id`, `status`, `request_id`, `details_json`, `created_at`)

---

## 4. Applied-AI Design: Guardrails, RAG, Tool Calling & Evaluation

Unlike a raw LLM wrapper, every AI request passes through a **4-stage auditable pipeline**:
1. **Input Guardrails (`app/ai/guardrails.py`)**:
   - Detects prompt-injection patterns (e.g., *"ignore previous instructions"*, *"reveal system prompt"*).
   - Enforces domain boundaries (rejects unrelated requests like general homework, politics, or coding help).
   - Redacts PII (emails, phone numbers, ID numbers) before logging or LLM calls.
2. **Vector RAG Retrieval (`app/ai/embeddings.py`)**:
   - Searches `knowledge_chunks` using dense embeddings (OpenAI/Gemini when configured, or deterministic 128-dim hashed token embeddings in local mode) via cosine similarity.
3. **Deterministic Tool Calling (`app/ai/tools.py`)**:
   - Queries live PostgreSQL records (`get_live_routes`, `estimate_route_eta`, `check_active_incidents`, `find_accessible_shuttles`) so answers reflect real-time delays and shuttle occupancy rather than stale text.
4. **Output Guardrails & Explainability**:
   - Verifies that any route code cited in the response exists in the database.
   - Returns structured JSON with `answer`, `reasoning_steps`, `tools_called`, `citations`, `confidence_score`, `recommended_actions`, and `guardrail_status`.

---

## 5. Git Branching, PR & Code Review Workflow

Recommended repository workflow for grading/team review:
- `main`: Protected branch; deploys only after CI passes (`backend-test`, `frontend-build`, `docker-verify`).
- `develop`: Integration branch.
- Feature branches: `feat/auth-rbac`, `feat/ai-rag-guardrails`, `feat/admin-eval-dashboard`, `fix/dispatch-eta`.
- Pull Requests require: passing CI checks, updated unit/integration tests, OpenAPI schema check, and no committed `.env` secrets.

---

## 6. Individual Viva Preparation Talking Points

1. **Why FastAPI + PostgreSQL + pgvector?** FastAPI gives automatic Pydantic validation, async background tasks, and OpenAPI docs out of the box; PostgreSQL handles relational integrity (foreign keys for routes, stops, rides) while `pgvector` keeps vector embeddings in the same ACID database without operating a separate vector server.
2. **How do you prevent AI hallucinations?** Live route/ETA numbers come from deterministic SQL tools, policies come from RAG citations, and the output guardrail cross-checks cited route codes against the database before returning a response.
3. **How is the AI tested?** A labeled golden dataset (`eval_dataset.json`) runs through the full pipeline in CI and via `/api/v1/admin/evaluations/run`, measuring pass rate, grounding score, guardrail precision, and latency.
