"""Closure Integrity Score (CIS) and boomerang detection (FR-6).

All scores are computed strictly at office/process level (department + ward unit),
never per individual officer, and suppressed when n < 5 (k-anonymity).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
from numpy.typing import NDArray

from app.config import (
    BOOMERANG_COSINE_THRESHOLD,
    BOOMERANG_WINDOW_DAYS,
    CIS_BAND_HEALTHY,
    CIS_BAND_WATCH,
    CIS_WEIGHT_BOOMERANG,
    CIS_WEIGHT_FORCE_CLOSURE,
    CIS_WEIGHT_MISMATCH,
    CIS_WEIGHT_TEMPLATE_REMARK,
    K_ANONYMITY_MIN_COUNT,
    MISMATCH_COSINE_THRESHOLD,
    TEMPLATE_REMARK_MIN_COUNT,
    TEMPLATE_REMARK_WINDOW_DAYS,
)
from core.features import EmbeddingBackend, cosine_similarity_pair
from core.normalize import normalize_text
from models.schemas import ClosureType, ComplaintRecord, IntegrityUnitScore


def _cis_band(score: float) -> str:
    """Map numeric CIS to healthy / watch / review band."""
    if score >= CIS_BAND_HEALTHY:
        return "healthy"
    if score >= CIS_BAND_WATCH:
        return "watch"
    return "review"


def _compute_unit_boomerang_rate(
    unit_indices: list[int],
    complaints: list[ComplaintRecord],
    vectors: NDArray[np.float32],
    all_ward_service_indices: dict[tuple[str, str], list[int]],
) -> float:
    """Compute boomerangs / resolved for a unit."""
    resolved_indices = [
        i
        for i in unit_indices
        if complaints[i].closure_type == ClosureType.RESOLVED
        and complaints[i].closed_at is not None
    ]
    if not resolved_indices:
        return 0.0
    boomerangs = 0
    for i in resolved_indices:
        c_i = complaints[i]
        candidates = all_ward_service_indices.get((c_i.ward, c_i.service_category), [])
        for j in candidates:
            if i == j:
                continue
            c_j = complaints[j]
            if c_i.closed_at is None:
                continue
            delta_days = (c_j.created_at - c_i.closed_at).total_seconds() / 86400.0
            if (
                0.0 < delta_days <= BOOMERANG_WINDOW_DAYS
                and float(np.dot(vectors[i], vectors[j])) >= BOOMERANG_COSINE_THRESHOLD
            ):
                boomerangs += 1
                break
    return boomerangs / len(resolved_indices)


def _compute_template_remark_rate(closed_items: list[ComplaintRecord]) -> float:
    """Compute share of closed items using a remark repeated >=5 times in 30 days."""
    if not closed_items:
        return 0.0
    by_remark: dict[str, list[ComplaintRecord]] = defaultdict(list)
    for c in closed_items:
        norm_r = normalize_text(c.closure_remark)
        if norm_r:
            by_remark[norm_r].append(c)

    flagged_ids: set[str] = set()
    for items in by_remark.values():
        if len(items) < TEMPLATE_REMARK_MIN_COUNT:
            continue
        sorted_items = sorted(items, key=lambda x: x.closed_at or x.created_at)
        for idx, anchor in enumerate(sorted_items):
            t0 = anchor.closed_at or anchor.created_at
            window_matches = [
                m
                for m in sorted_items[idx:]
                if ((m.closed_at or m.created_at) - t0).days
                <= TEMPLATE_REMARK_WINDOW_DAYS
            ]
            if len(window_matches) >= TEMPLATE_REMARK_MIN_COUNT:
                for m in window_matches:
                    flagged_ids.add(m.complaint_id)
    return len(flagged_ids) / len(closed_items)


def _compute_mismatch_rate(
    unit_indices: list[int],
    complaints: list[ComplaintRecord],
    vectors: NDArray[np.float32],
    backend: EmbeddingBackend,
) -> float:
    """Compute share of RESOLVED complaints with cosine(remark, complaint) < 0.15."""
    resolved = [
        i for i in unit_indices if complaints[i].closure_type == ClosureType.RESOLVED
    ]
    if not resolved:
        return 0.0
    remarks = [complaints[i].closure_remark for i in resolved]
    remark_vecs = backend.transform(remarks)
    mismatches = 0
    for pos, idx in enumerate(resolved):
        sim = cosine_similarity_pair(vectors[idx], remark_vecs[pos])
        if sim < MISMATCH_COSINE_THRESHOLD:
            mismatches += 1
    return mismatches / len(resolved)


def compute_integrity_scores(
    complaints: list[ComplaintRecord],
    vectors: NDArray[np.float32],
    backend: EmbeddingBackend,
) -> list[IntegrityUnitScore]:
    """Compute Closure Integrity Score per (department, ward unit) with k-anonymity."""
    ws_index: dict[tuple[str, str], list[int]] = defaultdict(list)
    unit_groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for idx, c in enumerate(complaints):
        ws_index[(c.ward, c.service_category)].append(idx)
        if c.closure_type != ClosureType.PENDING:
            unit_groups[(c.department, c.ward)].append(idx)

    results: list[IntegrityUnitScore] = []
    for (dept, unit), indices in sorted(unit_groups.items()):
        total_closed = len(indices)
        if total_closed < K_ANONYMITY_MIN_COUNT:
            results.append(
                IntegrityUnitScore(
                    department=dept,
                    unit_name=unit,
                    total_closed=total_closed,
                    suppressed=True,
                    suppression_reason=f"Suppressed (n={total_closed} < {K_ANONYMITY_MIN_COUNT}) for k-anonymity.",
                )
            )
            continue

        closed_items = [complaints[i] for i in indices]
        boomerang_rate = _compute_unit_boomerang_rate(
            indices, complaints, vectors, ws_index
        )
        force_rate = (
            sum(1 for c in closed_items if c.closure_type == ClosureType.FORCE_CLOSED)
            / total_closed
        )
        template_rate = _compute_template_remark_rate(closed_items)
        mismatch_rate = _compute_mismatch_rate(indices, complaints, vectors, backend)

        penalty = (
            CIS_WEIGHT_BOOMERANG * boomerang_rate
            + CIS_WEIGHT_FORCE_CLOSURE * force_rate
            + CIS_WEIGHT_TEMPLATE_REMARK * template_rate
            + CIS_WEIGHT_MISMATCH * mismatch_rate
        )
        cis = round(max(0.0, min(100.0, 100.0 * (1.0 - penalty))), 1)
        results.append(
            IntegrityUnitScore(
                department=dept,
                unit_name=unit,
                total_closed=total_closed,
                suppressed=False,
                cis_score=cis,
                band=_cis_band(cis),
                boomerang_rate=round(boomerang_rate, 3),
                force_closure_rate=round(force_rate, 3),
                template_remark_rate=round(template_rate, 3),
                mismatch_rate=round(mismatch_rate, 3),
            )
        )
    results.sort(
        key=lambda r: (r.suppressed, r.cis_score if r.cis_score is not None else 999.0)
    )
    return results
