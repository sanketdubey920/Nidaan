"""Server-side rendered WCAG-compliant HTML routes for NIDAAN."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import TEMPLATES_DIR
from app.i18n import UI_STRINGS, get_lang
from core.replay import run_replay

router = APIRouter(tags=["ssr"])
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _ctx(request: Request, lang: str | None, active_nav: str) -> dict[str, object]:
    """Build shared Jinja template context with active language and nav."""
    code = get_lang(lang)
    return {
        "request": request,
        "lang": code,
        "t": UI_STRINGS[code],
        "active_nav": active_nav,
    }


@router.get("/", response_class=HTMLResponse)
def page_dashboard(request: Request, lang: str | None = None) -> HTMLResponse:
    """Render SSR overview dashboard."""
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


@router.get("/cases/{case_id}", response_class=HTMLResponse)
def page_case_detail(
    case_id: str, request: Request, lang: str | None = None
) -> HTMLResponse:
    """Render single Issue Case detail view."""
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


@router.get("/integrity", response_class=HTMLResponse)
def page_integrity(request: Request, lang: str | None = None) -> HTMLResponse:
    """Render Closure Integrity Score view."""
    state = request.app.state.engine
    ctx = _ctx(request, lang, "integrity")
    ctx["units"] = state.integrity
    return templates.TemplateResponse(request, "integrity.html", ctx)


@router.get("/impact", response_class=HTMLResponse)
def page_impact(
    request: Request, week: int = 12, lang: str | None = None
) -> HTMLResponse:
    """Render intervention DiD impact & replay view."""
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


@router.get("/intake", response_class=HTMLResponse)
def page_intake(request: Request, lang: str | None = None) -> HTMLResponse:
    """Render Known-Issue Intake linking form."""
    state = request.app.state.engine
    ctx = _ctx(request, lang, "intake")
    ctx["wards"] = state.wards
    return templates.TemplateResponse(request, "intake.html", ctx)


@router.get("/scorecard", response_class=HTMLResponse)
def page_scorecard(request: Request, lang: str | None = None) -> HTMLResponse:
    """Render live 5-measure scorecard view."""
    state = request.app.state.engine
    ctx = _ctx(request, lang, "scorecard")
    ctx["scorecard"] = state.get_scorecard()
    return templates.TemplateResponse(request, "scorecard.html", ctx)


@router.get("/brief", response_class=HTMLResponse)
def page_brief(request: Request, lang: str | None = None) -> HTMLResponse:
    """Render printable Monday executive brief."""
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


@router.get("/audit", response_class=HTMLResponse)
def page_audit(request: Request, lang: str | None = None) -> HTMLResponse:
    """Render PII-free SSR audit trail."""
    state = request.app.state.engine
    ctx = _ctx(request, lang, "audit")
    ctx["audit_log"] = list(reversed(state.audit_log))
    return templates.TemplateResponse(request, "audit.html", ctx)
