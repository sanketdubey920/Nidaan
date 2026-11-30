"""Before/after Difference-in-Differences (DiD) impact tracker (FR-11)."""

from __future__ import annotations

from datetime import datetime, timedelta

from app.config import IMPACT_POST_WEEKS, IMPACT_PRE_WEEKS
from models.schemas import ComplaintRecord, ImpactResult


def compute_intervention_impact(
    intervention: dict[str, str],
    complaints: list[ComplaintRecord],
) -> ImpactResult:
    """Compute 8-week pre/post DiD against a matched control ward."""
    t_date = datetime.fromisoformat(intervention["intervention_date"])
    pre_start = t_date - timedelta(weeks=IMPACT_PRE_WEEKS)
    post_end = t_date + timedelta(weeks=IMPACT_POST_WEEKS)
    ward = intervention["ward"]
    ctrl = intervention["control_ward"]
    service = intervention["service_category"]

    def _count(target_ward: str, start: datetime, end: datetime) -> int:
        return sum(
            1
            for c in complaints
            if c.ward == target_ward
            and c.service_category == service
            and start <= c.created_at < end
        )

    pre_t = _count(ward, pre_start, t_date)
    post_t = _count(ward, t_date, post_end)
    pre_c = _count(ctrl, pre_start, t_date)
    post_c = _count(ctrl, t_date, post_end)
    did = (post_t - pre_t) - (post_c - pre_c)

    return ImpactResult(
        intervention_id=intervention["intervention_id"],
        ward=ward,
        control_ward=ctrl,
        service_category=service,
        intervention_date=intervention["intervention_date"],
        description=intervention["description"],
        pre_treated=pre_t,
        post_treated=post_t,
        pre_control=pre_c,
        post_control=post_c,
        did_change=did,
    )
