"""Integration tests for JWT auth, RBAC, DB persistence, CSV upload, and enterprise APIs."""

from __future__ import annotations

import uuid

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth_utils import JWT_ALGORITHM, JWT_SECRET
from app.main import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    cap = client.get("/api/auth/captcha").json()
    ans = jwt.decode(cap["captcha_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])[
        "ans"
    ]
    resp = client.post(
        "/api/auth/login",
        json={
            "username": username,
            "password": password,
            "captcha_token": cap["captcha_token"],
            "captcha_answer": ans,
        },
    )
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def test_auth_and_rbac_enforcement(client: TestClient) -> None:
    # Unauthenticated protected route fails with 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/settings/users").status_code == 401

    analyst_tok = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")
    admin_tok = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")

    # Analyst cannot access Admin-only users list or verify root cause
    assert (
        client.get(
            "/api/settings/users", headers={"Authorization": f"Bearer {analyst_tok}"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/root-cause/CASE-0001/feedback",
            json={"decision": "Accept", "comments": "test"},
            headers={"Authorization": f"Bearer {analyst_tok}"},
        ).status_code
        == 403
    )

    # Admin succeeds
    users_resp = client.get(
        "/api/settings/users", headers={"Authorization": f"Bearer {admin_tok}"}
    )
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 3


def test_enterprise_endpoints_and_csv_upload(client: TestClient) -> None:
    official_tok = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")
    headers = {"Authorization": f"Bearer {official_tok}"}

    client.cookies.clear()
    ov = client.get("/api/dashboard/overview")
    assert ov.status_code == 200
    assert ov.json()["kpis"]["total_complaints"] >= 550

    assert client.get("/api/complaints").status_code == 200
    assert client.get("/api/complaints/CMP-00001").status_code == 200
    assert client.get("/api/issue-cases").status_code == 200
    assert client.get("/api/root-cause").status_code == 200
    assert client.get("/api/repeat-complaints").status_code == 200
    assert client.get("/api/closure-integrity").status_code == 200
    assert client.get("/api/geographic/districts").status_code == 200
    assert client.get("/api/geographic/hotspots").status_code == 200
    assert client.get("/api/v2/alerts").status_code == 200
    assert client.get("/api/v2/interventions").status_code == 200
    assert client.get("/api/impact").status_code == 200
    assert client.get("/api/reports").status_code == 200
    assert client.get("/api/audit-logs").status_code == 200

    # Cross-department root cause feedback blocked (403) for Department Official
    assert (
        client.post(
            "/api/root-cause/CASE-0001/feedback",
            json={"decision": "Accept", "comments": "Cross-dept should fail"},
            headers=headers,
        ).status_code
        == 403
    )

    # Own-department root cause feedback succeeds (200)
    rc_list = client.get("/api/root-cause", headers=headers).json()
    own_issue_id = rc_list[0]["issue_id"]
    fb = client.post(
        f"/api/root-cause/{own_issue_id}/feedback",
        json={"decision": "Accept", "comments": "Verified in ward"},
        headers=headers,
    )
    assert fb.status_code == 200
    assert fb.json()["verification_status"] == "Verified Finding"

    # CSV upload with PII redaction (Analyst or Administrator)
    analyst_tok = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")
    uid = uuid.uuid4().hex[:6]
    csv_bytes = (
        b"complaint_id,district,ward,department,service_category,text\n"
        + f"UPL-TEST-{uid},Synthetic District North,SYN-W01,Public Health Engineering,water,"
        f"Mr. Test User 9876543210 reported broken pipeline\n".encode()
    )
    upl = client.post(
        "/api/complaints/upload",
        files={"file": ("batch.csv", csv_bytes, "text/csv")},
        headers={"Authorization": f"Bearer {analyst_tok}"},
    )
    assert upl.status_code == 200
    assert upl.json()["pii_redactions"] >= 2
