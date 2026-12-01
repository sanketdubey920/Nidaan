"""Centralized configuration and thresholds for NIDAAN.

All algorithmic thresholds, weights, and security defaults live here.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
TEMPLATES_DIR: Path = BASE_DIR / "templates"
STATIC_DIR: Path = BASE_DIR / "static"

SYNTHETIC_COMPLAINTS_PATH: Path = DATA_DIR / "synthetic_complaints.csv"
WARDS_PATH: Path = DATA_DIR / "wards.csv"
LEXICON_PATH: Path = DATA_DIR / "lexicon.yaml"
PLAYBOOK_PATH: Path = DATA_DIR / "playbook.yaml"
LABELED_120_PATH: Path = BASE_DIR / "tests" / "fixtures" / "labeled_120.csv"

RUNTIME_AUDIT_PATH: Path = DATA_DIR / "runtime_audit.jsonl"
RUNTIME_FEEDBACK_PATH: Path = DATA_DIR / "runtime_feedback.jsonl"
RUNTIME_INTERVENTIONS_PATH: Path = DATA_DIR / "runtime_interventions.jsonl"

RANDOM_SEED: int = 42

# Security & API (ephemeral cryptographic fallback when env secrets are unset)
_EPHEMERAL_HMAC_SECRET = secrets.token_urlsafe(32)
_EPHEMERAL_JWT_SECRET = secrets.token_urlsafe(32)
HMAC_SECRET: str = os.getenv("NIDAAN_HMAC_SECRET", _EPHEMERAL_HMAC_SECRET)
JWT_SECRET: str = os.getenv("NIDAAN_JWT_SECRET", _EPHEMERAL_JWT_SECRET)
JWT_ALGORITHM: str = "HS256"
JWT_ISSUER: str = "nidaan-api"
JWT_AUDIENCE: str = "nidaan-portal"
JWT_EXPIRE_MINUTES: int = int(os.getenv("NIDAAN_JWT_EXPIRE_MINUTES", "60"))
ENV_NAME: str = os.getenv("NIDAAN_ENV", "development")


def is_demo_mode() -> bool:
    """Return True when demo seed data and demo login profiles are enabled."""
    cur_env = os.getenv("NIDAAN_ENV", ENV_NAME)
    default_flag = "false" if cur_env.lower() == "production" else "true"
    return os.getenv("NIDAAN_DEMO_MODE", default_flag).lower() in ("1", "true", "yes")


DEMO_MODE: bool = is_demo_mode()
ALLOWED_HOSTS: list[str] = [
    host.strip()
    for host in os.getenv(
        "NIDAAN_ALLOWED_HOSTS",
        "127.0.0.1,localhost,testserver",
    ).split(",")
    if host.strip()
]
ALLOWED_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv(
        "NIDAAN_ALLOWED_ORIGINS",
        "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5173,http://localhost:5173",
    ).split(",")
    if origin.strip()
]
RATE_LIMIT_PER_MIN: int = int(os.getenv("NIDAAN_RATE_LIMIT_PER_MIN", "60"))
MAX_JSON_BODY_BYTES: int = 1 * 1024 * 1024
MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES: int = 20 * 1024 * 1024
MAX_UPLOAD_ZIP_MEMBERS: int = 256
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")


def _is_weak_secret(raw_env: str, resolved: str, ephemeral: str) -> bool:
    """Return True if secret is unset, ephemeral, placeholder, or < 32 chars."""
    return (
        not raw_env
        or resolved == ephemeral
        or "change-me" in raw_env.lower()
        or "change-me" in resolved.lower()
        or len(resolved) < 32
    )


def validate_production_secrets() -> None:
    """Fail fast in production if explicit strong environment secrets are missing."""
    if ENV_NAME.lower() == "production":
        env_jwt = os.getenv("NIDAAN_JWT_SECRET", "")
        if _is_weak_secret(env_jwt, JWT_SECRET, _EPHEMERAL_JWT_SECRET):
            raise RuntimeError(
                "NIDAAN_JWT_SECRET must be set to a strong 32+ char non-placeholder secret in production."
            )
        env_hmac = os.getenv("NIDAAN_HMAC_SECRET", "")
        if _is_weak_secret(env_hmac, HMAC_SECRET, _EPHEMERAL_HMAC_SECRET):
            raise RuntimeError(
                "NIDAAN_HMAC_SECRET must be set to a strong 32+ char non-placeholder secret in production."
            )


# Validation bounds
MAX_TEXT_LENGTH: int = 2000
MAX_REASON_LENGTH: int = 500
MAX_ID_LENGTH: int = 64

# Feature extraction
CHAR_NGRAM_RANGE: tuple[int, int] = (2, 5)
CONCEPT_TAG_WEIGHT: float = 2.0

# Near-duplicate detection (FR-3)
NEAR_DUP_COSINE_THRESHOLD: float = 0.80
NEAR_DUP_WINDOW_DAYS: int = 14

# Issue Case clustering (FR-4)
CASE_DISTANCE_THRESHOLD: float = 0.45
CASE_MIN_DISTINCT_COMPLAINANTS: int = 3
CASE_MAX_SPAN_DAYS: int = 45

# Cause tagging (FR-5)
CAUSE_LOW_CONFIDENCE_THRESHOLD: float = 0.50

# Boomerang & Closure Integrity Score (FR-6)
BOOMERANG_COSINE_THRESHOLD: float = 0.60
BOOMERANG_WINDOW_DAYS: int = 30
CIS_WEIGHT_BOOMERANG: float = 0.40
CIS_WEIGHT_FORCE_CLOSURE: float = 0.20
CIS_WEIGHT_TEMPLATE_REMARK: float = 0.20
CIS_WEIGHT_MISMATCH: float = 0.20
TEMPLATE_REMARK_MIN_COUNT: int = 5
TEMPLATE_REMARK_WINDOW_DAYS: int = 30
MISMATCH_COSINE_THRESHOLD: float = 0.15
CIS_BAND_HEALTHY: float = 80.0
CIS_BAND_WATCH: float = 60.0
K_ANONYMITY_MIN_COUNT: int = 5
SYMPTOM_LOOP_MIN_TEMP_RELIEF: int = 3

# Priority scoring (FR-7)
PRIORITY_CRITICALITY: dict[str, int] = {
    "water": 3,
    "health": 3,
    "power": 2,
    "roads": 2,
}
PRIORITY_DEFAULT_CRITICALITY: int = 1
PRIORITY_AGE_DIVISOR_DAYS: float = 30.0

# EWMA Burst Alerts (FR-8)
EWMA_LAMBDA: float = 0.2
BURST_Z_THRESHOLD: float = 3.0
BURST_CONSECUTIVE_DAYS: int = 2
BURST_MIN_DAILY_COUNT: int = 5
SEASONALITY_FACTORS: dict[int, float] = {
    1: 1.0,
    2: 1.0,
    3: 1.05,
    4: 1.1,
    5: 1.15,
    6: 1.25,
    7: 1.35,
    8: 1.35,
    9: 1.25,
    10: 1.05,
    11: 1.0,
    12: 1.0,
}

# Escalation Radar (FR-9)
ESCALATION_MIN_WARDS: int = 5
ESCALATION_WINDOW_DAYS: int = 60
ESCALATION_MIN_L1_L2_SHARE: float = 0.60

# Cross-department lag hint (FR-16)
CROSS_DEPT_MAX_LAG_DAYS: int = 3
CROSS_DEPT_MIN_CORR: float = 0.60
CROSS_DEPT_MIN_DAYS: int = 10

# Silent area detection (FR-17)
SILENT_AREA_LOW_RATE_FACTOR: float = 0.35

# Impact & Replay (FR-11, FR-12)
IMPACT_PRE_WEEKS: int = 8
IMPACT_POST_WEEKS: int = 8
REPLAY_BASELINE_PENDING_THRESHOLD: int = 30

# Intake check (FR-13)
INTAKE_MATCH_COSINE_THRESHOLD: float = 0.45

# Evaluation gate
MIN_EVAL_MACRO_F1: float = 0.70
