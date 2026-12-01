# NIDAAN Production & Free-Host Deployment Guide

This repository ships production Docker images (`Dockerfile.backend` and `frontend/Dockerfile`), Alembic PostgreSQL migrations (`alembic/`), and a live deployment verifier (`python -m scripts.smoke`).

## 1. Required Production Environment Variables

| Variable | Requirement | Example / Notes |
|---|---|---|
| `NIDAAN_ENV` | Set to `production` | Enables fail-fast secret checks, disables `/docs`, sets `Secure` cookie flag |
| `NIDAAN_DEMO_MODE` | Set to `false` | Disables seeding demo users/data and hides demo credentials from `/login` |
| `NIDAAN_JWT_SECRET` | `32+` random chars | Generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `NIDAAN_HMAC_SECRET` | `32+` random chars | Separate key for privacy-preserving PII pseudonymization |
| `NIDAAN_DATABASE_URL` | PostgreSQL DSN | `postgresql+psycopg://user:pass@host:5432/nidaan` |
| `NIDAAN_ALLOWED_HOSTS` | Comma-separated hostnames | e.g. `nidaan-api.onrender.com` or Cloud Run service hostname |
| `NIDAAN_ALLOWED_ORIGINS` | Exact HTTPS frontend origin(s) | e.g. `https://nidaan-ui.onrender.com` |

## 2. Database Migration & Initial Admin Provisioning

`NIDAAN_DEMO_MODE=false` runs `seed_roles_only()` on startup (creating base RBAC roles without demo passwords). Run migrations explicitly before serving traffic:

```bash
alembic upgrade head
```

## 3. Deploy to Render (Free Tier / Starter)

1. Provision a Render PostgreSQL instance and copy its Internal Database URL (`postgresql://...`; prefix with `postgresql+psycopg://`).
2. Create a Web Service from this repo using **Docker** runtime pointing to `./Dockerfile.backend`.
   - Note: `Dockerfile.backend` defaults to `CMD ["uvicorn", ...]` on port `8000`; set Render health check path to `/api/health`.
   - Add the production environment variables from Section 1 (`NIDAAN_ALLOWED_HOSTS` = `<service>.onrender.com`).
3. Create a Static Site (or Web Service using `frontend/Dockerfile`) from `./frontend`:
   - Static build command: `npm ci && npm run build`, publish directory: `dist`.
   - Or deploy `frontend/Dockerfile` with `nginx.conf` adjusted to proxy `/api/` to your Render backend URL.
4. Run smoke verification against your deployed URL:
   ```bash
   python -m scripts.smoke --base-url https://<your-backend-host> --frontend-url https://<your-frontend-host>
   ```

## 4. Deploy to Google Cloud Run (Container-Based Free Tier)

```bash
# 1. Build and push backend image (from repo root)
gcloud builds submit --tag gcr.io/<PROJECT_ID>/nidaan-backend -f Dockerfile.backend .

# 2. Deploy backend with Managed PostgreSQL / Cloud SQL connection
gcloud run deploy nidaan-backend \
  --image gcr.io/<PROJECT_ID>/nidaan-backend \
  --port 8000 \
  --allow-unauthenticated \
  --set-env-vars "NIDAAN_ENV=production,NIDAAN_DEMO_MODE=false,NIDAAN_ALLOWED_HOSTS=<BACKEND_HOST>,NIDAAN_ALLOWED_ORIGINS=https://<FRONTEND_HOST>" \
  --set-secrets "NIDAAN_JWT_SECRET=nidaan-jwt:latest,NIDAAN_HMAC_SECRET=nidaan-hmac:latest,NIDAAN_DATABASE_URL=nidaan-db-url:latest"

# 3. Build and deploy frontend Nginx container
gcloud builds submit --tag gcr.io/<PROJECT_ID>/nidaan-frontend ./frontend
gcloud run deploy nidaan-frontend \
  --image gcr.io/<PROJECT_ID>/nidaan-frontend \
  --port 80 \
  --allow-unauthenticated
```
