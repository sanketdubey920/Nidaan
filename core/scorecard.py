"""Live five-measure scorecard calculation (FR-14)."""

from __future__ import annotations

import csv
from pathlib import Path

from sklearn.metrics import f1_score

from app.config import LABELED_120_PATH
from core.causes import CauseClassifier
from core.normalize import extract_concept_tags
from models.schemas import (
    ClosureType,
    ComplaintRecord,
    FeedbackDecision,
    FeedbackEntry,
    ScorecardMetrics,
)


def compute_macro_f1_on_labeled(
    classifier: CauseClassifier,
    csv_path: Path = LABELED_120_PATH,
) -> float:
    """Evaluate Macro-F1 of cause tagging on hand-written labeled_120.csv."""
    if not csv_path.exists():
        return 0.0
    y_true: list[str] = []
    y_pred: list[str] = []
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            y_true.append(row["cause_type"])
            y_pred.append(classifier.predict(row["text"]).cause_type.value)
    if not y_true:
        return 0.0
    return round(float(f1_score(y_true, y_pred, average="macro")), 3)


def compute_repeat_rate(complaints: list[ComplaintRecord]) -> float:
    """Share of complaints with a closed prior in same ward, service, and concept within 30d."""
    if not complaints:
        return 0.0
    sorted_c = sorted(complaints, key=lambda c: c.created_at)
    repeats = 0
    for idx, cur in enumerate(sorted_c):
        cur_tags = set(extract_concept_tags(cur.text))
        for prev in sorted_c[:idx]:
            if prev.ward != cur.ward or prev.service_category != cur.service_category:
                continue
            if prev.closure_type == ClosureType.PENDING or prev.closed_at is None:
                continue
            delta = (cur.created_at - prev.closed_at).days
            if 0 < delta <= 30:
                prev_tags = set(extract_concept_tags(prev.text))
                if cur_tags & prev_tags or not cur_tags:
                    repeats += 1
                    break
    return round(repeats / len(sorted_c), 3)


def compute_scorecard(
    complaints: list[ComplaintRecord],
    feedbacks: list[FeedbackEntry],
    classifier: CauseClassifier,
    lead_time_weeks: float,
) -> ScorecardMetrics:
    """Assemble the five success measures with explicit definitions."""
    macro_f1 = compute_macro_f1_on_labeled(classifier)
    total_fb = len(feedbacks)
    accepted = [f for f in feedbacks if f.decision == FeedbackDecision.ACCEPT]
    acceptance_rate = round(len(accepted) / total_fb, 3) if total_fb > 0 else 0.0
    completed = sum(1 for f in accepted if f.action_completed)
    action_closure_rate = round(completed / len(accepted), 3) if accepted else 0.0
    repeat_rate = compute_repeat_rate(complaints)

    return ScorecardMetrics(
        macro_f1=macro_f1,
        acceptance_rate=acceptance_rate,
        repeat_rate=repeat_rate,
        time_to_identify_lead_weeks=round(lead_time_weeks, 1),
        action_closure_rate=action_closure_rate,
        demo_data=True,
        definitions={
            "macro_f1": "Macro-F1 for cause classification on hand-written labeled_120.csv (>=120 rows).",
            "acceptance_rate": "accepted / (accepted + rejected) from officer feedback.",
            "repeat_rate": "Share of complaints with a closed prior in same ward, service, and concept within 30 days.",
            "time_to_identify_lead_weeks": "Replay lead time vs week manual pending-review reaches 30 complaints.",
            "action_closure_rate": "completed / accepted preventive actions.",
        },
    )
