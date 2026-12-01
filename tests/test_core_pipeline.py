"""Unit tests for dedup, clustering, causes, integrity, priority, alerts, impact, replay."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.config import LABELED_120_PATH, MIN_EVAL_MACRO_F1
from core.alerts import detect_burst_alerts
from core.cases import build_issue_cases
from core.causes import CauseClassifier
from core.dedup import count_distinct_complainants, find_near_duplicates
from core.features import TfidfConceptBackend
from core.impact import compute_intervention_impact
from core.integrity import compute_integrity_scores
from core.priority import compute_priority
from core.replay import run_replay
from core.scorecard import compute_macro_f1_on_labeled
from models.schemas import ActionType, CauseType, ClosureType, ComplaintRecord


def _mk(
    cid: str,
    day: int,
    ward: str = "SYN-W01",
    dept: str = "Public Health Engineering",
    service: str = "water",
    text: str = "Main water pipeline broken, no supply",
    chash: str = "u1",
    ctype: ClosureType = ClosureType.RESOLVED,
    remark: str = "Checked pipeline",
    action: ActionType = ActionType.TEMPORARY_RELIEF,
    close_day: int | None = None,
) -> ComplaintRecord:
    base = datetime(2026, 6, 1, 9, 0, 0)
    created = base + timedelta(days=day)
    closed = (
        None
        if ctype == ClosureType.PENDING
        else (base + timedelta(days=close_day if close_day is not None else day + 1))
    )
    return ComplaintRecord(
        complaint_id=cid,
        created_at=created,
        closed_at=closed,
        district="Synthetic District North",
        ward=ward,
        department=dept,
        service_category=service,
        text=text,
        language="en",
        complainant_hash=chash,
        status="OPEN" if ctype == ClosureType.PENDING else "CLOSED",
        closure_type=ctype,
        closure_remark=remark,
        action_type=action,
        escalation_level="L1",
    )


def test_repeat_filer_never_inflates_distinct_count() -> None:
    items = [_mk(f"C{i}", i, chash="same_user") for i in range(6)]
    assert count_distinct_complainants(items) == 1
    backend = TfidfConceptBackend()
    vecs = backend.fit_transform([c.text for c in items])
    dups = find_near_duplicates(items, vecs)
    assert len(dups) > 0
    cases = build_issue_cases(items, vecs, CauseClassifier())
    assert cases == []


def test_cause_classifier_macro_f1_and_low_confidence() -> None:
    clf = CauseClassifier()
    clf.fit_from_csv(LABELED_120_PATH)
    f1 = compute_macro_f1_on_labeled(clf, LABELED_120_PATH)
    assert f1 >= MIN_EVAL_MACRO_F1

    info_pred = clf.predict("Form rejected as ineligible without document checklist")
    assert info_pred.cause_type == CauseType.INFORMATION_GAP
    assert info_pred.closure_explanation_template is not None

    untrained = CauseClassifier()
    low_pred = untrained.predict("miscellaneous uncategorised query")
    assert low_pred.low_confidence is True
    assert "field verification needed" in low_pred.verification_note


def test_boomerang_flagged_when_repeat_within_30_days_and_suppression() -> None:
    # 5 closed complaints in SYN-W01 (triggers boomerang), 3 in SYN-W09 (suppressed n<5)
    records = [
        _mk("B1", 1, ctype=ClosureType.RESOLVED, close_day=2, chash="a"),
        _mk("B2", 5, ctype=ClosureType.RESOLVED, close_day=6, chash="b"),
        _mk(
            "B3",
            10,
            ctype=ClosureType.FORCE_CLOSED,
            close_day=11,
            remark="Fixed",
            chash="c",
        ),
        _mk(
            "B4",
            12,
            ctype=ClosureType.FORCE_CLOSED,
            close_day=13,
            remark="Fixed",
            chash="d",
        ),
        _mk(
            "B5",
            14,
            ctype=ClosureType.RESOLVED,
            close_day=15,
            remark="Budget note",
            chash="e",
        ),
        _mk("S1", 1, ward="SYN-W09", chash="x"),
        _mk("S2", 2, ward="SYN-W09", chash="y"),
    ]
    backend = TfidfConceptBackend()
    vecs = backend.fit_transform([r.text for r in records])
    scores = compute_integrity_scores(records, vecs, backend)
    by_unit = {s.unit_name: s for s in scores}
    assert by_unit["SYN-W09"].suppressed is True
    assert by_unit["SYN-W09"].cis_score is None
    assert by_unit["SYN-W01"].suppressed is False
    assert (
        by_unit["SYN-W01"].boomerang_rate is not None
        and by_unit["SYN-W01"].boomerang_rate > 0
    )
    assert "never a rating of a person" in by_unit["SYN-W01"].process_label


def test_priority_four_factors() -> None:
    p = compute_priority(
        distinct_complainants=5,
        boomerang_count=2,
        service_category="water",
        age_days=30.0,
    )
    assert p.criticality == 3
    assert p.boomerang_factor == 3.0
    assert p.age_factor == pytest.approx(2.0, abs=1e-3)
    assert p.total_score > 0


def test_burst_alert_ignores_normal_noise_and_flags_spike() -> None:
    noise = [_mk(f"N{i}", i * 2, ward="SYN-W15", chash=f"u{i}") for i in range(15)]
    assert detect_burst_alerts(noise) == []

    spike = list(noise)
    spike.extend(
        _mk(f"SP{d}_{k}", d, ward="SYN-W15", chash=f"sp{d}_{k}")
        for d in (32, 33)
        for k in range(6)
    )
    alerts = detect_burst_alerts(spike)
    assert any(a.ward == "SYN-W15" for a in alerts)


def test_impact_did_and_replay() -> None:
    records = [_mk(f"T{i}", i * 3, ward="SYN-W01", chash=f"t{i}") for i in range(12)]
    records.extend(
        [_mk(f"C{i}", i * 3, ward="SYN-W13", chash=f"c{i}") for i in range(12)]
    )
    intervention = {
        "intervention_id": "INT-TEST",
        "ward": "SYN-W01",
        "control_ward": "SYN-W13",
        "service_category": "water",
        "intervention_date": "2026-06-20",
        "description": "Test repair",
    }
    res = compute_intervention_impact(intervention, records)
    assert res.label == "Indicative, not causal proof"
    rep = run_replay(records, week=4, classifier=CauseClassifier())
    assert rep["week"] == 4
