from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import admin, ai, auth, incidents, rides, routes

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(routes.router)
api_router.include_router(rides.router)
api_router.include_router(incidents.router)
api_router.include_router(ai.router)
api_router.include_router(admin.router)
