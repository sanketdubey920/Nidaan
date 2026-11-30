"""Transparent four-factor priority scoring for Issue Cases (FR-7)."""

from __future__ import annotations

import math

from app.config import (
    PRIORITY_AGE_DIVISOR_DAYS,
    PRIORITY_CRITICALITY,
    PRIORITY_DEFAULT_CRITICALITY,
)
from models.schemas import PriorityBreakdown


def get_criticality(service_category: str) -> int:
    """Return service criticality weight (water/health=3, power/roads=2, other=1)."""
    return PRIORITY_CRITICALITY.get(
        service_category.lower().strip(), PRIORITY_DEFAULT_CRITICALITY
    )


def compute_priority(
    distinct_complainants: int,
    boomerang_count: int,
    service_category: str,
    age_days: float,
) -> PriorityBreakdown:
    """Compute priority = ln(1+distinct)*(1+boomerangs)*criticality*(1+age/30)."""
    dc_factor = round(math.log1p(max(0, distinct_complainants)), 4)
    boom_factor = float(1 + max(0, boomerang_count))
    crit = get_criticality(service_category)
    age_factor = round(1.0 + max(0.0, age_days) / PRIORITY_AGE_DIVISOR_DAYS, 4)
    total = round(dc_factor * boom_factor * crit * age_factor, 3)
    return PriorityBreakdown(
        distinct_complainants_factor=dc_factor,
        boomerang_factor=boom_factor,
        criticality=crit,
        age_factor=age_factor,
        total_score=total,
    )
