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

- **No Production Default Secrets**: Setting `NIDAAN_ENV=production` requires explicit 32+ character `NIDAAN_JWT_SECRET` and `NIDAAN_HMAC_SECRET` environment variables and refuses startup otherwise.
- **Privacy by Design**: Citizen names, phone numbers, Aadhaar-like 12-digit numbers, PAN numbers, PIN codes, emails, and tokens are scrubbed by `core/redaction.py` before analytical storage or logging (`PIIRedactingFilter`).
- **k-Anonymity Suppression**: Office/unit Closure Integrity Scores with fewer than 5 closures are suppressed (`n >= 5`).
- **Strict Authorization**: Role-Based Access Control separates `Administrator`, `Department Official` (scoped to assigned department), and `Analyst`.
