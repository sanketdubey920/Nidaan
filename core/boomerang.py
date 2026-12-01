"""Pre-closure boomerang risk scoring (pure deterministic domain logic)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ActiveCaseSnapshot:
    """Minimal infrastructure-free projection of an active Issue Case."""

    issue_id: str
    title: str
    department: str
    district: str
    status: str
    complaint_count: int
    boomerang_count: int
    priority_score: float


def compute_preclosure_boomerang_risk(
    cases: list[ActiveCaseSnapshot],
    dept_avg_cis: dict[str, float],
    verified_issue_ids: set[str],
) -> list[dict[str, object]]:
    """Score active Issue Cases (0-100) for pre-closure boomerang (re-open) risk."""
    scored: list[dict[str, object]] = []
    for ic in cases:
        repeat_pts = min(40.0, (ic.boomerang_count / max(1, ic.complaint_count)) * 40.0)
        avg_cis = dept_avg_cis.get(ic.department, 50.0)
        integrity_pts = max(0.0, (100.0 - avg_cis) * 0.3)
        is_verified = ic.issue_id in verified_issue_ids
        unverified_pts = 0.0 if is_verified else 15.0
        urgency_pts = 15.0 if ic.priority_score >= 60 else 5.0

        risk_score = round(
            min(100.0, repeat_pts + integrity_pts + unverified_pts + urgency_pts), 1
        )
        tier = _risk_tier(risk_score)
        factors = _build_risk_factors(ic, avg_cis, is_verified)
        action_hint = (
            "Require field photo + citizen callback verification and verify root cause before closing."
            if risk_score >= 50
            else "Standard closure checklist with non-template resolution remark."
        )
        scored.append(
            {
                "issue_id": ic.issue_id,
                "title": ic.title,
                "department": ic.department,
                "district": ic.district,
                "status": ic.status,
                "boomerang_risk_score": risk_score,
                "risk_tier": tier,
                "risk_factors": factors,
                "recommended_preclosure_check": action_hint,
            }
        )

    scored.sort(
        key=lambda x: (
            val
            if isinstance((val := x.get("boomerang_risk_score")), int | float)
            else 0.0
        ),
        reverse=True,
    )
    return scored


def _risk_tier(score: float) -> str:
    if score >= 70:
        return "Critical"
    if score >= 50:
        return "High"
    if score >= 30:
        return "Moderate"
    return "Low"


def _build_risk_factors(
    ic: ActiveCaseSnapshot, avg_cis: float, is_verified: bool
) -> list[str]:
    factors: list[str] = []
    if ic.boomerang_count > 0:
        factors.append(f"{ic.boomerang_count} boomerang repeats in cluster")
    if avg_cis < 75.0:
        factors.append(f"Department CIS {round(avg_cis, 1)} (< 75 threshold)")
    if not is_verified:
        factors.append("Root cause unverified by official")
    if ic.priority_score >= 60:
        factors.append(f"High priority score ({round(ic.priority_score, 1)})")
    return factors
