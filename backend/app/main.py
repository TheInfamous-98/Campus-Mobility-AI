from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine, init_db

configure_logging(settings.log_level)
logger = logging.getLogger("campusflow.http")

REQUEST_METRICS = {"total_requests": 0, "error_requests": 0}


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    logger.info("CampusFlow AI backend initialized and seeded")
    yield


app = FastAPI(
    title="CampusFlow AI — Campus Mobility & Route Intelligence API",
    description=(
        "Production-style REST/OpenAPI backend for campus shuttle dispatch, "
        "guardrailed RAG + tool-calling route intelligence, audit logging, and AI evaluation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    start = time.perf_counter()
    REQUEST_METRICS["total_requests"] += 1

    response = await call_next(request)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    if response.status_code >= 500:
        REQUEST_METRICS["error_requests"] += 1

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(latency_ms)

    logger.info(
        "HTTP request completed",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": str(request.url.path),
            "status_code": response.status_code,
            "latency_ms": latency_ms,
        },
    )
    return response


register_exception_handlers(app)
app.include_router(api_router)


@app.get("/health", tags=["Observability"])
def health_check() -> dict:
    return {"status": "ok", "service": settings.app_name, "env": settings.app_env}


@app.get("/ready", tags=["Observability"])
def readiness_check() -> dict:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ready", "database": "connected"}


@app.get("/metrics", tags=["Observability"])
def basic_metrics() -> dict:
    return {
        "total_requests": REQUEST_METRICS["total_requests"],
        "error_requests": REQUEST_METRICS["error_requests"],
        "ai_provider": settings.ai_provider,
    }
