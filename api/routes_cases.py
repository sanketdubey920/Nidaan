"""Health, Issue Case, and officer feedback API routes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from fastapi import APIRouter, HTTPException, Request

from app.config import is_demo_mode
from app.engine import EngineState
from app.security import PostRateLimiter
from models.schemas import FeedbackEntry, FeedbackRequest, IssueCase

router = APIRouter(prefix="/api", tags=["cases"])
_rate_limiter = PostRateLimiter()


def _engine(request: Request) -> EngineState:
    return cast(EngineState, request.app.state.engine)


@router.get("/health")
def health(request: Request) -> dict[str, object]:
    """Return service health and dataset status."""
    state = _engine(request)
    return {
        "status": "ok",
        "complaints_loaded": len(state.complaints),
        "cases_detected": len(state.cases),
        "demo_data": is_demo_mode(),
    }


@router.get("/cases", response_model=list[IssueCase])
def list_cases(request: Request, ward: str | None = None) -> list[IssueCase]:
    """List Issue Cases sorted by transparent priority score."""
    state = _engine(request)
    if ward:
        return [c for c in state.cases if c.ward == ward]
    return state.cases


@router.get("/cases/{case_id}", response_model=IssueCase)
def get_case(case_id: str, request: Request) -> IssueCase:
    """Retrieve a single Issue Case by ID."""
    case = _engine(request).get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")
    return case


@router.post("/cases/{case_id}/feedback", response_model=FeedbackEntry)
def submit_feedback(
    case_id: str, payload: FeedbackRequest, request: Request
) -> FeedbackEntry:
    """Record officer Accept/Reject decision with reason and timestamp."""
    _rate_limiter.check(request)
    state = _engine(request)
    case = state.get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    entry = FeedbackEntry(
        case_id=case_id,
        decision=payload.decision,
        reason=payload.reason,
        action_completed=payload.action_completed,
        timestamp=datetime.now(UTC).isoformat(),
    )
    state.feedbacks.append(entry)
    state.log_audit(
        "OFFICER_FEEDBACK",
        case_id,
        f"Decision={payload.decision.value}; completed={payload.action_completed}.",
    )
    return entry
