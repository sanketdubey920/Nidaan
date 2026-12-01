# Changelog

All notable changes to **NIDAAN** are documented in this file.

## [Unreleased] - `hardening`

### Added
- Service layer (`services/upload_service.py`) separating CSV/XLSX parsing, chunked bounded uploads, path-traversal/Zip-Slip/magic-byte verification, and batch ingestion from FastAPI routers.
- Server-side JWT `jti` revocation, user-wide session generation revocation (`sgen`), `POST /api/auth/refresh`, `POST /api/auth/change-password`, and `GET /api/auth/permissions`.
- `TrustedHostMiddleware`, `RequestBodyLimitMiddleware`, thread-safe `PostRateLimiter`, production OpenAPI route disabling, HSTS, and extended PAN/JWT token PII redaction.
- Shared frontend TypeScript domain types (`frontend/src/types/domain.ts`), safe CSV export utility (`frontend/src/utils/csv.ts`), error extraction utility (`frontend/src/utils/errors.ts`), and `ComplaintDetailModal.tsx`.
- Governance & engineering docs (`SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `.dockerignore`).

### Changed
- Standardized repository target runtime to Python 3.13 (`pyproject.toml`, `Dockerfile.backend`, `.github/workflows/ci.yml`, `README.md`).
- Replaced full-table ORM hydration in `/api/complaints/statistics` and `/api/geographic/districts` with SQL `GROUP BY` / `func.count` aggregations.
- Resolved merge conflict markers and aligned `README.md` with six verified evaluation criteria and limitations.

## [1.0.0] - Initial Submission
- FastAPI + SQLAlchemy + Alembic backend with 13 `core/` domain modules covering cross-script normalization, semantic deduplication, Issue Case clustering, TF-IDF + Logistic Regression root-cause classification, CIS (`n >= 5` k-anonymity), priority scoring, EWMA burst alerts, DiD impact verification, policy replay, and pre-closure boomerang risk guard.
- React 19 + TypeScript + Vite 8 multi-portal web UI (`Administrator`, `Department Official`, `Analyst`) and bilingual EN/HI SSR templates.
