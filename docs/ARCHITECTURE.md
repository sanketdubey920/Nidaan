# NIDAAN Architecture & Engineering Guide

## 1. System Architecture & Layer Boundaries

NIDAAN enforces clean separation between transport/HTTP routing, application services, pure-Python AI/ML domain logic, persistence models, and the React UI:

```mermaid
flowchart LR
    UI["React 19 + TS Frontend<br/>(Home / Login / Admin / Official / Analyst)"] -->|"HTTPS / JSON + Bearer JWT + X-Request-ID"| API
    subgraph Backend ["FastAPI Backend (Python 3.13)"]
        MW["Security & Observability Middleware<br/>TrustedHost · RequestBodyLimit · CSP/HSTS · CorrelationId"] --> API
        API["api/ Routers<br/>auth · admin · workspace · complaints · intel_* · ops · ssr"] --> SVC["services/<br/>upload_service.py"]
        API --> CORE["core/ (Infrastructure-Free Domain & ML)<br/>normalize · redaction · dedup · features · causes<br/>cases · integrity · priority · alerts · impact · replay · scorecard · boomerang"]
        SVC --> CORE
        API --> DB["database/<br/>SQLAlchemy 2.0 ORM · Alembic · Rollback-Safe Session"]
        SVC --> DB
    end
    DB --> PG[("SQLite (dev) / PostgreSQL 16 (prod)")]
```

```
frontend/ (React 19 + TS + Tailwind v4 + Vite 8)
   ├── components/                # Layout, UI primitives, ComplaintDetailModal
   ├── types/                     # Shared domain TypeScript interfaces (domain.ts)
   └── utils/                     # Pure UI helpers (badge variant mappers, safe CSV export, API errors)
   │  REST (HTTPS / JSON, Bearer JWT, X-Request-ID)
   ▼
api/ (FastAPI Routers & Request Validation)
   ├── routes_auth.py             # Single-use SVG CAPTCHA JWT, login lockout, /refresh, /change-password, /logout
   ├── routes_portals.py          # Composite router combining routes_admin + routes_workspace
   │     ├── routes_admin.py      # Administrator governance (/admin/*)
   │     └── routes_workspace.py  # Official (/official/*), Analyst (/analyst/*), Public feedback
   ├── routes_complaints.py       # Overview KPIs, SQL statistics, filtered complaints, upload HTTP endpoint
   ├── routes_intelligence.py     # Composite router combining analytics + actions sub-routers
   │     ├── routes_intel_analytics.py # Issue cases, root cause, repeats, CIS, SQL geographic APIs
   │     └── routes_intel_actions.py   # Alerts, interventions, DiD impact, reports, audit logs
   ├── routes_cases.py            # Legacy public /cases API & officer feedback
   ├── routes_ops.py              # Integrity, alerts, escalations, scorecard, replay, intake deflection, brief
   └── routes_ssr.py              # WCAG-compliant Jinja2 HTML pages (/integrity, /impact, /intake, etc.)
   │
   ├──► services/ (Application Service Layer)
   │      upload_service.py       # CSV/XLSX parsing, streaming cap, magic-byte/Zip-Slip guards, ingestion
   │
   ├──► core/ (Infrastructure-Free Domain & ML Logic)
   │      normalize, redaction, dedup, features, causes, cases,
   │      integrity, priority, alerts, impact, replay, scorecard, boomerang
   │
   └──► database/ (SQLAlchemy 2.0 ORM, Rollback-Safe Session, Seeder, Alembic)
```

## 2. Architecture Decision Records (ADRs)

1. **Infrastructure-Free `core/` Package**: All clustering, NLP normalization, CIS, DiD impact, and pre-closure boomerang risk scoring live in `core/` operating on plain dataclasses/Pydantic schemas so unit tests run deterministically without a DB or FastAPI server.
2. **Single-Use Signed CAPTCHA JWTs (`typ="captcha"`, `jti`) + Revocable Access JWTs (`typ="access"`, `iss`, `aud`, `jti`, `sgen`)**: Prevents CAPTCHA token replay, rejects CAPTCHA tokens if presented as Bearer authorization credentials, and revokes access tokens on logout, refresh, password change, or admin account updates.
3. **k-Anonymity (`n >= 5`) & PII Redaction by Design**: Citizen names/phones/Aadhaar/PAN/PIN codes/tokens are scrubbed before DB insert and log emission (`PIIRedactingFilter`), and small office closures below `n = 5` are suppressed cleanly.
4. **Centralized Middleware & Safe Failure Handling**:
   - `TrustedHostMiddleware` validates incoming `Host` headers against `ALLOWED_HOSTS`.
   - `RequestBodyLimitMiddleware` caps non-upload JSON payloads (`1 MB`) before JSON parsing.
   - `CorrelationIdMiddleware` assigns `X-Request-ID` to every response and log line.
   - `SecurityHeadersMiddleware` sets CSP (`script-src 'self'`), `X-Frame-Options: DENY`, `nosniff`, `Permissions-Policy`, `COOP`, `CORP`, production HSTS, and `no-store` on auth routes.
   - `get_db()` automatically executes `db.rollback()` on unhandled exceptions; centralized handlers return `{detail, request_id}` without stack-trace disclosure.

## 3. Environment Variables

| Variable | Purpose | Production Requirement |
| :--- | :--- | :--- |
| `NIDAAN_ENV` | `development` or `production` | Must be `production` in live deployments |
| `NIDAAN_JWT_SECRET` | HS256 JWT signing key | Required >= 32 random chars in `production` (startup fails fast otherwise) |
| `NIDAAN_HMAC_SECRET` | Complainant ID pseudonymization key | Required >= 32 random chars in `production` |
| `DATABASE_URL` | SQLAlchemy DB URL (SQLite dev / PostgreSQL prod) | Set to PostgreSQL DSN in Docker/prod |
| `NIDAAN_ALLOWED_ORIGINS` | Comma-separated CORS origins | Restrict to deployed frontend origins |
| `NIDAAN_ALLOWED_HOSTS` | Comma-separated TrustedHost allowlist | Restrict to deployed domains |
| `NIDAAN_RATE_LIMIT_PER_MIN` | Sliding-window per-IP request limit | Default `60` |
