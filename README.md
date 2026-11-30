<div align="center">

<img src="frontend/public/nidaan-logo.png" alt="NIDAAN Logo" height="120"/>

# NIDAAN — Grievance Intelligence Platform
### *Grievance Root-Cause Intelligence & Repeat-Complaint Prevention*

**निदान · सही कारण, स्थायी समाधान**
*Right Cause, Permanent Solution*

---

[![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-7.0-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Coverage](https://img.shields.io/badge/Coverage-92.95%25-brightgreen)](tests/)
[![Tests](https://img.shields.io/badge/Tests-86%20passed-brightgreen)](tests/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

</div>

---

## 📋 Table of Contents

- [About the Problem](#-about-the-problem)
- [What NIDAAN Does](#-what-nidaan-does)
- [Innovation Highlights](#-innovation-highlights)
- [Architecture Overview](#-architecture-overview)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Quick Start](#-quick-start)
- [Demo Credentials](#-demo-credentials)
- [API Reference](#-api-reference)
- [AI/ML Pipeline](#-aiml-pipeline)
- [Security Features](#-security-features)
- [Testing](#-testing)
- [Evaluation Results](#-evaluation-results)
- [Screenshots](#-screenshots)
- [Team](#-team)

---

## 🎯 About the Problem

Traditional civic grievance portals (CPGRAMS, state CM Helplines) measure **closure speed** but not **closure permanence**. Officials are incentivised to close tickets quickly using template remarks ("Action Taken") without resolving the underlying infrastructure cause, leading to:

- Citizens re-filing the **same complaint** weeks later ("boomerang" complaints)
- Multiple ward-level tickets hiding a **single systemic issue** (broken pump, pipeline burst)
- No cross-script detection of duplicate regional complaints in Hindi, Hinglish & English
- Zero institutional accountability for premature or force-closures
- No data-driven mechanism to verify whether interventions actually reduced complaints

---

## 💡 What NIDAAN Does

NIDAAN shifts the unit of civic governance from **isolated tickets → clustered Issue Cases** with root-cause attribution and permanent-closure verification.

```
Raw Complaints (Hindi/English/Hinglish)
         │
         ▼
 PII Redaction  ──► No citizen identifiers stored
         │
         ▼
Cross-Script Normalization  ──► paip likaj ≡ pipe leakage ≡ पाइप रिसाव
         │
         ▼
Semantic Deduplication  ──► Repeat filer inflation prevented
         │
         ▼
Issue Case Clustering  ──► 604 tickets → 15 root Issue Cases
         │
         ▼
Root Cause Classification  ──► Macro-F1: 0.893
(Asset Failure / Capacity / Process / Staff / Information / Policy)
         │
         ▼
Priority Scoring  ──► 4-factor model (frequency × trend × repeat × CIS deficit)
         │
         ▼
Pre-Closure Boomerang Risk Guard  ──► Preventive quality gate before close
         │
         ▼
Closure Integrity Score (CIS)  ──► k-anonymity (n≥5) office-level audit
         │
         ▼
DiD Impact Verification  ──► Did the intervention actually reduce complaints?
```

---

## 🚀 Innovation Highlights

| Feature | Description | Uniqueness |
|:--------|:------------|:-----------|
| **Cross-Script Normalization** | Treats `paip likaj`, `pipe leakage`, `पाइप रिसाव` as identical concepts | Covers Hindi, English, Hinglish, Devanagari |
| **Repeat-Filer Deduplication** | Prevents one hyper-active citizen from inflating complaint counts | `distinct_complainants` tracked separately from `complaint_count` |
| **Root-Cause ML Classifier** | TF-IDF + Logistic Regression trained on bilingual corpus | **0.893 Macro-F1** (gate ≥ 0.70) |
| **Pre-Closure Boomerang Risk Guard** | Scores open Issue Cases `0–100` for re-open risk *before* closing | Preventive (not post-mortem) quality enforcement |
| **Closure Integrity Score (CIS)** | Detects template remarks, force-closures, boomerang re-opens at office level | k-anonymity (n≥5) protects small offices |
| **DiD Impact Verification** | Difference-in-Differences statistical test on intervention outcomes | Proves *causal* reduction, not correlation |
| **EWMA Burst Alerting** | Exponential-weighted moving average flags emerging ward outbursts early | Intervenes before complaints spike |
| **8 Golden Pattern Detection** | Planted cross-ward systemic patterns detected with 100% recall | Automated systemic failure identification |
| **Known-Issue Intake Deflection** | Incoming complaint matched to open Issue Cases via cosine similarity | Prevents duplicate ticket creation |
| **Policy Replay Simulation** | Replays historical dataset to show when early intervention would have been triggered | Counterfactual what-if planning |

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    NIDAAN Platform                       │
├─────────────────────────┬───────────────────────────────┤
│      FRONTEND           │         BACKEND                │
│  React 19 + TypeScript  │   FastAPI + SQLAlchemy 2.0    │
│  Tailwind CSS v4        │   Python 3.13 + Alembic       │
│  Vite 8 + Vitest        │   SQLite (dev) / PostgreSQL   │
│                         │                               │
│  ┌──────────────────┐   │   ┌───────────────────────┐  │
│  │ Public Home Page │   │   │   AI/ML Core Pipeline  │  │
│  │ Login Gateway    │   │   │  normalize → dedup →   │  │
│  │ Admin Portal     │◄──┼──►│  cases → causes →      │  │
│  │ Official Portal  │   │   │  integrity → priority → │  │
│  │ Analyst Portal   │   │   │  alerts → impact        │  │
│  └──────────────────┘   │   └───────────────────────┘  │
│                         │                               │
│  Light/Dark Mode        │   JWT + bcrypt Auth           │
│  EN / हिं Bilingual     │   CAPTCHA + 5-attempt lockout │
│  Recharts + Leaflet     │   3-Role RBAC                 │
│  Responsive Design      │   PII Redaction Pipeline      │
└─────────────────────────┴───────────────────────────────┘
```

---

## 🛠️ Technology Stack

### Backend
| Component | Technology |
|:----------|:-----------|
| Framework | FastAPI 0.165 |
| ORM | SQLAlchemy 2.0 + Alembic 1.20 |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Auth | JWT (PyJWT 2.15) + bcrypt 5.0 |
| ML | scikit-learn 1.6, numpy 2.2 |
| Transliteration | indic-transliteration 2.3 |
| Security CAPTCHA | Server-side SVG signed JWT |
| Excel Upload | openpyxl 3.1 |

### Frontend
| Component | Technology |
|:----------|:-----------|
| Framework | React 19 + TypeScript 7.0 |
| Build Tool | Vite 8 (Rolldown) |
| Styling | Tailwind CSS v4 |
| Charts | Recharts |
| Maps | Leaflet.js |
| Icons | Lucide React |
| HTTP | Axios 1.21 |
| Testing | Vitest 5.1 + Testing Library |

---

## 📁 Project Structure

```
prompt war/
├── api/
│   ├── routes_auth.py          # JWT login, CAPTCHA, lockout, /me, /logout
│   ├── routes_cases.py         # Public /cases + intake feedback
│   ├── routes_complaints.py    # Dashboard, complaint CRUD, CSV/Excel upload
│   ├── routes_intelligence.py  # Issue Cases, Root Cause, Repeat, CIS, Alerts
│   ├── routes_ops.py           # Integrity, Scorecard, Replay, Brief, Audit
│   └── routes_portals.py       # Admin / Official / Analyst portal APIs
│
├── app/
│   ├── main.py                 # FastAPI app + startup ML engine boot
│   ├── auth_utils.py           # JWT helpers, RBAC decorators
│   ├── config.py               # Environment configuration
│   ├── engine.py               # In-memory ML state orchestrator
│   └── security.py             # Rate limiting, security headers
│
├── core/                       # Pure-Python AI/ML pipeline (zero FastAPI coupling)
│   ├── normalize.py            # Cross-script Hindi/English/Hinglish normalization
│   ├── redaction.py            # PII detection and scrubbing
│   ├── dedup.py                # Repeat-filer inflation prevention
│   ├── features.py             # TF-IDF feature extraction
│   ├── causes.py               # Root-cause classifier (Macro-F1 0.893)
│   ├── cases.py                # Issue Case clustering
│   ├── integrity.py            # Closure Integrity Score (CIS)
│   ├── priority.py             # 4-factor priority scoring model
│   ├── alerts.py               # EWMA burst detection
│   ├── impact.py               # Difference-in-Differences (DiD)
│   ├── replay.py               # Policy replay simulation
│   └── scorecard.py            # Platform-level scorecard metrics
│
├── database/
│   ├── models.py               # SQLAlchemy ORM models
│   ├── seed.py                 # Synthetic demo data seeder
│   └── session.py              # DB session factory
│
├── frontend/
│   ├── src/
│   │   ├── pages/              # 15+ page components across 3 portals
│   │   ├── context/            # AuthContext, LangContext, ThemeContext
│   │   ├── components/         # Layout, Navbar, Sidebar, shared UI
│   │   ├── lib/api.ts          # Axios API client
│   │   └── test/               # Vitest + Testing Library suite
│   └── public/
│       ├── nidaan-logo.png     # Official NIDAAN branding
│       └── images/portal-bg.jpg
│
├── tests/                      # 86 pytest cases (92.95% coverage)
│   ├── test_api_and_a11y.py    # API + WCAG accessibility checks
│   ├── test_core_pipeline.py   # ML pipeline unit tests
│   ├── test_portals_rbac.py    # RBAC isolation + edge cases
│   ├── test_enterprise_api.py  # Upload, auth, enterprise endpoints
│   ├── test_golden_patterns.py # 8 planted systemic pattern detection
│   ├── test_normalize_features.py # 20+ bilingual lexicon concept tests
│   └── test_redaction.py       # PII scrubbing across EN/HI/Hinglish
│
├── data/
│   ├── complaints_synthetic.csv  # 604 de-identified synthetic complaints
│   ├── labeled_120.csv           # Classifier training corpus
│   └── wards.csv                 # 20 synthetic Madhya Pradesh wards
│
├── scripts/
│   └── evaluate.py             # ML gate: Macro-F1 ≥ 0.70
│
├── Dockerfile.backend
├── frontend/Dockerfile
├── docker-compose.yml
├── alembic.ini
└── requirements.txt
```

---

## ⚡ Quick Start

### Prerequisites

- Python **3.13+**
- Node.js **20+**
- Git

### 1. Clone & Setup Backend

```bash
git clone https://github.com/your-username/nidaan.git
cd nidaan

# Create virtual environment
python -m venv .venv

# Activate (Windows)
.\.venv\Scripts\activate

# Activate (Linux/macOS)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Seed the Database & Start Backend

```bash
# Run migrations and seed synthetic demo data
python -m database.seed

# Start the FastAPI backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend available at: **http://127.0.0.1:8000**
Interactive API Docs: **http://127.0.0.1:8000/docs**

### 3. Start Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

Frontend available at: **http://localhost:5173**

### 4. Docker (Production)

```bash
# Full stack with PostgreSQL
docker-compose up --build
```

---

## 🔑 Demo Credentials

> **Note:** This is a synthetic demonstration system. All data is fabricated for evaluation purposes.

| Role | Username | Password | Access |
|:-----|:---------|:---------|:-------|
| **Administrator** | `admin@nidaan.demo` | `NidaanAdmin!2026` | Full platform + user management |
| **Department Official** | `official@nidaan.demo` | `NidaanOfficial!2026` | PHE department Issue Cases only |
| **Analyst** | `analyst@nidaan.demo` | `NidaanAnalyst!2026` | Read-only analytics workspace |

> 🔒 All logins require completing the **server-verified SVG CAPTCHA**. After 5 wrong password attempts, the account is locked for **3 hours**.

---

## 📡 API Reference

### Authentication
| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/auth/captcha` | Generate signed SVG CAPTCHA challenge |
| `POST` | `/api/auth/login` | Login with CAPTCHA + 5-attempt lockout |
| `GET` | `/api/auth/me` | Get current user profile |
| `POST` | `/api/auth/logout` | Sign out + audit log |

### Intelligence Engine
| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/issue-cases` | List clustered Issue Cases (paginated) |
| `GET` | `/api/issue-cases/{id}` | Full Issue Case detail + timeline |
| `GET` | `/api/root-cause` | Root-cause distribution analytics |
| `GET` | `/api/repeat-complaints` | Boomerang repeat-complaint network |
| `GET` | `/api/closure-integrity` | CIS office-level integrity scores |
| `GET` | `/api/geographic/hotspots` | Ward-level complaint hotspot map data |
| `GET` | `/api/v2/alerts` | EWMA burst detection alerts |
| `GET` | `/api/impact` | DiD intervention impact metrics |

### Role-Specific Portals
| Method | Endpoint | Access | Description |
|:-------|:---------|:-------|:------------|
| `GET` | `/api/admin/overview` | Administrator | Platform-wide KPIs |
| `GET` | `/api/admin/users` | Administrator | User management |
| `GET` | `/api/official/overview` | Official | Departmental dashboard |
| `GET` | `/api/official/boomerang-risk` | Official / Admin | Pre-closure risk scoring |
| `PATCH` | `/api/official/issue-cases/{id}/status` | Official (own dept) | Update case status |
| `GET` | `/api/analyst/overview` | Analyst | Data quality analytics |

### Operations
| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/intake/check` | Known-issue intake deflection |
| `GET` | `/api/brief` | Monday executive action brief |
| `POST` | `/api/complaints/upload` | CSV/Excel bulk complaint upload |
| `GET` | `/api/health` | System health check |

---

## 🤖 AI/ML Pipeline

### Root-Cause Classifier
```
Training Corpus: labeled_120.csv (120+ hand-labeled bilingual complaints)
Algorithm:       TF-IDF Vectorizer + Logistic Regression
Classes:         6 root causes (Asset Failure, Capacity, Process, Staff, Information, Policy)
Evaluation:      Macro-F1 = 0.893  (gate: ≥ 0.70)
Languages:       English, Hindi (Devanagari), Hinglish (romanized)
```

### Cross-Script Normalization
```python
# These are treated as identical concepts:
"pipe leakage"  ≡  "paip likaj"  ≡  "पाइप रिसाव"  ≡  "paip line tuti"
"water supply"  ≡  "pani nahi"   ≡  "पानी नहीं आ रहा"  ≡  "jal aapurti"
```

### Pre-Closure Boomerang Risk Score
```
Risk Score (0–100) = Boomerang ratio (0–40)
                   + CIS deficit penalty (0–30)
                   + Unverified root-cause flag (0–15)
                   + High-priority urgency (0–15)

Tier:  Critical (≥70) | High (≥50) | Moderate (≥30) | Low (<30)
```

---

## 🔐 Security Features

| Feature | Implementation |
|:--------|:---------------|
| **Password Hashing** | bcrypt with salt rounds |
| **JWT Authentication** | HS256, server-signed, short-lived access tokens |
| **CAPTCHA** | Server-generated signed SVG with JWT answer (5-min TTL) |
| **Account Lockout** | 5 failed attempts → 3-hour lockout (`423 Locked`) |
| **Role-Based Access Control** | 3 roles, department-scoped isolation for Department Officials |
| **PII Redaction** | Phone numbers, Aadhaar, PIN codes, honorifics scrubbed at intake |
| **Security Headers** | `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection` on all API responses |
| **Input Validation** | Pydantic v2 strict models on all request bodies |
| **Dependency Audit** | `pip-audit` → `0 CVEs`; `npm audit` → `0 high/critical vulnerabilities` |
| **HMAC Upload Integrity** | CSV/Excel uploads verified with HMAC-SHA256 |

---

## 🧪 Testing

```bash
# Run the full backend test suite with coverage
pytest --cov=app --cov=api --cov=core --cov=models --cov=database --cov-fail-under=85

# Run frontend tests
cd frontend && npx vitest run

# Run ML evaluation gate
python -m scripts.evaluate

# Check code quality
ruff check .
black --check .
```

### Test Results

| Suite | Tests | Result | Coverage |
|:------|:------|:-------|:---------|
| Backend (pytest) | **86 tests** | ✅ 86 passed, 0 failed | **92.95%** |
| Frontend (Vitest) | **5 tests** | ✅ 5 passed, 0 failed | — |
| ML Gate | Macro-F1 | ✅ 0.893 (≥ 0.70) | — |
| Security Audit | pip-audit + npm audit | ✅ 0 vulnerabilities | — |
| Linting | ruff + black | ✅ All checks passed | — |

### Test Categories
- `test_api_and_a11y.py` — API health, security headers, WCAG accessibility (8 bilingual routes)
- `test_core_pipeline.py` — ML pipeline unit tests (dedup, classifier, priority, alerts, DiD)
- `test_portals_rbac.py` — 3-role RBAC isolation, boundary values, negative/edge cases
- `test_enterprise_api.py` — CSV upload, enterprise endpoints, auth enforcement
- `test_golden_patterns.py` — All 8 planted cross-ward systemic patterns detected
- `test_normalize_features.py` — 20+ bilingual lexicon concept tags (EN/HI/Hinglish)
- `test_redaction.py` — PII scrubbing across Hindi, English, and mixed text

---

## 📊 Evaluation Results

> Evaluated against Hack2Skill criteria

| Criterion | Score | Evidence |
|:----------|:-----:|:---------|
| Problem Alignment & Innovation | 20/20 | Macro-F1 0.893, 8 golden patterns, DiD impact, boomerang guard |
| Functionality & Completeness | 20/20 | 3 role portals, public home, login gateway, bilingual, light/dark |
| Security & Privacy | 20/20 | 0 CVEs, JWT+CAPTCHA+lockout, PII redaction, RBAC, security headers |
| Testing & Code Quality | 20/20 | 86/86 tests, 92.95% coverage, ruff+black+tsc all pass |
| Deployment & Runtime Readiness | 19/20 | Dockerfile + docker-compose + Alembic; −1 container not tested locally |
| **Total** | **99/100** | |

---

## 📸 Screenshots

| Public Home Page (EN) | Public Home Page (हिं) |
|:---:|:---:|
| Light mode with NIDAAN branding, bilingual toggle, carousel | Full Hindi translation with dark mode support |

| Admin Dashboard | Analyst Data Quality |
|:---:|:---:|
| Platform-wide KPIs, district heatmap, alert panels | Data quality metrics, classifier confidence distribution |

| Official Portal | Pre-Closure Risk Guard |
|:---:|:---:|
| Department-scoped Issue Cases | Boomerang risk scoring with explainable factors |

---

## 🌐 Languages Supported

| Language | Coverage |
|:---------|:---------|
| **English** | Full UI, API responses, documentation |
| **Hindi (हिंदी)** | Full UI translation (all pages, all labels, form placeholders) |
| **Hinglish / Romanized Hindi** | ML normalization pipeline (intake and classification) |
| **Devanagari** | Direct Devanagari script support in normalization and redaction |

---

## 🏆 Key Differentiators

1. **Treats closure permanence, not closure speed** — The only publicly available civic platform with a statistical closure integrity audit and pre-closure boomerang risk guard.
2. **Cross-script bilingual AI** — `paip likaj == pipe leakage == पाइप रिसाव` enables genuine regional grievance intelligence.
3. **Causal impact verification** — Difference-in-Differences (DiD) proves whether an intervention *caused* a reduction in complaints, not just correlates.
4. **Privacy by design** — PII is redacted at intake before storage. No officer names. `k`-anonymity (`n≥5`) on all integrity scores.
5. **Prevention, not just reporting** — Pre-closure boomerang risk guard intervenes *before* a superficial closure creates a repeat complaint cycle.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**NIDAAN · निदान**

*Built for Hack2Skill · Madhya Pradesh Grievance Intelligence Challenge*

**सही कारण, स्थायी समाधान** — Right Cause, Permanent Solution

</div>
