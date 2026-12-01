"""Architecture, observability, DB rollback, and pure domain tests."""

from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.main import app
from core.boomerang import ActiveCaseSnapshot, compute_preclosure_boomerang_risk
from database import session as db_session
from services.upload_service import parse_uploaded_complaints, sanitize_csv_cell


def test_preclosure_boomerang_risk_pure_domain_logic() -> None:
    cases = [
        ActiveCaseSnapshot(
            issue_id="IC-CRIT",
            title="Repeated main line burst",
            department="Public Health Engineering",
            district="Bhopal",
            status="Open",
            complaint_count=10,
            boomerang_count=8,
            priority_score=85.0,
        ),
        ActiveCaseSnapshot(
            issue_id="IC-LOW",
            title="Verified minor streetlamp issue",
            department="Energy",
            district="Indore",
            status="In Progress",
            complaint_count=10,
            boomerang_count=0,
            priority_score=20.0,
        ),
    ]
    results = compute_preclosure_boomerang_risk(
        cases=cases,
        dept_avg_cis={"Public Health Engineering": 45.0, "Energy": 90.0},
        verified_issue_ids={"IC-LOW"},
    )
    assert len(results) == 2
    assert results[0]["issue_id"] == "IC-CRIT"
    assert results[0]["risk_tier"] == "Critical"
    assert float(results[0]["boomerang_risk_score"]) >= 70.0
    assert results[1]["issue_id"] == "IC-LOW"
    assert results[1]["risk_tier"] == "Low"


def test_get_db_rolls_back_on_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeSession:
        def __init__(self) -> None:
            self.rolled_back = False
            self.closed = False

        def rollback(self) -> None:
            self.rolled_back = True

        def close(self) -> None:
            self.closed = True

    fake = _FakeSession()
    monkeypatch.setattr(db_session, "SessionLocal", lambda: fake)
    gen = db_session.get_db()
    yielded = next(gen)
    assert yielded is fake
    with pytest.raises(RuntimeError, match="boom"):
        gen.throw(RuntimeError("boom"))
    assert fake.rolled_back is True
    assert fake.closed is True


def test_correlation_id_header_and_safe_sqlalchemy_error_handler(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with TestClient(app, raise_server_exceptions=False) as client:
        ok = client.get("/api/health", headers={"X-Request-ID": "trace-abc-123"})
        assert ok.status_code == 200
        assert ok.headers["X-Request-ID"] == "trace-abc-123"

        # Malformed request ID is replaced by a generated safe hex ID
        clean = client.get("/api/health", headers={"X-Request-ID": "bad id!!"})
        assert clean.status_code == 200
        assert clean.headers["X-Request-ID"] != "bad id!!"
        assert len(clean.headers["X-Request-ID"]) == 16

        # Simulated DB error returns safe JSON + request_id without stack trace
        def _boom(*_args: object, **_kwargs: object) -> object:
            raise SQLAlchemyError("sensitive internal SQL string")

        from database.models import District

        monkeypatch.setattr(District, "__table__", District.__table__, raising=False)
        # Trigger SQLAlchemyError via broken session query
        from sqlalchemy.orm import Session

        monkeypatch.setattr(Session, "query", _boom)
        err = client.get("/api/closure-integrity")
        assert err.status_code == 500
        body = err.json()
        assert body["detail"] == "A database error occurred."
        assert "sensitive internal SQL string" not in err.text
        assert body["request_id"] == err.headers["X-Request-ID"]


def test_upload_service_sanitizes_formulas_and_validates_formats() -> None:
    assert sanitize_csv_cell("  =CMD() ") == "'=CMD()"
    assert sanitize_csv_cell("+SUM(A1)") == "'+SUM(A1)"
    assert sanitize_csv_cell("Normal complaint text") == "Normal complaint text"

    rows = parse_uploaded_complaints(
        filename="sample.csv",
        raw=(
            "\ufeffcomplaint_id,text\n" 'C-1,"=HYPERLINK(""http://x"",""click"")"\n'
        ).encode(),
    )
    assert rows == [{"complaint_id": "C-1", "text": '\'=HYPERLINK("http://x","click")'}]

    with pytest.raises(HTTPException) as bad_utf8:
        parse_uploaded_complaints(filename="bad.csv", raw=b"\xff\xfe\x00")
    assert bad_utf8.value.status_code == 400

    with pytest.raises(HTTPException) as bad_xlsx:
        parse_uploaded_complaints(filename="bad.xlsx", raw=b"not-a-zip")
    assert bad_xlsx.value.status_code == 400
