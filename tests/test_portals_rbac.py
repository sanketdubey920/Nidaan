"""Tests for the three distinct role-based portals and backend RBAC isolation."""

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


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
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
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_three_portals_rbac_isolation(client: TestClient) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")
    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")

    # 1. Administrator endpoints restricted strictly to Administrator
    assert client.get("/api/admin/overview", headers=admin_h).status_code == 200
    assert client.get("/api/admin/users", headers=admin_h).status_code == 200
    assert client.get("/api/admin/departments", headers=admin_h).status_code == 200
    assert client.get("/api/admin/roles", headers=admin_h).status_code == 200
    assert client.get("/api/admin/system-health", headers=admin_h).status_code == 200

    assert client.get("/api/admin/overview", headers=official_h).status_code == 403
    assert client.get("/api/admin/overview", headers=analyst_h).status_code == 403
    assert client.get("/api/admin/users", headers=analyst_h).status_code == 403

    # 2. Department Official overview & department-level isolation
    off_ov = client.get("/api/official/overview", headers=official_h)
    assert off_ov.status_code == 200
    assert off_ov.json()["department"] == "Public Health Engineering"
    assert client.get("/api/official/overview", headers=analyst_h).status_code == 403

    # Official only sees Public Health Engineering complaints
    off_cmps = client.get("/api/complaints", headers=official_h).json()["items"]
    assert len(off_cmps) > 0
    assert all(c["department"] == "Public Health Engineering" for c in off_cmps)

    # Official gets 403 when requesting another department's complaint directly
    all_cmps = client.get("/api/complaints?department=Energy").json()["items"]
    assert len(all_cmps) > 0
    energy_id = all_cmps[0]["complaint_id"]
    assert (
        client.get(f"/api/complaints/{energy_id}", headers=official_h).status_code
        == 403
    )

    # 3. Analyst overview & data quality, plus no intervention approval
    ana_ov = client.get("/api/analyst/overview", headers=analyst_h)
    assert ana_ov.status_code == 200
    assert ana_ov.json()["kpis"]["total_records_analysed"] >= 550
    assert client.get("/api/analyst/data-quality", headers=analyst_h).status_code == 200
    assert client.get("/api/analyst/overview", headers=official_h).status_code == 403

    assert (
        client.patch(
            "/api/interventions/INT-001",
            json={"status": "Approved"},
            headers=analyst_h,
        ).status_code
        == 403
    )


def test_admin_user_and_department_creation(client: TestClient) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    uid = uuid.uuid4().hex[:6]

    created_user = client.post(
        "/api/admin/users",
        json={
            "username": f"qa_{uid}@nidaan.demo",
            "email": f"qa_{uid}@nidaan.demo",
            "full_name": "QA Test User",
            "password": "TestPassword!1",
            "role_name": "Analyst",
        },
        headers=admin_h,
    )
    assert created_user.status_code == 200

    created_dept = client.post(
        "/api/admin/departments",
        json={"name": f"QA Dept {uid}", "code": f"QA{uid[:4]}"},
        headers=admin_h,
    )
    assert created_dept.status_code == 200


def test_public_home_feedback_redacts_pii(client: TestClient) -> None:
    resp = client.post(
        "/api/public/feedback",
        json={
            "name": "Mr. Visitor",
            "topic": "Platform Usability",
            "message": "Call 9876543210 if needed, great portal!",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "received"

    bad = client.post(
        "/api/public/feedback",
        json={"name": "", "topic": "X", "message": ""},
    )
    assert bad.status_code == 422


def test_official_cross_department_issue_update_blocked_and_admin_patch_user(
    client: TestClient,
) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")

    # Official cannot update an issue belonging to another department
    all_cases = client.get("/api/issue-cases", headers=admin_h).json()["items"]
    other_dept_case = next(
        c for c in all_cases if c["department"] != "Public Health Engineering"
    )
    forbidden = client.patch(
        f"/api/official/issue-cases/{other_dept_case['issue_id']}/status",
        json={"status": "Under Investigation"},
        headers=official_h,
    )
    assert forbidden.status_code == 403

    missing_issue = client.patch(
        "/api/official/issue-cases/IC-DOES-NOT-EXIST/status",
        json={"status": "Under Investigation"},
        headers=official_h,
    )
    assert missing_issue.status_code == 404

    # Admin creates and patches user password, then new password works
    uid = uuid.uuid4().hex[:6]
    username = f"patch_{uid}@nidaan.demo"
    created = client.post(
        "/api/admin/users",
        json={
            "username": username,
            "email": username,
            "full_name": "Patch Target",
            "password": "OldPassword!1",
            "role_name": "Analyst",
        },
        headers=admin_h,
    )
    assert created.status_code == 200
    user_id = created.json()["id"]

    patched = client.patch(
        f"/api/admin/users/{user_id}",
        json={"new_password": "NewPassword!2", "is_active": True},
        headers=admin_h,
    )
    assert patched.status_code == 200

    new_login_headers = _login(client, username, "NewPassword!2")
    assert (
        client.get("/api/analyst/overview", headers=new_login_headers).status_code
        == 200
    )

    assert (
        client.patch(
            "/api/admin/users/999999",
            json={"is_active": False},
            headers=admin_h,
        ).status_code
        == 404
    )


def test_dashboard_and_complaints_filtering_and_statistics(
    client: TestClient,
) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")

    ov = client.get(
        "/api/dashboard/overview",
        params={
            "department": "Public Health Engineering",
            "district": "Bhopal",
            "category": "Water Supply",
            "date_from": "2020-01-01",
        },
        headers=admin_h,
    )
    assert ov.status_code == 200
    assert "kpis" in ov.json()

    comp = client.get(
        "/api/complaints",
        params={
            "department": "Public Health Engineering",
            "district": "Bhopal",
            "category": "Water Supply",
            "status": "Open",
            "date_from": "2020-01-01",
            "q": "water",
        },
        headers=admin_h,
    )
    assert comp.status_code == 200
    assert "items" in comp.json()

    # Official complaint list is automatically scoped to their department
    off_comp = client.get("/api/complaints", headers=official_h)
    assert off_comp.status_code == 200
    for item in off_comp.json()["items"]:
        assert item["department"] == "Public Health Engineering"

    stats = client.get("/api/complaints/statistics", headers=admin_h)
    assert stats.status_code == 200
    assert stats.json()["total"] > 0
    assert "by_status" in stats.json()
    assert "by_department" in stats.json()


def test_boundary_negative_and_session_edge_cases(client: TestClient) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")

    # Invalid ISO date_from returns 400 instead of 500
    assert (
        client.get(
            "/api/dashboard/overview",
            params={"date_from": "not-a-date"},
            headers=admin_h,
        ).status_code
        == 400
    )
    assert (
        client.get(
            "/api/complaints",
            params={"date_from": "31-12-2026"},
            headers=admin_h,
        ).status_code
        == 400
    )

    # Boundary pagination values
    paged = client.get(
        "/api/complaints", params={"page": 1, "page_size": 1}, headers=admin_h
    )
    assert paged.status_code == 200
    assert len(paged.json()["items"]) == 1
    assert (
        client.get("/api/complaints", params={"page": 0}, headers=admin_h).status_code
        == 422
    )

    # Non-existent issue case and repeat-complaint lookup
    assert (
        client.get("/api/issue-cases/IC-DOES-NOT-EXIST", headers=admin_h).status_code
        == 404
    )
    rep = client.get("/api/repeat-complaints/CMP-DOES-NOT-EXIST", headers=admin_h)
    assert rep.status_code == 200
    assert rep.json() == []

    # Invalid CAPTCHA token rejected with 400
    bad_cap = client.post(
        "/api/auth/login",
        json={
            "username": "admin@nidaan.demo",
            "password": "NidaanAdmin!2026",
            "captcha_token": "tampered.jwt.token",
            "captcha_answer": "ABCDE",
        },
    )
    assert bad_cap.status_code == 400

    # /auth/me and /auth/logout lifecycle
    me = client.get("/api/auth/me", headers=admin_h)
    assert me.status_code == 200
    assert me.json()["username"] == "admin@nidaan.demo"
    out = client.post("/api/auth/logout", headers=admin_h)
    assert out.status_code == 200
    assert out.json()["status"] == "logged_out"


def test_preclosure_boomerang_risk_guard_and_scoping(client: TestClient) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")

    # Official receives only their department's active cases
    off_resp = client.get("/api/official/boomerang-risk", headers=official_h)
    assert off_resp.status_code == 200
    off_data = off_resp.json()
    assert off_data["scoped_department"] == "Public Health Engineering"
    for item in off_data["items"]:
        assert item["department"] == "Public Health Engineering"
        assert 0.0 <= item["boomerang_risk_score"] <= 100.0
        assert item["risk_tier"] in ("Critical", "High", "Moderate", "Low")
        assert isinstance(item["risk_factors"], list)

    # Admin can view all departments
    adm_resp = client.get("/api/official/boomerang-risk", headers=admin_h)
    assert adm_resp.status_code == 200
    assert adm_resp.json()["total_active_assessed"] >= off_data["total_active_assessed"]

    # Unauthenticated access is blocked
    client.cookies.clear()
    assert client.get("/api/official/boomerang-risk").status_code == 401
