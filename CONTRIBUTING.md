# Contributing to NIDAAN

Thank you for helping improve **NIDAAN — Grievance Root-Cause Intelligence & Repeat-Complaint Prevention**.

## Development Setup

### Backend (Python 3.13)

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
python -m database.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend (Node 22+)

```bash
cd frontend
npm ci
npm run dev
```

## Coding & Verification Standards

Before committing any change, ensure all checks pass locally:

1. **Formatting & Linting**: `ruff check .` and `black --check .` (max McCabe complexity `<= 10`).
2. **Backend Tests**: `pytest --cov=app --cov=api --cov=core --cov=models --cov=database --cov=services --cov-fail-under=85`
3. **Frontend Checks**: `cd frontend && npx vitest run && npm run build`
4. **ML Gate**: `python -m scripts.evaluate` (`Macro-F1 >= 0.70`)

## Branch & Commit Hygiene

- Branch off `main` (for example `feature/...` or `hardening`).
- Never commit `.env`, `.db`, `.coverage`, `node_modules/`, or citizen PII data.
- Add tests for every security fix, API change, or domain logic update.
