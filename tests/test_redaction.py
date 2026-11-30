"""Edge-case tests for PII redaction and logging filter (FR-1)."""

from __future__ import annotations

import logging

import pytest

from core.redaction import PIIRedactingFilter, contains_pii, redact_pii


@pytest.mark.parametrize(
    ("raw", "expected_type"),
    [
        ("Call me at 9876543210 regarding water.", "phone"),
        ("My number is +91 9876543210 please help.", "phone"),
        ("Contact 09123456789 urgently.", "phone"),
        ("Aadhaar 1234 5678 9012 attached.", "aadhaar_12_digit"),
        ("ID 1234-5678-9012 not verified.", "aadhaar_12_digit"),
        ("Ref 123456789012 pending.", "aadhaar_12_digit"),
        ("Email citizen.test@example.com for update.", "email"),
        ("Send copy to ram_kumar+1@gov.in.", "email"),
        ("House No. 42, Shanti Nagar 462001", "address_pin"),
        ("Gali no 3, Sector 4, Bhopal 462016", "address_pin"),
        ("मकान नं. 15, शिव नगर 462003 में पानी नहीं", "address_pin"),
        ("Mr. Rajesh Sharma filed this.", "honorific_name_en"),
        ("Mrs. Sunita Verma waiting for pension.", "honorific_name_en"),
        ("Ms. Priya Nair reported pothole.", "honorific_name_en"),
        ("Shri Anil Tiwari requested tanker.", "honorific_name_en"),
        ("Smt. Kavita Devi form rejected.", "honorific_name_en"),
        ("Dr. Vivek Joshi inspected clinic.", "honorific_name_en"),
        ("Mohd. Imran Ansari reported power cut.", "honorific_name_en"),
        ("श्री रमेश कुमार की शिकायत दर्ज है", "honorific_name_hi"),
        ("श्रीमती गीता देवी को पेंशन नहीं मिली", "honorific_name_hi"),
        ("डॉ. सुरेश शर्मा अस्पताल में नहीं हैं", "honorific_name_hi"),
        ("PIN 462001 area has no power.", "pin_code"),
    ],
)
def test_redaction_detects_and_scrubs_pii(raw: str, expected_type: str) -> None:
    res = redact_pii(raw)
    assert res.total_redactions >= 1
    assert expected_type in res.counts_by_type
    assert "9876543210" not in res.redacted_text
    assert "1234 5678 9012" not in res.redacted_text
    assert "citizen.test@example.com" not in res.redacted_text
    assert "Rajesh Sharma" not in res.redacted_text
    assert "रमेश कुमार" not in res.redacted_text


def test_redaction_empty_and_clean_text() -> None:
    empty = redact_pii("")
    assert empty.total_redactions == 0
    assert empty.redacted_text == ""
    clean = redact_pii("Main water pipeline broken near school")
    assert clean.total_redactions == 0
    assert not contains_pii("No PII in this sentence")


def test_redaction_multiple_pii_types_in_one_message() -> None:
    text = "Mr. Amit Verma (9876543210, amit@example.com, 1234 5678 9012) House No 10, 462001"
    res = redact_pii(text)
    assert res.total_redactions >= 4
    assert "Amit Verma" not in res.redacted_text
    assert "9876543210" not in res.redacted_text
    assert "amit@example.com" not in res.redacted_text


def test_logging_filter_blocks_pii() -> None:
    filt = PIIRedactingFilter()
    record = logging.LogRecord(
        name="nidaan",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Citizen phone 9876543210 and email test@example.com",
        args=(),
        exc_info=None,
    )
    assert filt.filter(record) is True
    assert "9876543210" not in record.msg
    assert "test@example.com" not in record.msg
