"""Targeted security hardening, RBAC IDOR, upload, and CSP tests."""

from __future__ import annotations

import io
import uuid
import zipfile
from types import SimpleNamespace

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import config
from app.auth_utils import JWT_ALGORITHM, JWT_SECRET
from app.main import app
from app.security import PostRateLimiter
from database.models import AlertModel, InterventionModel
from database.session import SessionLocal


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


def test_captcha_is_single_use_and_cannot_act_as_bearer_token(
    client: TestClient,
) -> None:
    cap = client.get("/api/auth/captcha")
    assert cap.headers.get("Cache-Control") == "no-store"
    cap_data = cap.json()
    ans = jwt.decode(cap_data["captcha_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])[
        "ans"
    ]

    # Captcha token rejected as API Bearer access token
    as_bearer = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {cap_data['captcha_token']}"},
    )
    assert as_bearer.status_code == 401

    # First login succeeds and consumes captcha jti
    first = client.post(
        "/api/auth/login",
        json={
            "username": "analyst@nidaan.demo",
            "password": "NidaanAnalyst!2026",
            "captcha_token": cap_data["captcha_token"],
            "captcha_answer": ans,
        },
    )
    assert first.status_code == 200

    # Replaying the exact same captcha token is blocked
    replay = client.post(
        "/api/auth/login",
        json={
            "username": "analyst@nidaan.demo",
            "password": "NidaanAnalyst!2026",
            "captcha_token": cap_data["captcha_token"],
            "captcha_answer": ans,
        },
    )
    assert replay.status_code == 400


def test_strict_security_headers_and_csp_no_unsafe_inline_scripts(
    client: TestClient,
) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    csp = resp.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp
    assert "script-src 'self' 'unsafe-inline'" not in csp
    assert "object-src 'none'" in csp
    assert resp.headers["Permissions-Policy"] == (
        "geolocation=(), microphone=(), camera=()"
    )
    assert resp.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert resp.headers["Cross-Origin-Resource-Policy"] == "same-origin"
    assert '<script src="/static/app.js"' in resp.text
    assert "<script>" not in resp.text

    # External script is served cleanly
    js = client.get("/static/app.js")
    assert js.status_code == 200
    assert "intake-check-btn" in js.text


def test_production_secret_validation_fails_fast(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "ENV_NAME", "production")
    with pytest.raises(RuntimeError, match="NIDAAN_JWT_SECRET"):
        config.validate_production_secrets()


def test_post_rate_limiter_enforces_limit_and_prunes_stale() -> None:
    limiter = PostRateLimiter(max_per_minute=2)
    req = SimpleNamespace(client=SimpleNamespace(host="198.51.100.10"))
    limiter.check(req)  # type: ignore[arg-type]
    limiter.check(req)  # type: ignore[arg-type]
    with pytest.raises(HTTPException) as exc:
        limiter.check(req)  # type: ignore[arg-type]
    assert exc.value.status_code == 429

    # Verify stale client cleanup keeps memory bounded
    limiter._hits["192.0.2.1"].append(0.0)
    limiter._prune_stale_clients(120.0)
    assert "192.0.2.1" not in limiter._hits


def test_upload_formula_sanitization_bad_encoding_and_zip_bomb(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")

    # Non-UTF-8 bytes in .csv rejected cleanly with 400
    bad_csv = client.post(
        "/api/complaints/upload",
        files={"file": ("bad.csv", b"\xff\xfe\x00\x80invalid", "text/csv")},
        headers=analyst_h,
    )
    assert bad_csv.status_code == 400

    # Corrupted .xlsx archive rejected cleanly with 400
    bad_xlsx = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "corrupt.xlsx",
                b"not-a-zip-archive",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers=analyst_h,
    )
    assert bad_xlsx.status_code == 400

    # Simulated .xlsx decompression bomb rejected with 413
    bomb_buf = io.BytesIO()
    with zipfile.ZipFile(bomb_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/workbook.xml", "A" * 50000)
    monkeypatch.setattr("api.routes_complaints.MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES", 1024)
    bomb_resp = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "bomb.xlsx",
                bomb_buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers=analyst_h,
    )
    assert bomb_resp.status_code == 413

    # Formula injection payloads are neutralized cleanly
    uid = uuid.uuid4().hex[:6]
    cid = f"FMLA-{uid}"
    csv_payload = (
        "complaint_id,district,ward,department,service_category,text\n"
        f"{cid},Bhopal,SYN-W01,Public Health Engineering,water,=CMD|' /C calc'!A0\n"
    ).encode()
    ok_resp = client.post(
        "/api/complaints/upload",
        files={"file": ("formula.csv", csv_payload, "text/csv")},
        headers=analyst_h,
    )
    assert ok_resp.status_code == 200
    detail = client.get(f"/api/complaints/{cid}", headers=analyst_h)
    assert detail.status_code == 200
    assert detail.json()["description"].startswith("'=")


def test_cross_department_idor_isolation_and_audit_privacy(
    client: TestClient,
) -> None:
    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")

    # Cross-department alert acknowledge & intervention mutations are blocked (403)
    with SessionLocal() as db:
        other_alert = (
            db.query(AlertModel)
            .filter(AlertModel.department != "Public Health Engineering")
            .first()
        )
        other_iv = (
            db.query(InterventionModel)
            .filter(InterventionModel.department != "Public Health Engineering")
            .first()
        )

    if other_alert is not None:
        assert (
            client.post(
                f"/api/alerts/{other_alert.id}/acknowledge", headers=official_h
            ).status_code
            == 403
        )

    if other_iv is not None:
        assert (
            client.patch(
                f"/api/interventions/{other_iv.intervention_id}",
                json={"status": "Approved"},
                headers=official_h,
            ).status_code
            == 403
        )

    assert (
        client.post(
            "/api/v2/interventions",
            json={
                "recommended_action": "Repair feeder cable in other dept",
                "department": "Energy",
                "ward": "SYN-W02",
                "start_date": "2026-10-01",
            },
            headers=official_h,
        ).status_code
        == 403
    )

    assert (
        client.get("/api/issue-cases/CASE-0001", headers=official_h).status_code == 403
    )

    # Audit log masks actor identities when unauthenticated, reveals to Admin
    client.cookies.clear()
    anon_logs = client.get("/api/audit-logs").json()
    assert anon_logs and all(
        row["actor"] == "Authorized Staff" for row in anon_logs[:5]
    )
    admin_logs = client.get("/api/audit-logs", headers=admin_h).json()
    assert any(row["actor"] != "Authorized Staff" for row in admin_logs)


def test_jwt_revocation_on_logout_and_refresh(client: TestClient) -> None:
    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")
    assert client.get("/api/auth/me", headers=analyst_h).status_code == 200

    # Refresh rotates the JWT and revokes the superseded token
    refreshed = client.post("/api/auth/refresh", headers=analyst_h)
    assert refreshed.status_code == 200
    rotated_h = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
    assert client.get("/api/auth/me", headers=analyst_h).status_code == 401
    assert client.get("/api/auth/me", headers=rotated_h).status_code == 200

    # Logout immediately revokes the rotated JWT
    out = client.post("/api/auth/logout", headers=rotated_h)
    assert out.status_code == 200
    assert client.get("/api/auth/me", headers=rotated_h).status_code == 401
    assert client.get("/api/analyst/overview", headers=rotated_h).status_code == 401


def test_change_password_and_permissions_matrix(client: TestClient) -> None:
    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")
    perms_resp = client.get("/api/auth/permissions", headers=analyst_h)
    assert perms_resp.status_code == 200
    perms_data = perms_resp.json()
    assert perms_data["role"] == "Analyst"
    assert "complaints:upload" in perms_data["permissions"]
    assert "users:manage" not in perms_data["permissions"]

    # Weak new password fails validation (422)
    weak = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "NidaanAnalyst!2026",
            "new_password": "weak",
        },
        headers=analyst_h,
    )
    assert weak.status_code == 422

    # Incorrect current password fails (401)
    wrong_cur = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "WrongPassword!999",
            "new_password": "NidaanAnalyst!2027",
        },
        headers=analyst_h,
    )
    assert wrong_cur.status_code == 401

    # Valid rotation updates hash, revokes prior token, and lets caller re-authenticate
    ok = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "NidaanAnalyst!2026",
            "new_password": "NidaanAnalyst!2027",
        },
        headers=analyst_h,
    )
    assert ok.status_code == 200
    new_h = {"Authorization": f"Bearer {ok.json()['access_token']}"}
    assert client.get("/api/auth/me", headers=analyst_h).status_code == 401
    assert client.get("/api/auth/me", headers=new_h).status_code == 200

    # Restore original demo password so subsequent runs remain deterministic
    try:
        re_auth = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2027")
        assert client.get("/api/auth/me", headers=re_auth).status_code == 200
    finally:
        restore = client.post(
            "/api/auth/change-password",
            json={
                "current_password": "NidaanAnalyst!2027",
                "new_password": "NidaanAnalyst!2026",
            },
            headers=new_h,
        )
        assert restore.status_code == 200


def test_cross_department_query_isolation_on_overview_and_alerts(
    client: TestClient,
) -> None:
    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")
    assert (
        client.get(
            "/api/dashboard/overview?department=Energy", headers=official_h
        ).status_code
        == 403
    )
    assert (
        client.get("/api/complaints?department=Energy", headers=official_h).status_code
        == 403
    )
    assert (
        client.post(
            "/api/reports/generate",
            json={"report_type": "Weekly Report", "department": "Energy"},
            headers=official_h,
        ).status_code
        == 403
    )
    alerts = client.get("/api/v2/alerts", headers=official_h).json()
    assert all(a["department"] == "Public Health Engineering" for a in alerts)


def test_admin_self_lockout_weak_password_and_session_revocation(
    client: TestClient,
) -> None:
    admin_h = _login(client, "admin@nidaan.demo", "NidaanAdmin!2026")
    me_id = client.get("/api/auth/me", headers=admin_h).json()["id"]

    # Self-deactivation and self-demotion must be rejected (400)
    assert (
        client.patch(
            f"/api/admin/users/{me_id}",
            json={"is_active": False},
            headers=admin_h,
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/admin/users/{me_id}",
            json={"role_name": "Analyst"},
            headers=admin_h,
        ).status_code
        == 400
    )

    # Creating user with weak password (no digit/uppercase) is rejected (422)
    uid = uuid.uuid4().hex[:6]
    weak_create = client.post(
        "/api/admin/users",
        json={
            "username": f"weak_{uid}@nidaan.demo",
            "email": f"weak_{uid}@nidaan.demo",
            "full_name": "Weak Pass",
            "password": "lowercaseonly",
            "role_name": "Analyst",
        },
        headers=admin_h,
    )
    assert weak_create.status_code == 422

    # Create valid user, obtain token, reset password -> prior token immediately revoked
    uname = f"rev_{uid}@nidaan.demo"
    created = client.post(
        "/api/admin/users",
        json={
            "username": uname,
            "email": uname,
            "full_name": "Revoke Target",
            "password": "InitPassword!1",
            "role_name": "Analyst",
        },
        headers=admin_h,
    )
    assert created.status_code == 200
    target_id = created.json()["id"]
    target_h = _login(client, uname, "InitPassword!1")
    assert client.get("/api/auth/me", headers=target_h).status_code == 200

    # Role change immediately revokes previously minted JWTs via session generation bump
    re_role = client.patch(
        f"/api/admin/users/{target_id}",
        json={"role_name": "Department Official", "department": "Energy"},
        headers=admin_h,
    )
    assert re_role.status_code == 200
    assert client.get("/api/auth/me", headers=target_h).status_code == 401


def test_hsts_header_bounded_upload_and_sql_aggregations(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    sec_resp = client.get("/api/health")
    assert sec_resp.status_code == 200
    assert (
        sec_resp.headers.get("Strict-Transport-Security")
        == "max-age=31536000; includeSubDomains"
    )

    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")
    monkeypatch.setattr("api.routes_complaints.MAX_UPLOAD_BYTES", 128)
    big_csv = b"complaint_id,text\n" + (b"X-1,Water supply failure in ward\n" * 10)
    oversized = client.post(
        "/api/complaints/upload",
        files={"file": ("big.csv", io.BytesIO(big_csv), "text/csv")},
        headers=analyst_h,
    )
    assert oversized.status_code == 413

    official_h = _login(client, "official@nidaan.demo", "NidaanOfficial!2026")
    stats = client.get("/api/complaints/statistics", headers=official_h)
    assert stats.status_code == 200
    assert list(stats.json()["by_department"].keys()) == ["Public Health Engineering"]

    assert (
        client.get(
            "/api/geographic/districts?department=Energy", headers=official_h
        ).status_code
        == 403
    )
    geo = client.get("/api/geographic/districts", headers=official_h)
    assert geo.status_code == 200
    assert any(row["complaint_count"] > 0 for row in geo.json())


def test_trusted_host_json_body_limit_and_production_docs(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Host-header spoofing rejected by TrustedHostMiddleware
    bad_host = client.get("/api/health", headers={"Host": "evil.attacker.example"})
    assert bad_host.status_code == 400

    # Non-upload JSON POST > MAX_JSON_BODY_BYTES is rejected cleanly with 413
    monkeypatch.setattr("app.security.MAX_JSON_BODY_BYTES", 256)
    huge_json = client.post(
        "/api/public/feedback",
        json={"name": "Tester", "topic": "Security", "message": "A" * 512},
    )
    assert huge_json.status_code == 413

    # Production factory hides interactive OpenAPI / docs routes
    import app.main as app_main

    monkeypatch.setattr(app_main, "ENV_NAME", "production")
    prod_app = app_main.create_app()
    assert prod_app.docs_url is None
    assert prod_app.redoc_url is None
    assert prod_app.openapi_url is None


def test_upload_path_traversal_zip_slip_magic_bytes_and_like_escape(
    client: TestClient,
) -> None:
    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")

    # Path traversal filename blocked (400)
    trav = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "../../etc/passwd.csv",
                io.BytesIO(b"complaint_id,text\nA,Valid\n"),
                "text/csv",
            )
        },
        headers=analyst_h,
    )
    assert trav.status_code == 400

    # NUL bytes disguised as CSV blocked (400)
    nul_csv = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "binary.csv",
                io.BytesIO(b"complaint_id,text\nA,\x00MZ"),
                "text/csv",
            )
        },
        headers=analyst_h,
    )
    assert nul_csv.status_code == 400

    # Arbitrary non-OOXML ZIP renamed to .xlsx blocked (400)
    non_ooxml = io.BytesIO()
    with zipfile.ZipFile(non_ooxml, "w") as zf:
        zf.writestr("payload.txt", "hello")
    bad_xlsx = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "fake.xlsx",
                non_ooxml.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers=analyst_h,
    )
    assert bad_xlsx.status_code == 400

    # Zip-Slip archive path blocked (400)
    zip_slip = io.BytesIO()
    with zipfile.ZipFile(zip_slip, "w") as zf:
        zf.writestr("../../pwned.xml", "bad")
    slip_resp = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "slip.xlsx",
                zip_slip.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers=analyst_h,
    )
    assert slip_resp.status_code == 400

    # SQL LIKE wildcard '%' matches literally instead of dumping the whole table
    wild = client.get("/api/complaints?q=%25", headers=analyst_h)
    assert wild.status_code == 200
    assert wild.json()["total"] == 0


def test_jwt_issuer_audience_and_extended_pii_redaction(client: TestClient) -> None:
    from core.redaction import redact_pii

    forged = jwt.encode(
        {"sub": "admin@nidaan.demo", "typ": "access", "iss": "wrong", "aud": "wrong"},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {forged}"}
        ).status_code
        == 401
    )

    sample = (
        "Applicant PAN ABCDE1234F pasted token "
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.signatureVal123 and CMP-00001."
    )
    res = redact_pii(sample)
    assert "[REDACTED_ID]" in res.redacted_text
    assert "[REDACTED_TOKEN]" in res.redacted_text
    assert "ABCDE1234F" not in res.redacted_text
    assert "CMP-00001" in res.redacted_text


def test_phase2_bcrypt_72byte_limit_mime_guard_csp_no_unsafe_inline_and_cookies(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Security headers: strict CSP without unsafe-inline, HSTS, no X-XSS-Protection
    home = client.get("/")
    csp = home.headers["Content-Security-Policy"]
    assert "'unsafe-inline'" not in csp
    assert "Strict-Transport-Security" in home.headers
    assert "X-XSS-Protection" not in home.headers

    # Production config guard rejects 'change-me' placeholder even if >= 32 chars
    monkeypatch.setattr(config, "ENV_NAME", "production")
    monkeypatch.setenv("NIDAAN_JWT_SECRET", "change-me-" + "a" * 32)
    with pytest.raises(RuntimeError, match="NIDAAN_JWT_SECRET"):
        config.validate_production_secrets()

    # Over-72-byte password returns clean 422 instead of bcrypt 500
    cap = client.get("/api/auth/captcha").json()
    ans = jwt.decode(cap["captcha_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])[
        "ans"
    ]
    too_long = client.post(
        "/api/auth/login",
        json={
            "username": "analyst@nidaan.demo",
            "password": "A" * 80,
            "captcha_token": cap["captcha_token"],
            "captcha_answer": ans,
        },
    )
    assert too_long.status_code == 422

    # Upload rejects disallowed HTML MIME disguised as .csv
    analyst_h = _login(client, "analyst@nidaan.demo", "NidaanAnalyst!2026")
    bad_mime = client.post(
        "/api/complaints/upload",
        files={
            "file": (
                "xss.csv",
                io.BytesIO(b"complaint_id,text\nA,Valid\n"),
                "text/html",
            )
        },
        headers=analyst_h,
    )
    assert bad_mime.status_code == 400

    # Cookie-based httpOnly session works on /api/auth/me and clears on /api/auth/logout
    cap2 = client.get("/api/auth/captcha").json()
    ans2 = jwt.decode(cap2["captcha_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])[
        "ans"
    ]
    login_resp = client.post(
        "/api/auth/login",
        json={
            "username": "analyst@nidaan.demo",
            "password": "NidaanAnalyst!2026",
            "captcha_token": cap2["captcha_token"],
            "captcha_answer": ans2,
        },
    )
    assert login_resp.status_code == 200
    assert "nidaan_session" in login_resp.cookies
    assert client.get("/api/auth/me").status_code == 200
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
