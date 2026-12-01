"""Operations, integrity, alerts, impact, replay, intake, brief, and audit routes."""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, HTTPException, Query, Request

from app.config import INTAKE_MATCH_COSINE_THRESHOLD
from app.engine import EngineState
from app.security import PostRateLimiter
from core.replay import run_replay
from models.schemas import (
    AuditEntry,
    EscalationCandidate,
    ImpactResult,
    IntakeCheckRequest,
    IntakeCheckResponse,
    IntegrityUnitScore,
    InterventionRequest,
    ScorecardMetrics,
)

router = APIRouter(prefix="/api", tags=["operations"])
_rate_limiter = PostRateLimiter()


def _engine(request: Request) -> EngineState:
    return cast(EngineState, request.app.state.engine)


@router.get("/integrity", response_model=list[IntegrityUnitScore])
def get_integrity(request: Request) -> list[IntegrityUnitScore]:
    """Return office/process-level Closure Integrity Scores (k-anonymised)."""
    return _engine(request).integrity


@router.get("/alerts", response_model=dict[str, object])
def get_alerts(request: Request) -> dict[str, object]:
    """Return EWMA burst alerts, cross-dept hints, and silent areas."""
    state = _engine(request)
    return {
        "burst_alerts": [a.model_dump(mode="json") for a in state.burst_alerts],
        "cross_dept_hints": [h.model_dump(mode="json") for h in state.cross_dept_hints],
        "silent_areas": [s.model_dump(mode="json") for s in state.silent_areas],
    }


@router.get("/escalations", response_model=list[EscalationCandidate])
def get_escalations(request: Request) -> list[EscalationCandidate]:
    """Return Escalation Radar multi-ward policy-gap candidates."""
    return _engine(request).escalations


@router.get("/scorecard", response_model=ScorecardMetrics)
def get_scorecard(request: Request) -> ScorecardMetrics:
    """Return live five-measure scorecard."""
    return _engine(request).get_scorecard()


@router.post("/interventions", response_model=ImpactResult)
def create_intervention(payload: InterventionRequest, request: Request) -> ImpactResult:
    """Log a preventive intervention and compute its indicative DiD impact."""
    _rate_limiter.check(request)
    state = _engine(request)
    new_id = f"INT-{len(state.interventions) + 1:03d}"
    record = {
        "intervention_id": new_id,
        "ward": payload.ward,
        "control_ward": payload.control_ward,
        "service_category": payload.service_category,
        "intervention_date": payload.intervention_date,
        "description": payload.description,
    }
    state.interventions.append(record)
    state.log_audit(
        "INTERVENTION_LOGGED",
        new_id,
        f"Logged intervention in {payload.ward} vs control {payload.control_ward}.",
    )
    impact = state.get_impact(new_id)
    if impact is None:
        raise HTTPException(status_code=500, detail="Failed to compute impact.")
    return impact


@router.get("/interventions/{intervention_id}/impact", response_model=ImpactResult)
def get_intervention_impact(intervention_id: str, request: Request) -> ImpactResult:
    """Retrieve DiD before/after impact for a logged intervention."""
    impact = _engine(request).get_impact(intervention_id)
    if impact is None:
        raise HTTPException(
            status_code=404, detail=f"Intervention {intervention_id} not found."
        )
    return impact


@router.get("/replay")
def replay_week(
    request: Request,
    week: int = Query(default=12, ge=1, le=26),
) -> dict[str, object]:
    """Re-run detection up to the chosen week and report lead time vs baseline."""
    state = _engine(request)
    return run_replay(state.complaints, week=week, classifier=state.classifier)


@router.post("/intake/check", response_model=IntakeCheckResponse)
def intake_check(payload: IntakeCheckRequest, request: Request) -> IntakeCheckResponse:
    """Check incoming complaint against open Issue Cases (Known-Issue Linking)."""
    _rate_limiter.check(request)
    state = _engine(request)
    matched, case, sim = state.check_intake(
        payload.ward,
        payload.service_category,
        payload.text,
        INTAKE_MATCH_COSINE_THRESHOLD,
    )
    if matched and case is not None:
        state.log_audit(
            "INTAKE_LINKED",
            case.case_id,
            f"Linked incoming intake in {payload.ward} to {case.case_id} (sim={sim}).",
        )
        return IntakeCheckResponse(
            matched=True,
            case_id=case.case_id,
            similarity=sim,
            message=(
                f"Known-Issue match: {case.case_id} ({case.cause.cause_type.value}) "
                f"is already active in {payload.ward}. Linked without creating a duplicate ticket."
            ),
            create_duplicate_ticket=False,
        )
    return IntakeCheckResponse(
        matched=False,
        similarity=sim,
        message="No matching open Issue Case found; proceed with standard ticket creation.",
        create_duplicate_ticket=True,
    )


@router.get("/brief")
def monday_brief(request: Request) -> dict[str, object]:
    """Return one-page Monday Brief data (top 5 cases, alerts, escalations)."""
    state = _engine(request)
    return {
        "demo_data": True,
        "top_cases": [c.model_dump(mode="json") for c in state.cases[:5]],
        "burst_alerts": [a.model_dump(mode="json") for a in state.burst_alerts],
        "escalations": [e.model_dump(mode="json") for e in state.escalations],
        "cross_dept_hints": [
            h.model_dump(mode="json") for h in state.cross_dept_hints[:3]
        ],
    }


@router.get("/audit", response_model=list[AuditEntry])
def get_audit_log(request: Request) -> list[AuditEntry]:
    """Return append-only PII-free audit log."""
    return _engine(request).audit_log
