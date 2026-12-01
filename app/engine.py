"""Startup analytics engine and state container for NIDAAN."""

from __future__ import annotations

import csv
import json
import logging
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from app.config import (
    DATA_DIR,
    LABELED_120_PATH,
    SYNTHETIC_COMPLAINTS_PATH,
    WARDS_PATH,
)
from core.alerts import (
    detect_burst_alerts,
    detect_cross_dept_hints,
    detect_escalations,
    detect_silent_areas,
)
from core.cases import build_issue_cases
from core.causes import CauseClassifier
from core.features import TfidfConceptBackend, cosine_similarity_pair
from core.impact import compute_intervention_impact
from core.integrity import compute_integrity_scores
from core.redaction import redact_pii
from core.replay import run_replay
from core.scorecard import compute_scorecard
from models.schemas import (
    ActionType,
    AuditEntry,
    BurstAlert,
    ClosureType,
    ComplaintRecord,
    CrossDeptHint,
    EscalationCandidate,
    FeedbackEntry,
    ImpactResult,
    IntegrityUnitScore,
    IssueCase,
    ScorecardMetrics,
    SilentArea,
)

_engine_logger = logging.getLogger("nidaan.engine")


class EngineLoadError(RuntimeError):
    """Raised when the startup analytics/ML engine fails to initialize cleanly."""


def _load_wards(path: Path = WARDS_PATH) -> list[dict[str, str | int]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return [
            {
                "ward": r["ward"],
                "ward_name": r["ward_name"],
                "district": r["district"],
                "population": int(r["population"]),
                "is_synthetic": r.get("is_synthetic", "true"),
            }
            for r in csv.DictReader(f)
        ]


def _load_complaints(
    path: Path = SYNTHETIC_COMPLAINTS_PATH,
) -> tuple[list[ComplaintRecord], int]:
    """Load complaints and redact PII before any downstream processing."""
    if not path.exists():
        return [], 0
    records: list[ComplaintRecord] = []
    redaction_events = 0
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            red_text = redact_pii(row["text"])
            red_remark = redact_pii(row.get("closure_remark", ""))
            redaction_events += red_text.total_redactions + red_remark.total_redactions
            closed_raw = row.get("closed_at", "").strip()
            records.append(
                ComplaintRecord(
                    complaint_id=row["complaint_id"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    closed_at=(
                        datetime.fromisoformat(closed_raw) if closed_raw else None
                    ),
                    district=row["district"],
                    ward=row["ward"],
                    department=row["department"],
                    service_category=row["service_category"],
                    text=red_text.redacted_text,
                    language=row["language"],
                    complainant_hash=row["complainant_hash"],
                    status=row["status"],
                    closure_type=ClosureType(row["closure_type"]),
                    closure_remark=red_remark.redacted_text,
                    reopened=row.get("reopened", "false").lower() == "true",
                    action_type=ActionType(row.get("action_type", "NONE")),
                    escalation_level=row.get("escalation_level", "L1"),
                )
            )
    return records, redaction_events


@dataclass
class EngineState:
    """Thread-safe startup analytics state with append-only feedback & audit logs."""

    complaints: list[ComplaintRecord]
    wards: list[dict[str, str | int]]
    backend: TfidfConceptBackend
    vectors: NDArray[np.float32]
    classifier: CauseClassifier
    cases: list[IssueCase]
    integrity: list[IntegrityUnitScore]
    burst_alerts: list[BurstAlert]
    escalations: list[EscalationCandidate]
    cross_dept_hints: list[CrossDeptHint]
    silent_areas: list[SilentArea]
    interventions: list[dict[str, str]]
    feedbacks: list[FeedbackEntry] = field(default_factory=list)
    audit_log: list[AuditEntry] = field(default_factory=list)
    lead_time_weeks: float = 0.0
    _lock: threading.RLock = field(
        default_factory=threading.RLock, init=False, repr=False
    )

    def log_audit(self, event_type: str, entity_id: str, summary: str) -> AuditEntry:
        """Append a PII-free audit entry under thread lock."""
        clean_summary = redact_pii(summary).redacted_text
        entry = AuditEntry(
            timestamp=datetime.now(UTC).isoformat(),
            event_type=event_type,
            entity_id=entity_id,
            summary=clean_summary,
        )
        with self._lock:
            self.audit_log.append(entry)
        return entry

    def get_case(self, case_id: str) -> IssueCase | None:
        """Look up an Issue Case by ID."""
        with self._lock:
            return next((c for c in self.cases if c.case_id == case_id), None)

    def get_impact(self, intervention_id: str) -> ImpactResult | None:
        """Compute DiD impact for a logged intervention."""
        with self._lock:
            item = next(
                (
                    i
                    for i in self.interventions
                    if i["intervention_id"] == intervention_id
                ),
                None,
            )
            if item is None:
                return None
            return compute_intervention_impact(item, self.complaints)

    def get_scorecard(self) -> ScorecardMetrics:
        """Return live five-measure scorecard."""
        with self._lock:
            return compute_scorecard(
                self.complaints, self.feedbacks, self.classifier, self.lead_time_weeks
            )

    def check_intake(
        self, ward: str, service_category: str, text: str, threshold: float
    ) -> tuple[bool, IssueCase | None, float]:
        """Check new complaint text against open Issue Cases in ward+service."""
        red = redact_pii(text).redacted_text
        with self._lock:
            vec = self.backend.transform([red])[0]
            best_case: IssueCase | None = None
            best_sim = 0.0
            for case in self.cases:
                if case.ward != ward or case.service_category != service_category:
                    continue
                case_text = " ".join(case.evidence_snippets)
                c_vec = self.backend.transform([case_text])[0]
                sim = cosine_similarity_pair(vec, c_vec)
                if sim > best_sim:
                    best_sim = sim
                    best_case = case
            matched = best_case is not None and best_sim >= threshold
            return matched, best_case if matched else None, round(best_sim, 3)


def build_engine_state() -> EngineState:
    """Load data, fit ML pipeline thread-safely, or raise EngineLoadError on failure."""
    try:
        complaints, red_count = _load_complaints()
        wards = _load_wards()
        backend = TfidfConceptBackend()
        vectors = backend.fit_transform([c.text for c in complaints])
        classifier = CauseClassifier()
        if not LABELED_120_PATH.exists():
            raise FileNotFoundError(
                f"Labeled classifier corpus not found at {LABELED_120_PATH}"
            )
        classifier.fit_from_csv(LABELED_120_PATH)
    except Exception as exc:
        _engine_logger.exception(
            "engine_initialization_failed err=%s", type(exc).__name__
        )
        raise EngineLoadError(
            f"Failed to load NIDAAN ML engine state: {type(exc).__name__}"
        ) from exc

    cases = build_issue_cases(complaints, vectors, classifier)
    integrity = compute_integrity_scores(complaints, vectors, backend)
    burst_alerts = detect_burst_alerts(complaints)
    escalations = detect_escalations(complaints)
    cross_hints = detect_cross_dept_hints(complaints)
    silent_areas = detect_silent_areas(complaints, wards)

    planted_path = DATA_DIR / "planted_interventions.json"
    interventions: list[dict[str, str]] = (
        json.loads(planted_path.read_text(encoding="utf-8"))
        if planted_path.exists()
        else []
    )
    replay_full = run_replay(complaints, week=26, classifier=classifier)
    raw_lead = replay_full.get("lead_time_weeks", 0.0)
    lead_weeks = float(raw_lead) if isinstance(raw_lead, int | float | str) else 0.0

    state = EngineState(
        complaints=complaints,
        wards=wards,
        backend=backend,
        vectors=vectors,
        classifier=classifier,
        cases=cases,
        integrity=integrity,
        burst_alerts=burst_alerts,
        escalations=escalations,
        cross_dept_hints=cross_hints,
        silent_areas=silent_areas,
        interventions=interventions,
        lead_time_weeks=lead_weeks,
    )
    state.log_audit(
        "STARTUP_INGEST",
        "SYSTEM",
        f"Ingested {len(complaints)} de-identified records; PII redactions={red_count}; formed {len(cases)} Issue Cases.",
    )
    for case in cases[:10]:
        state.log_audit(
            "CASE_SUGGESTION",
            case.case_id,
            f"Suggested {case.cause.cause_type.value} -> {case.cause.action_type.value} (conf={case.cause.confidence}).",
        )
    return state
