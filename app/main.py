"""FastAPI entrypoint for NIDAAN web UI and REST API."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from api.routes_auth import router as auth_router
from api.routes_cases import router as cases_router
from api.routes_complaints import router as complaints_router
from api.routes_intelligence import router as intelligence_router
from api.routes_ops import router as ops_router
from api.routes_portals import router as portals_router
from api.routes_ssr import router as ssr_router
from app.config import (
    ALLOWED_HOSTS,
    ALLOWED_ORIGINS,
    ENV_NAME,
    STATIC_DIR,
    is_demo_mode,
    validate_production_secrets,
)
from app.engine import build_engine_state
from app.security import (
    CorrelationIdMiddleware,
    RequestBodyLimitMiddleware,
    SecurityHeadersMiddleware,
    configure_pii_safe_logging,
)
from database.seed import seed_database, seed_roles_only
from database.session import SessionLocal

_err_logger = logging.getLogger("nidaan.errors")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialise PII-safe logging, secrets guard, engine, and SQL database."""
    validate_production_secrets()
    configure_pii_safe_logging()
    state = build_engine_state()
    app.state.engine = state
    with SessionLocal() as db:
        if is_demo_mode():
            seed_database(db, state)
        else:
            seed_roles_only(db)
    yield


def _register_exception_handlers(app: FastAPI) -> None:
    """Register centralized safe JSON exception handlers with request IDs."""

    @app.exception_handler(SQLAlchemyError)
    async def _sqlalchemy_exc_handler(
        request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        req_id = getattr(request.state, "request_id", "unknown")
        _err_logger.exception(
            "database_error request_id=%s path=%s err=%s",
            req_id,
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "A database error occurred.", "request_id": req_id},
        )

    @app.exception_handler(Exception)
    async def _unhandled_exc_handler(request: Request, exc: Exception) -> JSONResponse:
        req_id = getattr(request.state, "request_id", "unknown")
        _err_logger.exception(
            "unhandled_error request_id=%s path=%s err=%s",
            req_id,
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error.", "request_id": req_id},
        )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    is_prod = ENV_NAME.lower() == "production"
    app = FastAPI(
        title="NIDAAN",
        description="Grievance Root-Cause Intelligence and Repeat-Complaint Prevention",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestBodyLimitMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    )
    _register_exception_handlers(app)

    for r in (
        auth_router,
        portals_router,
        complaints_router,
        intelligence_router,
        cases_router,
        ops_router,
        ssr_router,
    ):
        app.include_router(r)

    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    return app


app = create_app()
