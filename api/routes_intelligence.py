"""Composite Intelligence & Governance API router."""

from __future__ import annotations

from fastapi import APIRouter

from api.routes_intel_actions import router as actions_router
from api.routes_intel_analytics import router as analytics_router

router = APIRouter(prefix="/api", tags=["intelligence"])
router.include_router(analytics_router)
router.include_router(actions_router)
