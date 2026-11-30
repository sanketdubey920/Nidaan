"""Tests for synthetic dataset, wards, and labeled_120 fixture."""

from __future__ import annotations

import csv

from app.config import LABELED_120_PATH, SYNTHETIC_COMPLAINTS_PATH, WARDS_PATH


def test_synthetic_complaints_under_1mb_and_no_officer_column() -> None:
    assert SYNTHETIC_COMPLAINTS_PATH.exists()
    assert SYNTHETIC_COMPLAINTS_PATH.stat().st_size < 1_000_000
    with SYNTHETIC_COMPLAINTS_PATH.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)
    assert len(rows) >= 550
    assert all("officer" not in col.lower() for col in fields)


def test_wards_csv_has_20_synthetic_wards() -> None:
    with WARDS_PATH.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 20
    assert all(r["is_synthetic"] == "true" for r in rows)


def test_labeled_120_has_at_least_120_rows_and_all_causes() -> None:
    with LABELED_120_PATH.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 120
    causes = {r["cause_type"] for r in rows}
    assert len(causes) == 6
