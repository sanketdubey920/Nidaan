"""EWMA burst alerts, Escalation Radar, cross-department hints, and silent areas."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import timedelta

import numpy as np
from numpy.typing import NDArray

from app.config import (
    BURST_CONSECUTIVE_DAYS,
    BURST_MIN_DAILY_COUNT,
    BURST_Z_THRESHOLD,
    CROSS_DEPT_MAX_LAG_DAYS,
    CROSS_DEPT_MIN_CORR,
    CROSS_DEPT_MIN_DAYS,
    ESCALATION_MIN_L1_L2_SHARE,
    ESCALATION_MIN_WARDS,
    ESCALATION_WINDOW_DAYS,
    EWMA_LAMBDA,
    SEASONALITY_FACTORS,
    SILENT_AREA_LOW_RATE_FACTOR,
)
from core.normalize import extract_concept_tags
from models.schemas import (
    BurstAlert,
    ClosureType,
    ComplaintRecord,
    CrossDeptHint,
    EscalationCandidate,
    SilentArea,
)


def detect_burst_alerts(complaints: list[ComplaintRecord]) -> list[BurstAlert]:
    """Detect EWMA burst alerts per (ward, service_category) with seasonality."""
    if not complaints:
        return []
    min_day = min(c.created_at.date() for c in complaints)
    max_day = max(c.created_at.date() for c in complaints)
    num_days = (max_day - min_day).days + 1
    if num_days < 3:
        return []

    series: dict[tuple[str, str, str], list[int]] = defaultdict(lambda: [0] * num_days)
    for c in complaints:
        day_idx = (c.created_at.date() - min_day).days
        series[(c.district, c.ward, c.service_category)][day_idx] += 1

    alerts: list[BurstAlert] = []
    for (district, ward, service), counts in sorted(series.items()):
        if sum(counts) < BURST_MIN_DAILY_COUNT:
            continue
        mean = float(counts[0])
        var = 1.0
        consec = 0
        for d_idx, raw_cnt in enumerate(counts):
            cur_date = min_day + timedelta(days=d_idx)
            s_factor = SEASONALITY_FACTORS.get(cur_date.month, 1.0)
            adj_cnt = raw_cnt / s_factor
            std = max(0.75, math.sqrt(var))
            z_score = (adj_cnt - mean) / std
            if z_score >= BURST_Z_THRESHOLD and raw_cnt >= BURST_MIN_DAILY_COUNT:
                consec += 1
                if consec >= BURST_CONSECUTIVE_DAYS:
                    alerts.append(
                        BurstAlert(
                            ward=ward,
                            district=district,
                            service_category=service,
                            alert_date=cur_date.isoformat(),
                            count=raw_cnt,
                            z_score=round(z_score, 2),
                            seasonality_factor=s_factor,
                            explanation=(
                                f"EWMA burst: {raw_cnt} complaints on {cur_date.isoformat()} "
                                f"(z={z_score:.2f} >= {BURST_Z_THRESHOLD} for {consec} days, "
                                f"seasonality={s_factor})."
                            ),
                        )
                    )
                    break
            else:
                consec = 0
                mean = EWMA_LAMBDA * adj_cnt + (1.0 - EWMA_LAMBDA) * mean
                var = EWMA_LAMBDA * ((adj_cnt - mean) ** 2) + (1.0 - EWMA_LAMBDA) * var
    return alerts


def detect_escalations(complaints: list[ComplaintRecord]) -> list[EscalationCandidate]:
    """Flag concept clusters spanning >=5 wards in 60 days with >=60% L1/L2 closures."""
    if not complaints:
        return []
    max_dt = max(c.created_at for c in complaints)
    cutoff = max_dt - timedelta(days=ESCALATION_WINDOW_DAYS)
    recent = [c for c in complaints if c.created_at >= cutoff]

    by_concept: dict[tuple[str, str], list[ComplaintRecord]] = defaultdict(list)
    for c in recent:
        for tag in extract_concept_tags(c.text):
            by_concept[(tag, c.service_category)].append(c)

    candidates: list[EscalationCandidate] = []
    for (tag, service), items in sorted(by_concept.items()):
        wards = sorted({c.ward for c in items})
        if len(wards) < ESCALATION_MIN_WARDS:
            continue
        closed = [c for c in items if c.closure_type != ClosureType.PENDING]
        if not closed:
            continue
        l1_l2 = sum(1 for c in closed if c.escalation_level in ("L1", "L2"))
        share = l1_l2 / len(closed)
        if share >= ESCALATION_MIN_L1_L2_SHARE:
            candidates.append(
                EscalationCandidate(
                    concept_tag=tag,
                    service_category=service,
                    ward_count=len(wards),
                    wards=wards,
                    l1_l2_closed_share=round(share, 3),
                    complaint_count=len(items),
                    explanation=(
                        f"Concept [{tag}] ({service}) appeared in {len(wards)} wards over "
                        f"{ESCALATION_WINDOW_DAYS} days with {share:.0%} closed at L1/L2; "
                        f"suggest policy-level escalation."
                    ),
                )
            )
    candidates.sort(key=lambda x: x.ward_count, reverse=True)
    return candidates


def _best_lagged_correlation(
    x_full: NDArray[np.float64], y_full: NDArray[np.float64], num_days: int
) -> tuple[float, int]:
    """Compute highest lagged Pearson correlation across allowed lag days."""
    best_r, best_lag = 0.0, 0
    for lag in range(0, CROSS_DEPT_MAX_LAG_DAYS + 1):
        x_slice = x_full[: num_days - lag] if lag > 0 else x_full
        y_slice = y_full[lag:] if lag > 0 else y_full
        if len(x_slice) < CROSS_DEPT_MIN_DAYS:
            continue
        if np.std(x_slice) == 0 or np.std(y_slice) == 0:
            continue
        r_val = float(np.corrcoef(x_slice, y_slice)[0, 1])
        if r_val > best_r:
            best_r, best_lag = r_val, lag
    return best_r, best_lag


def _ward_cross_dept_hints(
    ward: str, dept_map: dict[str, NDArray[np.float64]], num_days: int
) -> list[CrossDeptHint]:
    """Compute lagged correlation hints between departments in a single ward."""
    hints: list[CrossDeptHint] = []
    depts = sorted(dept_map.keys())
    for src in depts:
        for tgt in depts:
            if src == tgt:
                continue
            x_full, y_full = dept_map[src], dept_map[tgt]
            if int(np.sum(x_full > 0)) < 5 or int(np.sum(y_full > 0)) < 5:
                continue
            best_r, best_lag = _best_lagged_correlation(x_full, y_full, num_days)
            if best_r >= CROSS_DEPT_MIN_CORR:
                hints.append(
                    CrossDeptHint(
                        ward=ward,
                        source_department=src,
                        target_department=tgt,
                        lag_days=best_lag,
                        correlation=round(best_r, 3),
                        days_observed=num_days,
                        explanation=(
                            f"Hypothesis: {src} spikes in {ward} correlate with "
                            f"{tgt} spikes {best_lag} day(s) later (r={best_r:.2f})."
                        ),
                    )
                )
    return hints


def detect_cross_dept_hints(complaints: list[ComplaintRecord]) -> list[CrossDeptHint]:
    """Find lagged Pearson correlations (0-3 days) between departments per ward."""
    if not complaints:
        return []
    min_day = min(c.created_at.date() for c in complaints)
    max_day = max(c.created_at.date() for c in complaints)
    num_days = (max_day - min_day).days + 1
    if num_days < CROSS_DEPT_MIN_DAYS:
        return []

    ward_dept: dict[str, dict[str, NDArray[np.float64]]] = defaultdict(dict)
    for c in complaints:
        if c.department not in ward_dept[c.ward]:
            ward_dept[c.ward][c.department] = np.zeros(num_days, dtype=float)
        ward_dept[c.ward][c.department][(c.created_at.date() - min_day).days] += 1.0

    hints: list[CrossDeptHint] = []
    for ward, dept_map in sorted(ward_dept.items()):
        hints.extend(_ward_cross_dept_hints(ward, dept_map, num_days))
    hints.sort(key=lambda h: h.correlation, reverse=True)
    return hints


def detect_silent_areas(
    complaints: list[ComplaintRecord],
    wards_meta: list[dict[str, str | int]],
) -> list[SilentArea]:
    """Identify wards with unusually low complaints per 1,000 residents."""
    if not wards_meta:
        return []
    counts: dict[str, int] = defaultdict(int)
    for c in complaints:
        counts[c.ward] += 1

    rates: list[tuple[dict[str, str | int], int, float]] = []
    for w in wards_meta:
        ward_id = str(w["ward"])
        pop = max(1, int(w["population"]))
        cnt = counts.get(ward_id, 0)
        rate = (cnt / pop) * 1000.0
        rates.append((w, cnt, rate))

    median_rate = float(np.median([r[2] for r in rates])) if rates else 0.0
    threshold = median_rate * SILENT_AREA_LOW_RATE_FACTOR
    silent: list[SilentArea] = []
    for w, cnt, rate in rates:
        if rate <= threshold:
            silent.append(
                SilentArea(
                    ward=str(w["ward"]),
                    district=str(w["district"]),
                    population=int(w["population"]),
                    complaint_count=cnt,
                    complaints_per_1k=round(rate, 3),
                    peer_median_per_1k=round(median_rate, 3),
                    explanation=(
                        f"{w['ward']} has {rate:.2f} complaints/1k residents vs peer median "
                        f"{median_rate:.2f}/1k; check intake accessibility."
                    ),
                )
            )
    silent.sort(key=lambda s: s.complaints_per_1k)
    return silent
