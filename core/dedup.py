"""Near-duplicate detection inside (district, ward, service_category) blocks (FR-3)."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
from numpy.typing import NDArray

from app.config import NEAR_DUP_COSINE_THRESHOLD, NEAR_DUP_WINDOW_DAYS
from models.schemas import ComplaintRecord


def group_by_block(
    complaints: list[ComplaintRecord],
) -> dict[tuple[str, str, str], list[int]]:
    """Group complaint indices by (district, ward, service_category)."""
    blocks: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for idx, rec in enumerate(complaints):
        blocks[(rec.district, rec.ward, rec.service_category)].append(idx)
    return dict(blocks)


def find_near_duplicates(
    complaints: list[ComplaintRecord],
    vectors: NDArray[np.float32],
    cosine_threshold: float = NEAR_DUP_COSINE_THRESHOLD,
    window_days: int = NEAR_DUP_WINDOW_DAYS,
) -> list[tuple[int, int, float]]:
    """Return pairs (i, j, sim) of near-duplicate complaints within ward+service+14d."""
    pairs: list[tuple[int, int, float]] = []
    blocks = group_by_block(complaints)
    for indices in blocks.values():
        if len(indices) < 2:
            continue
        block_vecs = vectors[indices]
        sim_mat = block_vecs @ block_vecs.T
        for a_pos in range(len(indices)):
            i = indices[a_pos]
            for b_pos in range(a_pos + 1, len(indices)):
                j = indices[b_pos]
                day_diff = abs(
                    (complaints[j].created_at - complaints[i].created_at).days
                )
                if day_diff > window_days:
                    continue
                sim = float(sim_mat[a_pos, b_pos])
                if sim >= cosine_threshold:
                    pairs.append((i, j, sim))
    return pairs


def count_distinct_complainants(complaints: list[ComplaintRecord]) -> int:
    """Count unique salted-HMAC complainant hashes (self-duplicates counted once)."""
    return len({c.complainant_hash for c in complaints if c.complainant_hash})


def count_self_duplicates(complaints: list[ComplaintRecord]) -> int:
    """Return number of extra filings by repeat complainant hashes."""
    distinct = count_distinct_complainants(complaints)
    return max(0, len(complaints) - distinct)
