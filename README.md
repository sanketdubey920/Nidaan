<div align="center">

<img src="frontend/public/nidaan-logo.png" alt="NIDAAN Logo" height="120"/>

# NIDAAN — Grievance Intelligence Platform
### *Grievance Root-Cause Intelligence & Repeat-Complaint Prevention*

**निदान · सही कारण, स्थायी समाधान**
*Beyond Resolution. Towards Prevention.*

---

[![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-7.0-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Coverage](https://img.shields.io/badge/Coverage-93.75%25-brightgreen)](tests/)
[![Tests](https://img.shields.io/badge/Tests-104%20passed-brightgreen)](tests/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

</div>

---

## 📋 Table of Contents

- [About the Problem](#-about-the-problem)
- [What NIDAAN Does](#-what-nidaan-does)
- [Requirement to Implementation Mapping](#-requirement-to-implementation-mapping)
- [Architecture Overview](#-architecture-overview)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Quick Start](#-quick-start)
- [Demo Credentials](#-demo-credentials)
- [API Reference](#-api-reference)
- [AI/ML Pipeline](#-aiml-pipeline)
- [Security Features](#-security-features)
- [Testing](#-testing)
- [Evaluation Criteria & Codebase Evidence](#-evaluation-criteria--codebase-evidence)
- [Limitations](#-limitations)
- [License](#-license)

---

## 🎯 About the Problem

Traditional civic grievance portals (CPGRAMS, state CM Helplines 181) emphasize **closure speed** rather than **closure permanence**. Closing tickets rapidly with generic remarks without addressing underlying infrastructure or workflow root causes leads to:

- Citizens re-filing the **same complaint** weeks later ("boomerang" repeat complaints)
- Multiple ward-level tickets masking a **single systemic failure** (broken pump, pipeline burst, overloaded transformer)
- Missed cross-script links across Hindi (Devanagari), Hinglish (romanized), and English descriptions
- Premature or forced closures without office-level quality visibility
- Limited causal feedback on whether departmental interventions reduced grievance recurrence

---

## 💡 What NIDAAN Does

NIDAAN implements the **Detect → Diagnose → Prioritise → Act → Verify** prevention loop, shifting grievance intelligence from isolated tickets to clustered **Issue Cases**:

```
Raw Complaints (Hindi / English / Hinglish)
         │
         ▼
 PII Redaction (core/redaction.py) ──► Names, phones, Aadhaar, PAN, PIN, tokens scrubbed
         │
         ▼
 Cross-Script Normalization (core/normalize.py) ──► paip likaj ≡ pipe leakage ≡ पाइप रिसाव
         │
         ▼
 Semantic Deduplication (core/dedup.py) ──► Prevents single repeat-filer count inflation
         │
         ▼
 Issue Case Clustering (core/cases.py) ──► Ward + service clusters (min 3 distinct complainants)
         │
         ▼
 Root Cause Classifier (core/causes.py) ──► TF-IDF + Logistic Regression (Macro-F1: 0.893)
         │
         ▼
 4-Factor Priority Scoring (core/priority.py) ──► Distinct complainants, boomerangs, criticality, age
         │
         ▼
 Pre-Closure Boomerang Guard (core/boomerang.py) ──► Preventive 0–100 re-open risk gate
         │
         ▼
 Closure Integrity & EWMA Alerts (core/integrity.py, core/alerts.py) ──► k-anonymity (n >= 5)
         │
         ▼
 DiD Impact Verification (core/impact.py) ──► Indicative before/after treatment vs control check
```

---

## 🔗 Requirement to Implementation Mapping

| Problem Statement Loop Stage | Implemented Feature | API Endpoint(s) | Automated Verification Test(s) |
| :--- | :--- | :--- | :--- |
| **Detect** (De-duplication & Clustering) | Cross-script normalization, semantic repeat linking, Ward + category Issue Case clustering, EWMA anomaly bursts | `GET /api/issue-cases`, `GET /api/repeat-complaints`, `GET /api/v2/alerts`, `GET /api/alerts`, `POST /api/intake/check` | `tests/test_normalize_features.py`, `tests/test_golden_patterns.py`, `tests/test_core_pipeline.py` |
| **Diagnose** (Root-Cause Attribution) | 6-class bilingual TF-IDF + Logistic Regression classifier with low-confidence abstention (`< 0.50`) | `GET /api/root-cause`, `GET /api/root-cause/{issue_id}`, `POST /api/issue-cases/analyse` | `tests/test_core_pipeline.py`, `scripts/evaluate.py` |
| **Prioritise** (Urgency & Prevention) | 4-factor Priority Score & Pre-Closure Boomerang Risk Guard (`Critical`/`High`/`Moderate`/`Low`) | `GET /api/cases`, `GET /api/official/boomerang-risk` | `tests/test_core_pipeline.py`, `tests/test_engineering_architecture.py`, `tests/test_portals_rbac.py` |
| **Act** (Human Verification & Interventions) | Officer Accept/Modify/Reject verification, known-issue intake linking, departmental intervention logging | `POST /api/root-cause/{issue_id}/feedback`, `POST /api/v2/interventions`, `PATCH /api/interventions/{id}`, `PATCH /api/official/issue-cases/{id}/status` | `tests/test_enterprise_api.py`, `tests/test_qa_comprehensive.py`, `tests/test_portals_rbac.py` |
| **Verify** (Outcome & Integrity Audit) | Closure Integrity Score (`k`-anonymity `n >= 5`), Difference-in-Differences (DiD) impact, Policy Replay, PII-free audit log | `GET /api/closure-integrity`, `GET /api/impact`, `GET /api/replay`, `GET /api/audit-logs`, `GET /api/scorecard` | `tests/test_core_pipeline.py`, `tests/test_security_hardening.py`, `tests/test_api_and_a11y.py` |

---

## 🏗️ Architecture Overview

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full architecture diagrams (including Mermaid workflow) and Decision Records.

```
┌──────────────────────────────────────────────────────────┐
│                     NIDAAN Platform                      │
├──────────────────────────┬───────────────────────────────┤
│       FRONTEND           │          BACKEND              │
│  React 19 + TypeScript   │   FastAPI + SQLAlchemy 2.1    │
│  Tailwind CSS v4         │   Python 3.13 + Alembic       │
│  Vite 8 + Vitest         │   SQLite (dev) / PostgreSQL   │
│                          │                               │
│  • Public Home Page      │   • Modular api/ + services/  │
│  • Login Gateway         │   • Pure-Python core/ ML      │
│  • Administrator Portal  │   • JWT (jti + sgen) + bcrypt │
│  • Official Portal       │   • Signed Single-Use CAPTCHA │
│  • Analyst Portal        │   • 3-Role RBAC + Dept Scope  │
│  • EN / हिं + Dark Mode  │   • PII Redaction Pipeline    │
└──────────────────────────┴───────────────────────────────┘
```

---

## 🛠️ Technology Stack

### Backend
| Component | Technology |
|:----------|:-----------|
| Runtime & Framework | Python 3.13, FastAPI 0.165 |
| ORM & Migrations | SQLAlchemy 2.1 + Alembic 1.20 |
| Database | SQLite (dev) / PostgreSQL 16 (prod) |
| Authentication | PyJWT 2.15 (`HS256`) + bcrypt 5.0 |
| ML & NLP | scikit-learn 1.6, numpy 2.2, indic-transliteration 2.3 |
| Spreadsheets | openpyxl 3.1 |

### Frontend
| Component | Technology |
|:----------|:-----------|
| Framework | React 19 + TypeScript |
| Build Tool | Vite 8 |
| Styling | Tailwind CSS v4 |
| Charts & Maps | Recharts 3, Leaflet 1.9 |
| HTTP & Testing | Axios, Vitest 5.1 + React Testing Library |

---

## 📁 Project Structure

```
.
├── api/
│   ├── routes_admin.py             # Administrator user, department, role, dataset, health APIs
│   ├── routes_auth.py              # Login, CAPTCHA, token refresh, password rotation, logout
│   ├── routes_cases.py             # Public /cases API & officer feedback
│   ├── routes_complaints.py        # Overview KPIs, SQL statistics, complaints query, upload API
│   ├── routes_intel_actions.py     # Alerts, interventions, DiD impact, reports, audit logs
│   ├── routes_intel_analytics.py   # Issue cases, root cause, repeats, CIS, geographic SQL APIs
│   ├── routes_intelligence.py      # Composite router combining analytics + actions
│   ├── routes_ops.py               # Legacy operational integrity, replay, intake check, scorecard
│   ├── routes_portals.py           # Composite router combining admin + workspace portals
│   ├── routes_ssr.py               # Server-side Jinja2 WCAG HTML views
│   └── routes_workspace.py         # Department Official & Analyst dashboards + public feedback
├── app/
│   ├── auth_utils.py               # JWT creation/revocation (jti + sgen), RBAC & permissions
│   ├── config.py                   # Environment config, thresholds, production secret guards
│   ├── engine.py                   # Startup ML state builder
│   ├── i18n.py                     # EN/HI SSR UI dictionary
│   ├── main.py                     # FastAPI factory, TrustedHost, lifespan, exception handlers
│   └── security.py                 # SecurityHeaders, RequestBodyLimit, CorrelationId, RateLimiter
├── core/
│   ├── alerts.py                   # EWMA burst alerting & cross-department hints
│   ├── boomerang.py                # Pre-closure boomerang risk scoring
│   ├── cases.py                    # Issue Case clustering
│   ├── causes.py                   # TF-IDF + Logistic Regression root-cause classifier
│   ├── dedup.py                    # Repeat-filer deduplication
│   ├── features.py                 # Character n-gram + concept-tag TF-IDF features
│   ├── impact.py                   # Difference-in-Differences (DiD) evaluation
│   ├── integrity.py                # Closure Integrity Score (CIS) with k-anonymity (n >= 5)
│   ├── normalize.py                # Cross-script Hindi/English/Hinglish normalization
│   ├── priority.py                 # 4-factor priority scoring
│   ├── redaction.py                # PII & token scrubbing + PIIRedactingFilter
│   ├── replay.py                   # Counterfactual policy replay
│   └── scorecard.py                # Platform scorecard & Macro-F1 computation
├── database/
│   ├── models.py                   # 15 SQLAlchemy ORM models
│   ├── seed.py                     # Synthetic dataset & role seeder
│   └── session.py                  # Engine & rollback-safe get_db session dependency
├── services/
│   └── upload_service.py           # Chunked upload, path/magic-byte/Zip-Slip/formula protection
├── frontend/src/
│   ├── components/                 # Layout, UI primitives, ComplaintDetailModal, NidaanLogo
│   ├── context/                    # AuthContext, LangContext, ThemeContext
│   ├── data/                       # homeCopy.ts bilingual landing copy
│   ├── lib/api.ts                  # Axios instance & session token helpers
│   ├── pages/                      # Admin, Official, Analyst, and shared analytics pages
│   ├── types/domain.ts             # Shared TypeScript interfaces
│   ├── utils/                      # badges.ts, csv.ts (formula safe), errors.ts
│   └── test/App.test.tsx           # Vitest UI, RBAC guard, and utility tests
├── scripts/
│   ├── evaluate.py                 # Classifier evaluation script (Macro-F1 >= 0.70 gate)
│   └── generate_data.py            # Synthetic dataset generator
├── data/
│   ├── lexicon.yaml
│   ├── playbook.yaml
│   ├── synthetic_complaints.csv    # Synthetic grievance dataset
│   └── wards.csv                   # Synthetic Madhya Pradesh wards
├── templates/                      # WCAG Jinja2 SSR templates
├── tests/                          # 104 pytest unit, integration, security, and A11Y tests
│   └── fixtures/labeled_120.csv    # Labeled root-cause evaluation corpus
├── docs/ARCHITECTURE.md
├── Dockerfile.backend
├── frontend/Dockerfile
├── docker-compose.yml
├── alembic.ini
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

---

## ⚡ Quick Start

### Prerequisites

- Python **3.13+**
- Node.js **22+**
- Git

### 1. Setup Backend

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
python -m database.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend API: **http://127.0.0.1:8000**  
OpenAPI Docs (non-production only): **http://127.0.0.1:8000/docs**

### 2. Setup Frontend

```bash
cd frontend
npm ci
npm run dev
```

Frontend Dev Server: **http://localhost:5173**

### 3. Docker Stack & Production Deployment

```bash
docker compose up --build
```

For production environments (Render, Google Cloud Run, or self-hosted Docker + Postgres), see [docs/DEPLOY.md](docs/DEPLOY.md) for required environment secrets (`NIDAAN_ENV=production`, `NIDAAN_DEMO_MODE=false`) and migration steps (`alembic upgrade head`).

---

## 🔑 Demo Credentials

> **Note:** All records in this repository are synthetic demonstration data. Demo accounts and auto-fill login cards are only enabled when `NIDAAN_DEMO_MODE=true` (disabled automatically when `NIDAAN_ENV=production`).

| Role | Username | Password | Access Scope |
|:-----|:---------|:---------|:-------------|
| **Administrator** | `admin@nidaan.demo` | `NidaanAdmin!2026` | Full governance, RBAC user management, audit logs |
| **Department Official** | `official@nidaan.demo` | `NidaanOfficial!2026` | Scoped strictly to `Public Health Engineering` |
| **Analyst** | `analyst@nidaan.demo` | `NidaanAnalyst!2026` | Data uploads, quality audits, cross-department analytics |

---

## 📡 API Reference

### Authentication & Sessions
| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/auth/demo-config` | Report `demo_mode` status and optional demo profiles when enabled |
| `GET` | `/api/auth/captcha` | Generate signed single-use SVG CAPTCHA + accessible non-visual math question |
| `POST` | `/api/auth/login` | Authenticate with CAPTCHA, `(account, ip)` exponential backoff (`423`), and `httpOnly` cookie |
| `POST` | `/api/auth/refresh` | Rotate session JWT and revoke superseded token |
| `POST` | `/api/auth/change-password` | Validate password strength, update bcrypt hash, rotate token |
| `GET` | `/api/auth/me` | Return authenticated user profile and permissions |
| `GET` | `/api/auth/permissions` | Return active role permission list and department scope |
| `POST` | `/api/auth/logout` | Revoke active Bearer JWT (`jti`), clear session cookie, and log audit event |

### Intelligence, Portals & Operations
| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/dashboard/overview` | Overview KPIs and trend charts (department-scoped for Officials) |
| `GET` | `/api/complaints` / `/statistics` | Filterable complaints with escaped SQL `LIKE` & SQL `GROUP BY` stats |
| `POST` | `/api/complaints/upload` | Bounded CSV/XLSX ingestion (`Analyst`/`Administrator`) |
| `GET` | `/api/issue-cases` / `/{issue_id}` | Clustered Issue Cases and timeline details |
| `POST` | `/api/root-cause/{issue_id}/feedback` | Officer human-in-the-loop verification decision |
| `GET` | `/api/official/boomerang-risk` | Pre-closure boomerang re-open risk scores |
| `PATCH` | `/api/official/issue-cases/{issue_id}/status` | Update status (department-scoped) |
| `GET` | `/api/admin/*` | Administrator overview, users, departments, roles, datasets, system health |
| `GET` | `/api/geographic/districts` / `/hotspots` | SQL-aggregated district counts and ward hotspots |
| `GET` | `/api/v2/alerts` / `POST /api/alerts/{id}/acknowledge` | EWMA escalation alerts and acknowledgment |
| `GET` | `/api/impact` / `POST /api/v2/interventions` | Preventive interventions and DiD verification |
| `GET` | `/api/health` | Service health probe |

---

## 🤖 AI/ML Pipeline

- **Classifier**: Character n-gram (`2..5`) + curated concept-tag TF-IDF + Logistic Regression trained on `tests/fixtures/labeled_120.csv`. Observed `python -m scripts.evaluate` Macro-F1: **0.893** (gate `>= 0.70`).
- **Low-Confidence Flagging**: Predictions below `CAUSE_LOW_CONFIDENCE_THRESHOLD` (`0.50`) are flagged for mandatory manual inspection.
- **Cross-Script Normalization**: Hinglish/Hindi/English tokens map to unified concept tags (e.g., `paip likaj`, `pipe leakage`, `पाइप रिसाव`).

---

## 🔐 Security Features

| Security Control | Implementation & Evidence |
|:-----------------|:--------------------------|
| **Password Security** | bcrypt salted hashes + shared password strength validator ([app/auth_utils.py](app/auth_utils.py)) |
| **JWT & Session Revocation** | `HS256` with `iss`, `aud`, `jti`, and per-user `sgen` invalidation on logout, refresh, password rotation, and admin changes ([app/auth_utils.py](app/auth_utils.py), [api/routes_auth.py](api/routes_auth.py)) |
| **CAPTCHA & Backoff** | Single-use JWT CAPTCHA (`jti` replay protection + non-visual math alt) + `(account, ip)` exponential backoff (`423 Locked` + `Retry-After`) + thread-safe rate limiter ([api/routes_auth.py](api/routes_auth.py), [app/security.py](app/security.py)) |
| **RBAC & IDOR Prevention** | 3-role enforcement + `enforce_department_scope()` / `official_department()` across portals, complaints, statistics, alerts, geographic queries, and reports ([app/auth_utils.py](app/auth_utils.py)) |
| **Transport & Request Bounds** | `TrustedHostMiddleware`, `RequestBodyLimitMiddleware` (`1 MB` JSON limit), `SecurityHeadersMiddleware` (CSP, `X-Frame-Options: DENY`, `nosniff`, COOP, CORP, production HSTS, production `/docs` disabled) ([app/main.py](app/main.py), [app/security.py](app/security.py)) |
| **Upload & Export Defense** | Chunked `5 MB` cap, filename path-traversal stripping, NUL screening, OOXML magic-byte & Zip-Slip validation, SQL `LIKE` escaping, and CSV formula prefix neutralization ([services/upload_service.py](services/upload_service.py), [frontend/src/utils/csv.ts](frontend/src/utils/csv.ts)) |
| **Privacy by Design** | PII/PAN/JWT scrubbing at intake and log filter (`PIIRedactingFilter`) + `k`-anonymity (`n >= 5`) ([core/redaction.py](core/redaction.py), [core/integrity.py](core/integrity.py)) |

---

## 🧪 Testing

```bash
# Backend formatting, lint, type-check, dead-code, and branch coverage gate (>= 95%)
ruff check .
black --check .
mypy .
vulture app api core database models services scripts --min-confidence 80
pytest --cov --cov-branch

# Frontend type-check, dead-code, unit tests, production build, and live Playwright axe-core audit
cd frontend && npx tsc --noEmit && npx knip && npx vitest run --coverage && npm run build

# ML evaluation gate (in-sample + 5-fold stratified cross-validation)
python -m scripts.evaluate
```

Observed results on branch `hardening`:
- **Pytest**: `118 passed`, branch coverage **95.60%** (`fail_under = 95` passed; Hypothesis property tests + Phase 4–6 verification included)
- **Vitest**: `11 passed` (`frontend/src/test/App.test.tsx`; V8 coverage: `39.42%` statements / `39.03%` branches)
- **Playwright + axe-core (`wcag2a`, `wcag2aa`, `wcag22aa`)**: `0` violations across tested public & portal routes in English/Hindi and light/dark modes (`frontend/a11y/audit.mjs`)
- **Ruff, Black, Mypy, Vulture**: zero errors
- **Classifier Gate**: in-sample Macro-F1 `0.893` (gate `>= 0.70`), 5-fold stratified CV Macro-F1 `0.740 +/- 0.127` (`tests/fixtures/labeled_120.csv`)

---

## 📊 Evaluation Criteria & Codebase Evidence

| Evaluation Criterion | Implemented Capabilities & Codebase Evidence |
|:---------------------|:---------------------------------------------|
| **Code Quality** | Layered separation (`api/` routers, `services/upload_service.py`, pure `core/` modules, `database/` ORM, `frontend/src/{types,utils,components}`); Ruff (`E,F,I,W,B,UP,C901,SIM,PERF,BLE,S,RUF`, `max-complexity = 10`), Black (`line-length = 88`), `mypy` (`strict = true` on `core.*`/`services.*`), `vulture`, `tsc`, and `knip` |
| **Security** | JWT `jti` + `sgen` revocation ([app/auth_utils.py](app/auth_utils.py)), `httpOnly` cookie + Bearer auth ([api/routes_auth.py](api/routes_auth.py)), ephemeral dev secrets + production fail-fast guard + `NIDAAN_DEMO_MODE` gating ([app/config.py](app/config.py)), `TrustedHostMiddleware` & hidden production docs ([app/main.py](app/main.py)), `RequestBodyLimitMiddleware` & strict `style-src 'self'` CSP/HSTS ([app/security.py](app/security.py)), upload magic-byte/Zip-Slip/formula guards ([services/upload_service.py](services/upload_service.py)), PII/token log filter ([core/redaction.py](core/redaction.py)) |
| **Efficiency** | SQL `GROUP BY` & `func.count` aggregations in `complaint_statistics` ([api/routes_complaints.py](api/routes_complaints.py)) and `get_geographic_districts` ([api/routes_intel_analytics.py](api/routes_intel_analytics.py)), composite SQL indexes ([database/models.py](database/models.py)), chunked bounded upload streaming ([services/upload_service.py](services/upload_service.py)), Vite vendor chunking ([frontend/vite.config.ts](frontend/vite.config.ts)) |
| **Testing** | 118 pytest tests (`95.60%` branch coverage, Hypothesis property tests, security, RBAC, golden pattern recall), 11 Vitest UI/utility tests (`frontend/src/test/App.test.tsx`), `scripts/smoke.py` live check, and CI gates ([.github/workflows/ci.yml](.github/workflows/ci.yml)) |
| **Accessibility** | Accessible non-visual math CAPTCHA alternative ([api/routes_auth.py](api/routes_auth.py), [frontend/src/pages/LoginPage.tsx](frontend/src/pages/LoginPage.tsx)), skip links, semantic landmarks, `:focus-visible` outlines, Devanagari fallback & `aria-live` language announcements ([frontend/src/context/LangContext.tsx](frontend/src/context/LangContext.tsx)), chart `<figure>` & collapsible data tables, keyboard district map controls ([frontend/src/pages/GeographicPage.tsx](frontend/src/pages/GeographicPage.tsx)), pauseable hero carousel + `prefers-reduced-motion`, 24px+ touch targets, and automated Playwright `@axe-core/playwright` (`frontend/a11y/audit.mjs`) |
| **Problem Statement Alignment** | Full **Detect → Diagnose → Prioritise → Act → Verify** prevention pipeline: cross-script normalization ([core/normalize.py](core/normalize.py)), repeat-filer dedup ([core/dedup.py](core/dedup.py)), Issue Case clustering ([core/cases.py](core/cases.py)), root-cause ML ([core/causes.py](core/causes.py)), pre-closure boomerang guard ([core/boomerang.py](core/boomerang.py)), CIS (`k`-anonymity) ([core/integrity.py](core/integrity.py)), DiD impact ([core/impact.py](core/impact.py)) |

---

## ⚠️ Limitations

1. **Synthetic Data Only**: All grievance records in [data/synthetic_complaints.csv](data/synthetic_complaints.csv) and ward fixtures in [data/wards.csv](data/wards.csv) are fabricated for demonstration and do not contain real CM Helpline 181 citizen filings.
2. **Small Labeled Training Set**: The TF-IDF + Logistic Regression root-cause classifier in [core/causes.py](core/causes.py) is trained on ~120 labeled examples (`tests/fixtures/labeled_120.csv`), which limits generalization on unseen civic domains without additional labeled data.
3. **Human Verification Required**: Predicted root causes, priority scores, boomerang risk flags, and DiD impact estimates are decision-support signals that require explicit verification by a Department Official or Administrator before field execution.
4. **No Automated Adverse Action**: NIDAAN deliberately excludes individual officer identifiers from complaint models (`Complaint` stores no officer column) and never triggers automated disciplinary, punitive, or benefit-denial decisions against citizens or government personnel.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
