# NIDAAN Governance & Guardrails

1. **No Automated Adverse Action**: NIDAAN only recommends preventive actions; humans decide.
2. **No Officer Identity**: No officer-name field exists in the schema, CSV, or API.
3. **Office/Process-Level Integrity Only**: Closure Integrity Scores (CIS) are aggregated at `(department, ward)` level and carry a warning label that they are process signals, never ratings of a person.
4. **k-Anonymity Suppression**: Units with fewer than 5 closed complaints (`n < 5`) have their CIS and component rates suppressed.
5. **PII Redaction First**: `core/redaction.py` scrubs phone numbers, 12-digit IDs, emails, addresses/PINs, and honorific+name patterns before any downstream processing or logging.
6. **Salted-HMAC Complainant Hashes**: Used solely to count distinct complainants and prevent repeat-filer inflation; never used for blocking or profiling.
7. **Append-Only Audit Log**: Every startup ingest, suggestion, officer decision, intake link, and intervention is logged without PII.
8. **Consent-Gated Speech-to-Text (Roadmap Only)**: Out of scope for v1.0; future voice intake must be strictly opt-in with explicit citizen consent.
