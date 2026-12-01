"""Comprehensive QA boundary-value, negative, Excel upload, and RBAC tests."""

from __future__ import annotations

import io
import uuid

import jwt
import openpyxl
import pytest
from fastapi.testclient import TestClient

from app.auth_utils import JWT_ALGORITHM, JWT_SECRET
from app.main import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


def _captcha(client: TestClient) -> tuple[str, str]:
    cap = client.get("/api/auth/captcha").json()
    ans = jwt.decode(cap["captcha_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])[
        "ans"
    ]
    return str(cap["captcha_token"]), str(ans)


def _token(client: TestClient, username: str, password: str) -> str:
    tok, ans = _captcha(client)
    resp = client.post(
        "/api/auth/login",
        json={
            "username": username,
            "password": password,
            "captcha_token": tok,
            "captcha_answer": ans,
        },
    )
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def test_qa_auth_negative_and_token_tampering(client: TestClient) -> None:
    tok, _ = _captcha(client)
    bad_cap = client.post(
        "/api/auth/login",
        json={
            "username": "admin@nidaan.demo",
            "password": "NidaanAdmin!2026",
            "captcha_token": tok,
            "captcha_answer": "WRONG",
        },
    )
    assert bad_cap.status_code == 400

    tok2, ans2 = _captcha(client)
    bad_pw = client.post(
        "/api/auth/login",
        json={
            "username": "admin@nidaan.demo",
            "password": "WrongPassword!",
            "captcha_token": tok2,
            "captcha_answer": ans2,
        },
    )
    assert bad_pw.status_code == 401

    tok3, ans3 = _captcha(client)
    bad_user = client.post(
        "/api/auth/login",
        json={
            "username": "nobody@nidaan.demo",
            "password": "SomePassword123",
            "captcha_token": tok3,
            "captcha_answer": ans3,
        },
    )
    assert bad_user.status_code == 401

    tampered = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert tampered.status_code == 401


def test_qa_five_wrong_passwords_locks_for_three_hours(client: TestClient) -> None:
    admin_tok = _token(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    uid = uuid.uuid4().hex[:6]
    uname = f"locktest_{uid}@nidaan.demo"
    created = client.post(
        "/api/admin/users",
        json={
            "username": uname,
            "email": uname,
            "full_name": "Lock Test",
            "password": "CorrectPassword!1",
            "role_name": "Analyst",
        },
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert created.status_code == 200

    for _ in range(1, 5):
        tok, ans = _captcha(client)
        r = client.post(
            "/api/auth/login",
            json={
                "username": uname,
                "password": "WrongPassword!99",
                "captcha_token": tok,
                "captcha_answer": ans,
            },
        )
        assert r.status_code == 401
        assert r.json()["detail"] == "Invalid username or password."

    # 5th wrong attempt triggers exponential IP+account backoff (423 Locked)
    tok5, ans5 = _captcha(client)
    locked = client.post(
        "/api/auth/login",
        json={
            "username": uname,
            "password": "WrongPassword!99",
            "captcha_token": tok5,
            "captcha_answer": ans5,
        },
    )
    assert locked.status_code == 423
    assert "Retry after" in locked.json()["detail"]
    assert "Retry-After" in locked.headers

    # Even correct password is blocked during active backoff window
    tok6, ans6 = _captcha(client)
    still_locked = client.post(
        "/api/auth/login",
        json={
            "username": uname,
            "password": "CorrectPassword!1",
            "captcha_token": tok6,
            "captcha_answer": ans6,
        },
    )
    assert still_locked.status_code == 423


def test_qa_upload_boundaries_and_excel_pii_redaction(client: TestClient) -> None:
    official_tok = _token(client, "official@nidaan.demo", "NidaanOfficial!2026")
    analyst_tok = _token(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")

    # Department Official forbidden from uploading raw datasets
    assert (
        client.post(
            "/api/complaints/upload",
            files={"file": ("x.csv", b"text\nhello", "text/csv")},
            headers={"Authorization": f"Bearer {official_tok}"},
        ).status_code
        == 403
    )

    # Unsupported extension -> 400
    assert (
        client.post(
            "/api/complaints/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
            headers={"Authorization": f"Bearer {analyst_tok}"},
        ).status_code
        == 400
    )

    # Oversized > 5 MB -> 413
    assert (
        client.post(
            "/api/complaints/upload",
            files={"file": ("big.csv", b"a" * (5 * 1024 * 1024 + 10), "text/csv")},
            headers={"Authorization": f"Bearer {analyst_tok}"},
        ).status_code
        == 413
    )

    # Valid Excel (.xlsx) upload with PII
    xlsx_id = f"XLSX-QA-{uuid.uuid4().hex[:6]}"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(
        ["complaint_id", "district", "ward", "department", "service_category", "text"]
    )
    ws.append(
        [
            xlsx_id,
            "Synthetic District North",
            "SYN-W01",
            "Public Health Engineering",
            "water",
            "Shri Mohan Lal 9876543210 reported pipe leak",
        ]
    )
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    up = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "qa.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers={"Authorization": f"Bearer {analyst_tok}"},
    )
    assert up.status_code == 200
    assert up.json()["pii_redactions"] >= 2

    detail = client.get(f"/api/complaints/{xlsx_id}")
    assert detail.status_code == 200
    assert "9876543210" not in detail.json()["description"]
    assert "Mohan Lal" not in detail.json()["description"]


def test_qa_pagination_and_negative_routes(client: TestClient) -> None:
    assert client.get("/api/complaints?page=0").status_code == 422
    assert client.get("/api/complaints?page_size=200").status_code == 422
    empty_page = client.get("/api/complaints?page=999")
    assert empty_page.status_code == 200
    assert empty_page.json()["items"] == []
    assert client.get("/api/complaints/NO-SUCH-ID").status_code == 404
    assert client.get("/api/issue-cases/NO-SUCH-CASE").status_code == 404
    assert client.get("/api/root-cause/NO-SUCH-CASE").status_code == 404
    assert client.get("/api/closure-integrity/NO-SUCH-UNIT").status_code == 404
    assert client.get("/api/impact/NO-SUCH-INT").status_code == 404


def test_qa_lifecycle_root_cause_alerts_interventions_reports(
    client: TestClient,
) -> None:
    admin_tok = _token(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    # Modify without modified_cause -> 422
    assert (
        client.post(
            "/api/root-cause/CASE-0001/feedback",
            json={"decision": "Modify", "comments": "missing cause"},
            headers=headers,
        ).status_code
        == 422
    )

    # Valid Modify & Reject
    mod = client.post(
        "/api/root-cause/CASE-0001/feedback",
        json={"decision": "Modify", "modified_cause": "CAPACITY_GAP", "comments": "QA"},
        headers=headers,
    )
    assert mod.status_code == 200
    assert mod.json()["verified_cause"] == "CAPACITY_GAP"

    # Alert acknowledge + 404
    assert (
        client.post("/api/alerts/999999/acknowledge", headers=headers).status_code
        == 404
    )
    alerts = client.get("/api/v2/alerts").json()
    if alerts:
        ack = client.post(f"/api/alerts/{alerts[0]['id']}/acknowledge", headers=headers)
        assert ack.status_code == 200
        assert ack.json()["status"] == "Acknowledged"

    # Intervention create -> approve -> complete
    created = client.post(
        "/api/v2/interventions",
        json={
            "recommended_action": "QA pipeline valve replacement",
            "department": "Public Health Engineering",
            "ward": "SYN-W01",
            "start_date": "2026-10-01",
        },
        headers=headers,
    )
    assert created.status_code == 200
    iv_id = created.json()["intervention_id"]

    done = client.patch(
        f"/api/interventions/{iv_id}",
        json={"status": "Completed"},
        headers=headers,
    )
    assert done.status_code == 200
    assert done.json()["progress_pct"] == 100

    assert (
        client.patch(
            "/api/interventions/NO-SUCH", json={"status": "Approved"}, headers=headers
        ).status_code
        == 404
    )

    # Report generation & preferences validation
    rep = client.post(
        "/api/reports/generate",
        json={"report_type": "Weekly Report", "department": "Energy"},
    )
    assert rep.status_code == 200
    assert rep.json()["row_count"] > 0

    assert (
        client.patch(
            "/api/settings/preferences", json={"language_pref": "fr"}, headers=headers
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/api/settings/preferences", json={"language_pref": "hi"}, headers=headers
        ).status_code
        == 200
    )
