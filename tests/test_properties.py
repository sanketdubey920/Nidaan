"""Hypothesis property-based tests for text normalization and PII redaction."""

from __future__ import annotations

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from core.normalize import extract_concept_tags, normalize_text
from core.redaction import redact_pii

_PHONE_START = st.sampled_from(["6", "7", "8", "9"])
_NINE_DIGITS = st.text(alphabet="0123456789", min_size=9, max_size=9)
_PHONE_PREFIX = st.sampled_from(["", "+91 ", "0"])


@given(st.text(max_size=300))
@settings(max_examples=80, deadline=None)
def test_normalize_text_and_tags_total_on_arbitrary_unicode(raw_text: str) -> None:
    norm = normalize_text(raw_text)
    assert isinstance(norm, str)
    assert norm == norm.strip()
    assert norm == norm.lower()
    tags = extract_concept_tags(raw_text)
    assert len(tags) == len(set(tags))


@given(
    prefix=_PHONE_PREFIX,
    lead=_PHONE_START,
    rest=_NINE_DIGITS,
    context=st.text(alphabet="abcdefghijklmnopqrstuvwxyz ", min_size=0, max_size=40),
)
@settings(max_examples=60, deadline=None)
def test_redaction_never_leaks_phone_numbers(
    prefix: str, lead: str, rest: str, context: str
) -> None:
    phone_str = f"{prefix}{lead}{rest}"
    payload = f"Call {phone_str} regarding {context}"
    result = redact_pii(payload)
    digits_10 = f"{lead}{rest}"
    assert digits_10 not in result.redacted_text
    assert result.total_redactions >= 1


@given(
    g1=st.text(alphabet="0123456789", min_size=4, max_size=4),
    g2=st.text(alphabet="0123456789", min_size=4, max_size=4),
    g3=st.text(alphabet="0123456789", min_size=4, max_size=4),
    sep=st.sampled_from(["", " ", "-"]),
)
@settings(max_examples=60, deadline=None)
def test_redaction_never_leaks_aadhaar_12_digit_patterns(
    g1: str, g2: str, g3: str, sep: str
) -> None:
    aadhaar_str = f"{g1}{sep}{g2}{sep}{g3}"
    payload = f"Citizen ID {aadhaar_str} submitted"
    result = redact_pii(payload)
    assert not re.search(r"\d{4}[\s\-]?\d{4}[\s\-]?\d{4}", result.redacted_text)
    assert result.total_redactions >= 1


@given(
    first=st.sampled_from(["1", "2", "3", "4", "5", "6", "7", "8", "9"]),
    rest=st.text(alphabet="0123456789", min_size=5, max_size=5),
)
@settings(max_examples=60, deadline=None)
def test_redaction_never_leaks_indian_pin_codes(first: str, rest: str) -> None:
    pin = f"{first}{rest}"
    payload = f"Ward area PIN {pin} water leakage"
    result = redact_pii(payload)
    assert pin not in result.redacted_text
    assert result.total_redactions >= 1
