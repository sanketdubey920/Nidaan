"""Issue Case clustering and evidence assembly (FR-4)."""

from __future__ import annotations

from datetime import datetime

import numpy as np
from sklearn.cluster import AgglomerativeClustering

from app.config import (
    BOOMERANG_COSINE_THRESHOLD,
    BOOMERANG_WINDOW_DAYS,
    CASE_DISTANCE_THRESHOLD,
    CASE_MAX_SPAN_DAYS,
    CASE_MIN_DISTINCT_COMPLAINANTS,
    SYMPTOM_LOOP_MIN_TEMP_RELIEF,
)
from core.causes import CauseClassifier
from core.dedup import (
    count_distinct_complainants,
    count_self_duplicates,
    group_by_block,
)
from core.normalize import extract_concept_tags
from core.priority import compute_priority
from core.redaction import redact_pii
from models.schemas import ActionType, ClosureType, ComplaintRecord, IssueCase


def _count_boomerangs_in_cluster(
    cluster_items: list[ComplaintRecord],
    cluster_vecs: np.ndarray,
) -> int:
    """Count resolved complaints followed by similar complaint within 30 days."""
    count = 0
    for i, c_i in enumerate(cluster_items):
        if c_i.closure_type != ClosureType.RESOLVED or c_i.closed_at is None:
            continue
        for j, c_j in enumerate(cluster_items):
            if i == j:
                continue
            delta_days = (c_j.created_at - c_i.closed_at).total_seconds() / 86400.0
            if 0.0 < delta_days <= BOOMERANG_WINDOW_DAYS:
                sim = float(np.dot(cluster_vecs[i], cluster_vecs[j]))
                if sim >= BOOMERANG_COSINE_THRESHOLD:
                    count += 1
                    break
    return count


def _cluster_block(
    indices: list[int],
    vectors: np.ndarray,
    distance_threshold: float,
) -> dict[int, list[int]]:
    """Run average-linkage cosine agglomerative clustering on one block."""
    if len(indices) == 1:
        return {0: indices}
    sub_vecs = vectors[indices]
    model = AgglomerativeClustering(
        n_clusters=None,
        metric="cosine",
        linkage="average",
        distance_threshold=distance_threshold,
    )
    labels = model.fit_predict(sub_vecs)
    grouped: dict[int, list[int]] = {}
    for pos, label in enumerate(labels):
        grouped.setdefault(int(label), []).append(indices[pos])
    return grouped


def _build_why_text(
    ward: str,
    service: str,
    distinct_cnt: int,
    dup_cnt: int,
    span_days: int,
    symptom_loop: bool,
    tags: list[str],
) -> str:
    """Generate plain-language explanation for why this Issue Case was formed."""
    tag_str = ", ".join(tags[:4]) if tags else service
    base = (
        f"Grouped {distinct_cnt} distinct complainants in {ward} ({service}) "
        f"over {span_days} days around concepts [{tag_str}]."
    )
    if dup_cnt > 0:
        base += f" Collapsed {dup_cnt} repeat/self-duplicate filings."
    if symptom_loop:
        base += " Flagged as symptom-loop (>=3 temporary reliefs, 0 root repairs)."
    return base


def build_issue_cases(
    complaints: list[ComplaintRecord],
    vectors: np.ndarray,
    classifier: CauseClassifier,
    reference_now: datetime | None = None,
) -> list[IssueCase]:
    """Cluster complaints into validated Issue Cases sorted by priority descending."""
    if not complaints:
        return []
    now = reference_now or max(c.created_at for c in complaints)
    blocks = group_by_block(complaints)
    cases: list[IssueCase] = []
    case_seq = 1

    for (district, ward, service), indices in sorted(blocks.items()):
        if len(indices) < CASE_MIN_DISTINCT_COMPLAINANTS:
            continue
        clusters = _cluster_block(indices, vectors, CASE_DISTANCE_THRESHOLD)
        for member_indices in clusters.values():
            items = [complaints[i] for i in member_indices]
            distinct_cnt = count_distinct_complainants(items)
            if distinct_cnt < CASE_MIN_DISTINCT_COMPLAINANTS:
                continue
            first_seen = min(c.created_at for c in items)
            last_seen = max(c.created_at for c in items)
            span_days = (last_seen - first_seen).days
            if span_days > CASE_MAX_SPAN_DAYS:
                continue

            sub_vecs = vectors[member_indices]
            boomerangs = _count_boomerangs_in_cluster(items, sub_vecs)
            temp_cnt = sum(
                1 for c in items if c.action_type == ActionType.TEMPORARY_RELIEF
            )
            root_cnt = sum(1 for c in items if c.action_type == ActionType.ROOT_REPAIR)
            symptom_loop = temp_cnt >= SYMPTOM_LOOP_MIN_TEMP_RELIEF and root_cnt == 0
            age_days = max(0.0, (now - first_seen).total_seconds() / 86400.0)
            priority = compute_priority(distinct_cnt, boomerangs, service, age_days)

            combined_text = " ".join(c.text for c in items)
            tags = extract_concept_tags(combined_text)
            cause = classifier.predict(combined_text, complaints=items)
            dup_cnt = count_self_duplicates(items)

            snippets = [redact_pii(c.text).redacted_text[:160] for c in items[:5]]
            cases.append(
                IssueCase(
                    case_id=f"CASE-{case_seq:04d}",
                    district=district,
                    ward=ward,
                    department=items[0].department,
                    service_category=service,
                    concept_tags=tags,
                    complaint_count=len(items),
                    distinct_complainants=distinct_cnt,
                    duplicate_count=dup_cnt,
                    boomerang_count=boomerangs,
                    span_days=span_days,
                    age_days=round(age_days, 1),
                    symptom_loop=symptom_loop,
                    priority=priority,
                    cause=cause,
                    evidence_ids=[c.complaint_id for c in items[:10]],
                    evidence_snippets=snippets,
                    why_text=_build_why_text(
                        ward,
                        service,
                        distinct_cnt,
                        dup_cnt,
                        span_days,
                        symptom_loop,
                        tags,
                    ),
                    first_seen=first_seen,
                    last_seen=last_seen,
                )
            )
            case_seq += 1

    cases.sort(key=lambda c: c.priority.total_score, reverse=True)
    return cases
