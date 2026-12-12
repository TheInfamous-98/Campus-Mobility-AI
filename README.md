# CampusFlow AI — Campus Mobility & Route Intelligence Platform

Production-style full-stack campus transport platform combining modern software engineering with explainable, guardrailed applied AI. Built with **Next.js (React + TypeScript + Tailwind)**, **Python FastAPI**, **PostgreSQL + pgvector**, **JWT/RBAC**, **RAG + Tool-Calling AI**, **Automated AI Evaluation**, **Audit Logging**, **Docker**, and **GitHub Actions CI**.

---

## Key Capabilities

1. **End-to-End Campus Mobility Workflow**
   - Browse live campus shuttle routes, stops, headways, accessibility availability, and active advisories.
   - Request a shuttle ride or wheelchair-accessible pickup with asynchronous shuttle dispatch matching & ETA calculation.
   - Track ride lifecycle (`pending` -> `assigned` -> `in_progress` -> `completed` / `cancelled`) with driver updates and incident reporting.

2. **Explainable, Guardrailed AI Route Advisor (RAG + Tool Calling)**
   - **Input Guardrails**: Blocks prompt-injection attempts, enforces campus-mobility domain scope, and redacts sensitive PII before inference.
   - **Vector Search (RAG)**: Retrieves grounded campus policies, shuttle schedules, night-safe escort rules, and live incidents via `pgvector` cosine similarity (with an automatic zero-key deterministic fallback for local demos).
   - **Auditable Tool Calling**: Invokes typed domain tools (`get_live_routes`, `estimate_route_eta`, `check_active_incidents`, `find_accessible_shuttles`) and returns step-by-step reasoning traces, source citations, confidence scores, and one-click actionable route/booking recommendations.
   - **Output Guardrails**: Validates cited route codes against live database records to prevent hallucinated shuttles or schedules.

3. **Security, RBAC & Observability**
   - JWT Bearer authentication with salted PBKDF2-SHA256 password hashing and role-based access control (`student`, `driver`, `admin`).
   - Structured JSON logging with `X-Request-ID` correlation IDs, `X-Process-Time-Ms` latency headers, centralized error envelopes, and `/health`, `/ready`, and `/metrics` endpoints.
   - Immutable **Audit Trail** recording authentication events, ride state changes, incident reports, AI queries, guardrail blocks, and admin evaluation runs.

4. **Admin & Mentor Control Center**
   - Real-time mobility KPIs (rides, completion rate, average ETA, active incidents, shuttle occupancy).
   - AI Evaluation & Guardrails dashboard with one-click benchmark execution against a labeled golden dataset (`backend/app/ai/eval_dataset.json`).

---

## Quick Start (Docker — Recommended)

### Prerequisites
- Docker Desktop / Docker Engine + Docker Compose v2

### Steps
```bash
# 1. Clone / extract the project and enter the directory
cd campus-mobility-ai

# 2. Copy environment template
cp .env.example .env

# 3. Build and start PostgreSQL (pgvector), FastAPI backend, and Next.js frontend
docker compose up --build
```

Once running:
- **Frontend Web App**: http://localhost:3000
- **Backend API (Swagger / OpenAPI)**: http://localhost:8000/docs
- **Backend ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

> **Zero-Key Demo Mode**: By default (`AI_PROVIDER=local`), the AI advisor runs using the built-in deterministic TF-IDF/hash vector engine + tool-calling synthesizer so you can demo every feature without external API keys. To use OpenAI or Gemini LLMs, set `AI_PROVIDER=openai` (with `OPENAI_API_KEY`) or `AI_PROVIDER=gemini` (with `GEMINI_API_KEY`) in `.env`.

---

## Demo Accounts (Pre-Seeded on Startup)

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Student** | `student@campus.edu` | `Student@123` | View routes, request/cancel rides, use AI Route Advisor |
| **Driver** | `driver@campus.edu` | `Driver@123` | View assigned rides, update ride status, report route incidents |
| **Admin** | `admin@campus.edu` | `Admin@123` | Full access + Analytics, Audit Logs, AI Evaluation Suite |

---

## Local Development (Without Docker)

### Start the local demo

After installing the backend and frontend dependencies below, run this from the project directory:

```bash
python start_local.py
```

The launcher waits for the database and frontend to respond before printing the app URL. It uses local AI without API keys and SQLite by default. Press Ctrl+C to stop both servers. If another server is using port 3000 or 8000, stop it before launching.

### 1. Database (PostgreSQL + pgvector)
Start PostgreSQL 16 with `pgvector`, create database `campus_mobility`, and set `DATABASE_URL` in `.env`.
*(For quick local testing without PostgreSQL, you can set `DATABASE_URL=sqlite:///./campus_mobility.db` — the app automatically adapts vector storage to JSON cosine similarity when running on SQLite.)*

### 2. Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend (Next.js)
```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

---

## Running Automated Tests

```bash
cd backend
pytest -v
```

Tests cover:
- Authentication, password hashing, JWT validation, and RBAC enforcement (`test_auth_rbac.py`)
- End-to-end ride booking, async dispatch matching, driver status transitions, and incident reporting (`test_mobility_workflow.py`)
- AI input/output guardrails (prompt injection, out-of-scope blocking, PII redaction), tool-calling RAG pipeline, and benchmark evaluator (`test_ai_guardrails_eval.py`)

---

## Documentation
- [System Architecture, Design Thinking, Git Workflow & Viva Prep](docs/ARCHITECTURE.md)
- [PostgreSQL + pgvector ERD Schema](docs/ERD.sql)
