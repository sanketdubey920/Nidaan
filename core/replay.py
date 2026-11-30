"""Time-travel Replay simulator comparing engine detection to manual baseline (FR-12)."""

from __future__ import annotations

from datetime import timedelta

from app.config import REPLAY_BASELINE_PENDING_THRESHOLD
from core.alerts import detect_burst_alerts
from core.cases import build_issue_cases
from core.causes import CauseClassifier
from core.features import TfidfConceptBackend
from models.schemas import ClosureType, ComplaintRecord


def run_replay(
    complaints: list[ComplaintRecord],
    week: int,
    classifier: CauseClassifier,
) -> dict[str, object]:
    """Re-run detection up to the given week (1-based) and report lead time."""
    if not complaints:
        return {
            "week": week,
            "complaints_seen": 0,
            "cases_detected": 0,
            "alerts_detected": 0,
            "first_engine_week": None,
            "manual_baseline_week": None,
            "lead_time_weeks": 0.0,
            "top_cases": [],
        }

    min_dt = min(c.created_at for c in complaints)
    cutoff = min_dt + timedelta(weeks=max(1, week))
    subset = [c for c in complaints if c.created_at <= cutoff]

    backend = TfidfConceptBackend()
    vecs = backend.fit_transform([c.text for c in subset])
    cases = build_issue_cases(subset, vecs, classifier, reference_now=cutoff)
    alerts = detect_burst_alerts(subset)

    first_engine_week = (
        max(1, ((min(c.last_seen for c in cases) - min_dt).days // 7) + 1)
        if cases
        else None
    )

    # Manual baseline: week when cumulative PENDING complaints reach threshold (30)
    manual_week: int | None = None
    cum_pending = 0
    for c in sorted(complaints, key=lambda x: x.created_at):
        if c.closure_type == ClosureType.PENDING:
            cum_pending += 1
        if cum_pending >= REPLAY_BASELINE_PENDING_THRESHOLD:
            manual_week = max(1, ((c.created_at - min_dt).days // 7) + 1)
            break

    lead_weeks = (
        float(max(0, manual_week - first_engine_week))
        if (manual_week is not None and first_engine_week is not None)
        else 0.0
    )

    return {
        "week": week,
        "complaints_seen": len(subset),
        "cases_detected": len(cases),
        "alerts_detected": len(alerts),
        "first_engine_week": first_engine_week,
        "manual_baseline_week": manual_week,
        "lead_time_weeks": lead_weeks,
        "top_cases": [c.model_dump(mode="json") for c in cases[:5]],
    }
