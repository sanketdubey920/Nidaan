# NIDAAN Model Card

## Purpose
NIDAAN is a decision-support analytics layer for state grievance helplines (L1–L4). It detects **recurring patterns**, identifies likely service-delivery **root causes**, recommends **preventive interventions**, and tracks whether **fewer repeat complaints** occur afterwards.

## Data
- **Training/Evaluation**: `tests/fixtures/labeled_120.csv` (120 hand-written bilingual/Hinglish rows across 6 cause types, written separately from synthetic generator templates).
- **Demo Corpus**: `data/synthetic_complaints.csv` (~600 de-identified synthetic rows over 26 weeks across 20 synthetic wards and 4 synthetic districts).
- **No Officer Identity**: Deliberately excludes any officer-name column.

## Root-Cause Taxonomy (6 Types)
1. `ASSET_FAILURE` — physical asset damage (pipeline, pump, transformer, road).
2. `CAPACITY_GAP` — demand exceeds infrastructure rating.
3. `PROCESS_GAP` — force-closures, template remarks, or unverified closures.
4. `STAFF_RESOURCE` — crew/operator/doctor shortage.
5. `INFORMATION_GAP` — unclear eligibility or missing document guidance.
6. `POLICY_GAP` — multi-ward systemic rule or circular issue.

## Limits & Failure Modes
- **Confidence < 0.50**: Explicitly flagged `field verification needed`.
- **Synthetic Data**: Numbers on screen demonstrate measurement logic, not real-world district performance.
- **Causal Inference**: DiD impact is labelled *Indicative, not causal proof* because observational ward matching cannot rule out unobserved shocks.
- **Cross-Department Hints**: Lagged correlations are labelled *Hypothesis only*.

## Human-in-the-Loop
NIDAAN never takes automated adverse action against citizens or officers. Every recommendation requires human review (`Accept` / `Reject` with reason).
