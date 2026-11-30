# NIDAAN — Grievance Root-Cause Intelligence and Repeat-Complaint Prevention

**NIDAAN checks whether a grievance was truly resolved or only closed, finds the likely root cause, recommends the prevention action, and verifies afterwards that repeats dropped.**

> **Problem Statement Alignment**: Built for **Grievance Root-Cause Intelligence and Repeat-Complaint Prevention** (MP CM Helpline 181 workflow, L1–L4). The goal is **fewer repeat complaints**, not merely faster complaint classification — detecting **recurring patterns**, identifying **root causes**, recommending **preventive interventions**, and verifying impact afterwards.

## Problem Statement to Feature Map

| Problem statement element | NIDAAN feature | FR |
| :--- | :--- | :--- |
| Detect recurring grievance patterns | Near-duplicate detection, Issue Cases, boomerang detection | FR-3, 4, 6 |
| Identify likely service-delivery root causes | Six-type cause taxonomy with confidence and evidence | FR-5, 16 |
| Recommend preventive interventions | Prevention playbook, Known-Issue Linking, Closure Explanation | FR-5, 13 |
| Fewer repeat complaints, not faster classification | Closure Integrity, Impact Tracker, repeat-rate scorecard | FR-6, 11, 14 |
| Hindi/English NLP | Hinglish normalisation and concept lexicon | FR-2 |
| Speech-to-text only where consented | Out of scope, documented as consent-gated roadmap | Governance |
| Geospatial dashboard, trend alerts | Data tables, EWMA burst alerts, Escalation Radar | FR-8, 9 |
| Explainable summaries | Case cards with evidence, 4 priority factors, confidence | FR-4, 5, 7 |
| Officer feedback loop | Keyboard-operable Accept/Reject with reason | FR-10 |
| Pilot with de-identified data, shadow mode | Synthetic de-identified data, Replay simulator | FR-12 |
| Five success measures | Live scorecard with definitions & demo-data badge | FR-14 |
| Guardrails | No officer field, no automated action, redaction, audit log, `n<5` suppression | FR-1, 18 |

## Quick Start

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env

# Generate synthetic data & evaluate Macro-F1
python -m scripts.generate_data
python -m scripts.evaluate

# Run the platform
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser (no login required).

## Architecture Overview

```text
Detect (Redaction -> Normalisation -> Ward/Service Blocking -> Issue Cases & Boomerangs)
  -> Diagnose (6-Type Hybrid Cause Classifier + Playbook)
    -> Act (Officer Accept/Reject + Known-Issue Intake Linking + Monday Brief)
      -> Verify (Closure Integrity Score + 8w/8w DiD Impact + Replay + Scorecard)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/MODEL_CARD.md](docs/MODEL_CARD.md), and [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Evaluation Parameter Alignment

| Parameter | Implementation Evidence |
| :--- | :--- |
| **Code Quality** | Single-responsibility modules, type hints, docstrings, thresholds in `app/config.py`, `ruff` + `black` clean |
| **Security** | `.env.example` committed, Pydantic bounds/enums, CSP/nosniff/DENY headers, locked CORS, POST rate limit, PII redaction & log filter, `pip-audit` |
| **Efficiency** | Ward+service blocking ($O(B \cdot m^2)$), vectorised NumPy, cached startup state (<5s), zero runtime model downloads |
| **Testing** | Unit, API integration, 8-pattern golden test, Macro-F1 gate, 25+ redaction edge cases, BeautifulSoup A11Y tests (`>=85%` coverage) |
| **Accessibility** | WCAG 2.2 AA: landmarks, single `<h1>`, `lang` toggle, skip link, labelled controls, `aria-live`, table captions/scope, no external fonts |

## Honesty Notes
- National platforms such as CPGRAMS/IGMS already provide national-level root-cause themes and repeat detection; NIDAAN focuses on state helpline L1–L4 workflows, Hindi/Hinglish text, closure-integrity checks, intervention tracking, and policy-escalation signals.
- All numbers shown on screen come from synthetic de-identified data (`SYN-W01`..`SYN-W20`) and demonstrate that the measurement system works, not real-world district performance.
