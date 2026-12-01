"""Composite Role-Portal API router (Admin, Official, Analyst, Public)."""

from __future__ import annotations

from fastapi import APIRouter

from api.routes_admin import router as admin_router
from api.routes_workspace import router as workspace_router

router = APIRouter(prefix="/api", tags=["portals"])
router.include_router(admin_router)
router.include_router(workspace_router)
