"""Evaluate NIDAAN cause-tagging Macro-F1 on hand-written labeled_120.csv."""

from __future__ import annotations

from app.config import LABELED_120_PATH, MIN_EVAL_MACRO_F1
from core.causes import CauseClassifier
from core.scorecard import compute_macro_f1_on_labeled


def main() -> None:
    """Fit classifier and print Macro-F1 on labeled_120.csv."""
    clf = CauseClassifier()
    clf.fit_from_csv(LABELED_120_PATH)
    macro_f1 = compute_macro_f1_on_labeled(clf, LABELED_120_PATH)
    print(
        f"Macro-F1 on labeled_120.csv: {macro_f1:.3f} (gate >= {MIN_EVAL_MACRO_F1:.2f})"
    )


if __name__ == "__main__":
    main()
