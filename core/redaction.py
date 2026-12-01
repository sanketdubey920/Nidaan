"""PII redaction and logging filter for NIDAAN (FR-1).

Redacts phone numbers, 12-digit Aadhaar-like IDs, emails, PIN-code-plus-address
fragments, and honorific-plus-name patterns across Hindi, English, and Hinglish.
Never stores or returns the removed PII values.
"""

from __future__ import annotations

import logging
import re

from models.schemas import RedactionResult

_JWT_TOKEN_RE = re.compile(
    r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"
)
_SECRET_KV_RE = re.compile(
    r"(?i)\b(?:password|passwd|secret|access_token|authorization|bearer)\s*[:=]\s*[^\s,;\"']+"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_AADHAAR_RE = re.compile(r"(?<!\d)(?:\d{4}[\s\-]?\d{4}[\s\-]?\d{4})(?!\d)")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s\-]?|0)?[6-9]\d{9}(?!\d)")
_ADDRESS_PIN_RE = re.compile(
    r"(?i)(?:house\s*(?:no\.?|number)?|flat\s*(?:no\.?)?|makan\s*(?:no\.?|n\.?)?|"
    r"gali\s*(?:no\.?)?|mohalla|colony|nagar|sector|plot\s*(?:no\.?)?|"
    r"मकान\s*(?:नं\.?|संख्या)?|गली\s*(?:नं\.?)?|मोहल्ला|कॉलोनी|पता)"
    r"[^.!?\n]{0,80}?\b[1-9]\d{5}\b"
)
_PIN_ONLY_RE = re.compile(r"(?<!\d)[1-9]\d{5}(?!\d)")
_EN_HONORIFIC_RE = re.compile(
    r"\b(?:Mr\.?|Mrs\.?|Ms\.?|Shri|Sh\.|Smt\.?|Shrimati|Kumari|Dr\.?|Mohd\.?|Md\.?)"
    r"\s+[A-Za-z]{2,}(?:\s+[A-Za-z]{2,}){0,2}"
)
_HI_HONORIFIC_RE = re.compile(
    r"(?:श्री|श्रीमती|सुश्री|कुमारी|डॉ\.?)\s+[\u0900-\u097F]{2,}(?:\s+[\u0900-\u097F]{2,}){0,2}"
)

_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("jwt_token", _JWT_TOKEN_RE, "[REDACTED_TOKEN]"),
    ("secret_kv", _SECRET_KV_RE, "[REDACTED_SECRET]"),
    ("email", _EMAIL_RE, "[REDACTED_EMAIL]"),
    ("aadhaar_12_digit", _AADHAAR_RE, "[REDACTED_ID]"),
    ("pan_id", _PAN_RE, "[REDACTED_ID]"),
    ("phone", _PHONE_RE, "[REDACTED_PHONE]"),
    ("address_pin", _ADDRESS_PIN_RE, "[REDACTED_ADDRESS]"),
    ("honorific_name_en", _EN_HONORIFIC_RE, "[REDACTED_NAME]"),
    ("honorific_name_hi", _HI_HONORIFIC_RE, "[REDACTED_NAME]"),
    ("pin_code", _PIN_ONLY_RE, "[REDACTED_PIN]"),
]


def redact_pii(text: str) -> RedactionResult:
    """Redact PII from text and return counts by type without removed values."""
    if not text:
        return RedactionResult(redacted_text="", counts_by_type={}, total_redactions=0)

    current = text
    counts: dict[str, int] = {}
    for pii_type, pattern, placeholder in _PATTERNS:
        current, n = pattern.subn(placeholder, current)
        if n > 0:
            counts[pii_type] = counts.get(pii_type, 0) + n

    total = sum(counts.values())
    return RedactionResult(
        redacted_text=current,
        counts_by_type=counts,
        total_redactions=total,
    )


def contains_pii(text: str) -> bool:
    """Return True if any PII pattern is detected in text."""
    return redact_pii(text).total_redactions > 0


class PIIRedactingFilter(logging.Filter):
    """Logging filter that scrubs PII from log messages before emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Redact any PII present in log message or arguments."""
        msg = str(record.getMessage())
        res = redact_pii(msg)
        if res.total_redactions > 0:
            record.msg = res.redacted_text
            record.args = ()
        return True
