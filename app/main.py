"""FastAPI entrypoint for NIDAAN web UI and REST API."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from api.routes_auth import router as auth_router
from api.routes_cases import router as cases_router
from api.routes_complaints import router as complaints_router
from api.routes_intelligence import router as intelligence_router
from api.routes_ops import router as ops_router
from api.routes_portals import router as portals_router
from app.config import ALLOWED_ORIGINS, STATIC_DIR, TEMPLATES_DIR
from app.engine import build_engine_state
from app.i18n import UI_STRINGS, get_lang
from app.security import SecurityHeadersMiddleware, configure_pii_safe_logging
from core.replay import run_replay
from database.seed import seed_database
from database.session import SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialise PII-safe logging, analytics engine, and seed SQL database."""
    configure_pii_safe_logging()
    state = build_engine_state()
    app.state.engine = state
    with SessionLocal() as db:
        seed_database(db, state)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="NIDAAN",
        description="Grievance Root-Cause Intelligence and Repeat-Complaint Prevention",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "Authorization"],
    )
    app.include_router(auth_router)
    app.include_router(portals_router)
    app.include_router(complaints_router)
    app.include_router(intelligence_router)
    app.include_router(cases_router)
    app.include_router(ops_router)

    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

    def _ctx(request: Request, lang: str | None, active_nav: str) -> dict[str, object]:
        code = get_lang(lang)
        return {
            "request": request,
            "lang": code,
            "t": UI_STRINGS[code],
            "active_nav": active_nav,
        }

    @app.get("/", response_class=HTMLResponse)
    def page_dashboard(request: Request, lang: str | None = None) -> HTMLResponse:
        state = request.app.state.engine
        ctx = _ctx(request, lang, "dashboard")
        ctx.update(
            {
                "cases": state.cases,
                "burst_alerts": state.burst_alerts,
                "escalations": state.escalations,
                "cross_hints": state.cross_dept_hints,
                "silent_areas": state.silent_areas,
            }
        )
        return templates.TemplateResponse(request, "dashboard.html", ctx)

    @app.get("/cases/{case_id}", response_class=HTMLResponse)
    def page_case_detail(
        case_id: str, request: Request, lang: str | None = None
    ) -> HTMLResponse:
        state = request.app.state.engine
        case = state.get_case(case_id)
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found.")
        ctx = _ctx(request, lang, "dashboard")
        ctx.update(
            {
                "case": case,
                "feedbacks": [f for f in state.feedbacks if f.case_id == case_id],
            }
        )
        return templates.TemplateResponse(request, "case_detail.html", ctx)

    @app.get("/integrity", response_class=HTMLResponse)
    def page_integrity(request: Request, lang: str | None = None) -> HTMLResponse:
        state = request.app.state.engine
        ctx = _ctx(request, lang, "integrity")
        ctx["units"] = state.integrity
        return templates.TemplateResponse(request, "integrity.html", ctx)

    @app.get("/impact", response_class=HTMLResponse)
    def page_impact(
        request: Request, week: int = 12, lang: str | None = None
    ) -> HTMLResponse:
        state = request.app.state.engine
        impacts = [state.get_impact(i["intervention_id"]) for i in state.interventions]
        ctx = _ctx(request, lang, "impact")
        ctx.update(
            {
                "impacts": [im for im in impacts if im is not None],
                "replay": run_replay(
                    state.complaints, week=week, classifier=state.classifier
                ),
                "week": week,
                "wards": state.wards,
            }
        )
        return templates.TemplateResponse(request, "impact.html", ctx)

    @app.get("/intake", response_class=HTMLResponse)
    def page_intake(request: Request, lang: str | None = None) -> HTMLResponse:
        state = request.app.state.engine
        ctx = _ctx(request, lang, "intake")
        ctx["wards"] = state.wards
        return templates.TemplateResponse(request, "intake.html", ctx)

    @app.get("/scorecard", response_class=HTMLResponse)
    def page_scorecard(request: Request, lang: str | None = None) -> HTMLResponse:
        state = request.app.state.engine
        ctx = _ctx(request, lang, "scorecard")
        ctx["scorecard"] = state.get_scorecard()
        return templates.TemplateResponse(request, "scorecard.html", ctx)

    @app.get("/brief", response_class=HTMLResponse)
    def page_brief(request: Request, lang: str | None = None) -> HTMLResponse:
        state = request.app.state.engine
        ctx = _ctx(request, lang, "brief")
        ctx.update(
            {
                "top_cases": state.cases[:5],
                "burst_alerts": state.burst_alerts,
                "escalations": state.escalations,
                "cross_hints": state.cross_dept_hints[:3],
            }
        )
        return templates.TemplateResponse(request, "brief.html", ctx)

    @app.get("/audit", response_class=HTMLResponse)
    def page_audit(request: Request, lang: str | None = None) -> HTMLResponse:
        state = request.app.state.engine
        ctx = _ctx(request, lang, "audit")
        ctx["audit_log"] = list(reversed(state.audit_log))
        return templates.TemplateResponse(request, "audit.html", ctx)

    return app


app = create_app()
