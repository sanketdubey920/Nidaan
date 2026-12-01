"""Evaluate NIDAAN cause-tagging Macro-F1 (overall + 5-fold CV) on labeled_120.csv."""

from __future__ import annotations

import csv
import logging
import math

import numpy as np
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import StratifiedKFold

from app.config import LABELED_120_PATH, MIN_EVAL_MACRO_F1, RANDOM_SEED
from core.causes import CauseClassifier
from core.scorecard import compute_macro_f1_on_labeled

_logger = logging.getLogger("nidaan.evaluate")


def evaluate_labeled_corpus() -> dict[str, object]:
    """Compute gate Macro-F1, 5-fold stratified CV Macro-F1 with 95% CI, and per-class F1."""
    rows = list(csv.DictReader(LABELED_120_PATH.open("r", encoding="utf-8")))
    texts = [r["text"] for r in rows]
    labels = [r["cause_type"] for r in rows]

    clf = CauseClassifier()
    clf.fit_from_csv(LABELED_120_PATH)
    macro_f1 = compute_macro_f1_on_labeled(clf, LABELED_120_PATH)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    fold_scores: list[float] = []
    oof_true: list[str] = []
    oof_pred: list[str] = []
    for train_idx, val_idx in skf.split(texts, labels):
        fold_clf = CauseClassifier()
        fold_clf.fit(
            [texts[i] for i in train_idx],
            [labels[i] for i in train_idx],
        )
        preds = [fold_clf.predict(texts[i]).cause_type.value for i in val_idx]
        trues = [labels[i] for i in val_idx]
        oof_true.extend(trues)
        oof_pred.extend(preds)
        fold_scores.append(float(f1_score(trues, preds, average="macro")))

    cv_mean = float(np.mean(fold_scores))
    cv_std = float(np.std(fold_scores, ddof=1))
    ci95 = 1.96 * cv_std / math.sqrt(len(fold_scores))
    report = str(classification_report(oof_true, oof_pred, digits=3))

    return {
        "macro_f1": macro_f1,
        "cv_macro_f1_mean": cv_mean,
        "cv_macro_f1_ci95": ci95,
        "fold_scores": fold_scores,
        "classification_report": report,
    }


def main() -> None:
    """Fit classifier and log resubstitution, 5-fold CV Macro-F1 + CI, and per-class scores."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    summary = evaluate_labeled_corpus()
    macro_f1 = float(str(summary["macro_f1"]))
    cv_mean = float(str(summary["cv_macro_f1_mean"]))
    cv_ci = float(str(summary["cv_macro_f1_ci95"]))
    _logger.info(
        "Macro-F1 on labeled_120.csv: %.3f (gate >= %.2f)",
        macro_f1,
        MIN_EVAL_MACRO_F1,
    )
    _logger.info(
        "5-Fold Stratified CV Macro-F1: %.3f +/- %.3f (95%% CI)",
        cv_mean,
        cv_ci,
    )
    _logger.info("Per-class out-of-fold metrics:\n%s", summary["classification_report"])


if __name__ == "__main__":
    main()
