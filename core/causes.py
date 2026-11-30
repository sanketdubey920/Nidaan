"""Hybrid root-cause tagging and prevention playbook lookup (FR-5)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.config import (
    CAUSE_LOW_CONFIDENCE_THRESHOLD,
    LABELED_120_PATH,
    PLAYBOOK_PATH,
    RANDOM_SEED,
)
from core.normalize import extract_concept_tags, normalize_text
from models.schemas import (
    ActionType,
    CausePrediction,
    CauseType,
    ClosureType,
    ComplaintRecord,
)


@lru_cache(maxsize=4)
def load_playbook(path: Path = PLAYBOOK_PATH) -> dict[str, dict[str, object]]:
    """Load prevention playbook YAML keyed by CauseType."""
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


class CauseClassifier:
    """Hybrid rule + logistic-regression root-cause classifier."""

    def __init__(self, playbook_path: Path = PLAYBOOK_PATH) -> None:
        self.playbook = load_playbook(playbook_path)
        self._vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=1)
        self._clf = LogisticRegression(max_iter=500, random_state=RANDOM_SEED, C=2.0)
        self._is_trained = False

    def fit(self, texts: list[str], labels: list[str]) -> None:
        """Train logistic-regression fallback on normalised texts."""
        if not texts or len(set(labels)) < 2:
            self._is_trained = False
            return
        normed = [normalize_text(t) for t in texts]
        x_mat = self._vec.fit_transform(normed)
        self._clf.fit(x_mat, labels)
        self._is_trained = True

    def fit_from_csv(self, csv_path: Path = LABELED_120_PATH) -> None:
        """Train from labeled CSV if available."""
        import csv

        if not csv_path.exists():
            return
        texts: list[str] = []
        labels: list[str] = []
        with csv_path.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                texts.append(row["text"])
                labels.append(row["cause_type"])
        self.fit(texts, labels)

    def _rule_scores(
        self,
        text: str,
        complaints: list[ComplaintRecord] | None = None,
        ward_count: int = 1,
    ) -> dict[CauseType, tuple[float, str]]:
        """Compute rule-based confidence and rationale for each cause type."""
        tags = set(extract_concept_tags(text))
        norm = normalize_text(text)
        scores: dict[CauseType, tuple[float, str]] = {}

        if ward_count >= 5 or any(
            k in norm
            for k in (
                "policy",
                "circular",
                "statewide",
                "all ward",
                "sabhi ward",
                "shasan",
                "niti",
            )
        ):
            scores[CauseType.POLICY_GAP] = (
                0.86,
                "Multi-ward or policy-level keywords detected.",
            )

        if complaints:
            force_cnt = sum(
                1 for c in complaints if c.closure_type == ClosureType.FORCE_CLOSED
            )
            inelig_cnt = sum(
                1
                for c in complaints
                if c.closure_type == ClosureType.REJECTED_INELIGIBLE
            )
            temp_cnt = sum(
                1 for c in complaints if c.action_type == ActionType.TEMPORARY_RELIEF
            )
            if inelig_cnt >= max(2, len(complaints) // 2) or "ELIGIBILITY" in tags:
                scores[CauseType.INFORMATION_GAP] = (
                    0.85,
                    "High share of ineligible rejections or eligibility/document queries.",
                )
            if force_cnt >= max(2, len(complaints) // 3):
                scores[CauseType.PROCESS_GAP] = (
                    0.82,
                    "High force-closure rate or template-remark closure pattern.",
                )
            if temp_cnt >= 3 and (tags & {"PIPELINE", "PUMP", "WATER", "POTHOLE"}):
                scores[CauseType.ASSET_FAILURE] = (
                    0.88,
                    "Repeated temporary relief on physical asset/pipeline tags.",
                )

        if not scores:
            if "ELIGIBILITY" in tags or any(
                k in norm for k in ("dastavez", "document", "checklist", "patrata")
            ):
                scores[CauseType.INFORMATION_GAP] = (
                    0.76,
                    "Eligibility/document gap keywords.",
                )
            elif any(
                k in norm
                for k in (
                    "overload",
                    "capacity",
                    "kshamta",
                    "kva",
                    "abandi",
                    "abadi",
                    "undersized",
                    "peak",
                )
            ):
                scores[CauseType.CAPACITY_GAP] = (
                    0.75,
                    "Capacity or overload keywords.",
                )
            elif any(
                k in norm
                for k in (
                    "staff",
                    "karamchari",
                    "lineman",
                    "doctor",
                    "vacant",
                    "kami",
                    "absent",
                    "crew",
                )
            ):
                scores[CauseType.STAFF_RESOURCE] = (
                    0.75,
                    "Staffing or crew-shortage keywords.",
                )
            elif any(
                k in norm
                for k in ("force", "bina", "template", "copy paste", "without visiting")
            ):
                scores[CauseType.PROCESS_GAP] = (
                    0.74,
                    "Closure-process shortcut keywords.",
                )
            elif tags & {"PIPELINE", "POTHOLE", "PUMP"} or any(
                k in norm
                for k in (
                    "broken",
                    "burst",
                    "phati",
                    "tuti",
                    "leak",
                    "cracked",
                    "burnt",
                    "jal",
                )
            ):
                scores[CauseType.ASSET_FAILURE] = (
                    0.74,
                    "Physical asset damage/failure tags.",
                )

        return scores

    def predict(
        self,
        text: str,
        complaints: list[ComplaintRecord] | None = None,
        ward_count: int = 1,
    ) -> CausePrediction:
        """Predict cause type, action type, confidence, and playbook guidance."""
        rule_hits = self._rule_scores(
            text, complaints=complaints, ward_count=ward_count
        )
        best_cause: CauseType | None = None
        best_conf = 0.0
        rationale = "Classified via TF-IDF logistic regression fallback."

        if rule_hits:
            best_cause, (best_conf, rationale) = max(
                rule_hits.items(), key=lambda item: item[1][0]
            )
        elif self._is_trained:
            probs = self._clf.predict_proba(
                self._vec.transform([normalize_text(text)])
            )[0]
            idx = int(np.argmax(probs))
            best_cause = CauseType(str(self._clf.classes_[idx]))
            best_conf = float(probs[idx])
        else:
            best_cause = CauseType.PROCESS_GAP
            best_conf = 0.40
            rationale = "Low-evidence fallback; insufficient training samples."

        # Blend with ML probability when trained and rule confidence is moderate
        if self._is_trained and rule_hits and best_conf < 0.80:
            probs = self._clf.predict_proba(
                self._vec.transform([normalize_text(text)])
            )[0]
            ml_idx = int(np.argmax(probs))
            ml_cause = CauseType(str(self._clf.classes_[ml_idx]))
            ml_conf = float(probs[ml_idx])
            if ml_conf > best_conf:
                best_cause = ml_cause
                best_conf = round((best_conf + ml_conf) / 2.0, 3)

        low_conf = best_conf < CAUSE_LOW_CONFIDENCE_THRESHOLD
        pb = self.playbook.get(best_cause.value, {})
        action_str = str(pb.get("action_type", ActionType.ESCALATION.value))
        checklist = [str(x) for x in pb.get("verify_checklist", [])]
        rec_action = str(pb.get("recommended_action", "Verify root cause in field."))
        closure_tpl = pb.get("closure_explanation_template")

        return CausePrediction(
            cause_type=best_cause,
            action_type=ActionType(action_str),
            confidence=round(best_conf, 3),
            low_confidence=low_conf,
            verification_note=(
                "field verification needed"
                if low_conf
                else "Confidence meets threshold; confirm checklist in field."
            ),
            recommended_action=rec_action,
            verify_checklist=checklist,
            closure_explanation_template=str(closure_tpl) if closure_tpl else None,
            rationale=rationale,
        )
