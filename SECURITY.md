# Security Policy

## Supported Versions

Security updates target the active `main` and `hardening` branches using Python 3.13 and Node 22/24 LTS runtimes.

## Reporting a Vulnerability

Do not open public GitHub issues for suspected security vulnerabilities.

1. Send a private report to the repository maintainers detailing:
   - Affected component, endpoint, or file path
   - Reproduction steps or proof-of-concept request
   - Potential impact on confidentiality, integrity, or availability
2. We aim to acknowledge reports within 48 hours and validate remediation before public disclosure.

## Security Design Principles in NIDAAN

- **No Production Default Secrets**: Setting `NIDAAN_ENV=production` requires explicit 32+ character non-placeholder `NIDAAN_JWT_SECRET` and `NIDAAN_HMAC_SECRET` environment variables and refuses startup otherwise.
- **Privacy by Design**: Citizen names, phone numbers, Aadhaar-like 12-digit numbers, PAN numbers, PIN codes, emails, and tokens/secrets are scrubbed by `core/redaction.py` before analytical storage or logging (`PIIRedactingFilter`).
- **k-Anonymity Suppression**: Office/unit Closure Integrity Scores with fewer than 5 closures are suppressed (`n >= 5`).
- **Strict Authorization**: Role-Based Access Control separates `Administrator`, `Department Official` (scoped to assigned department), and `Analyst`.

## Architectural Tradeoffs & Single-Instance Notes

1. **Session Transport (`httpOnly` Cookie + Bearer Header Hybrid)**:
   - `/api/auth/login`, `/api/auth/refresh`, and `/api/auth/change-password` set an `httpOnly`, `SameSite=Lax` (`Secure` in production) `nidaan_session` cookie and clear it on `/api/auth/logout`.
   - For SPA cross-origin development (`localhost:5173` -> `127.0.0.1:8000`) and stateless API clients, the API also validates `Authorization: Bearer <jwt>` headers (`nidaan_token` stored in `localStorage` when "Remember me" is enabled, or `sessionStorage` when disabled). Strict CSP (`script-src 'self'`, `style-src 'self'`) limits XSS surface, while production deployments behind a unified HTTPS origin can rely solely on `httpOnly` cookies.
2. **In-Memory Rate Limiter, CAPTCHA Replay Guard & Login Backoff**:
   - `PostRateLimiter`, `_CONSUMED_CAPTCHAS`, `_REVOKED_TOKENS`, `_USER_SESSION_GEN`, and `_AUTH_BACKOFF` use thread-safe in-memory structures (`threading.Lock`) bounded by TTL pruning.
   - This gives zero-dependency speed in single-instance / single-container deployments; horizontally scaled multi-worker clusters should replace these in-memory maps with Redis.
