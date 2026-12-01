"""Targeted Phase 4 tests closing branch, script, seed, engine, and JWT failure paths."""

from __future__ import annotations

import base64
import io
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import config
from app.auth_utils import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_ISSUER,
    JWT_SECRET,
    require_permissions,
)
from app.engine import EngineLoadError, build_engine_state
from app.main import app
from core.causes import CauseClassifier, load_playbook
from core.features import TfidfConceptBackend, cosine_similarity_pair
from database.models import Base, Complaint, IssueCaseModel, User
from database.seed import seed_database
from scripts import evaluate, generate_data, smoke
from services.upload_service import parse_csv_bytes, parse_xlsx_bytes


def test_expired_jwt_and_require_permissions_dependency() -> None:
    past = datetime.now(UTC) - timedelta(minutes=10)
    expired_tok = jwt.encode(
        {
            "sub": "admin@nidaan.demo",
            "role": "Administrator",
            "typ": "access",
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "jti": "expired-jti-1",
            "sgen": 0,
            "iat": past - timedelta(minutes=60),
            "exp": past,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    with TestClient(app) as client:
        assert (
            client.get(
                "/api/auth/me", headers={"Authorization": f"Bearer {expired_tok}"}
            ).status_code
            == 401
        )
        assert client.get("/cases/CASE-0001?lang=en").status_code == 200
        assert client.get("/cases/NON-EXISTENT-999?lang=en").status_code == 404

    checker = require_permissions("users:manage")
    fake_analyst = User(
        username="a", email="a@x", full_name="A", password_hash="x", role_id=3
    )
    with pytest.raises(HTTPException) as exc:
        checker(user=fake_analyst)
    assert exc.value.status_code == 403


def test_engine_load_error_and_ml_edge_cases(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.engine as engine_mod

    monkeypatch.setattr(engine_mod, "LABELED_120_PATH", Path("does-not-exist.csv"))
    with pytest.raises(EngineLoadError, match="Failed to load NIDAAN ML engine state"):
        build_engine_state()

    backend = TfidfConceptBackend()
    with pytest.raises(RuntimeError, match="fitted"):
        backend.transform(["water leakage"])
    empty_fit = backend.fit_transform([])
    assert empty_fit.shape == (0, 1)
    assert backend.transform([]).shape == (0, 1)
    assert cosine_similarity_pair(empty_fit[0:0], empty_fit[0:0]) == 0.0
    assert load_playbook(Path("nonexistent_playbook.yaml")) == {}

    clf = CauseClassifier()
    clf.fit(["single item"], ["ASSET_FAILURE"])
    assert not clf._is_trained
    clf.fit_from_csv(Path("nonexistent_labeled.csv"))


def test_seed_database_fresh_in_memory_and_idempotent() -> None:
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    state = build_engine_state()

    with session_factory() as db:
        seed_database(db, state)
        count_users = db.query(User).count()
        count_complaints = db.query(Complaint).count()
        count_cases = db.query(IssueCaseModel).count()
        assert count_users >= 3
        assert count_complaints >= 500
        assert count_cases >= 5

        # Re-running seed_database is cleanly idempotent
        seed_database(db, state)
        assert db.query(User).count() == count_users


def test_scripts_generate_data_evaluate_and_smoke(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wards_p, comp_p, int_p = generate_data.generate_all(output_dir=tmp_path)
    assert wards_p.exists() and comp_p.exists() and int_p.exists()

    evaluate.main()

    # Smoke script test against in-process FastAPI TestClient via mocked opener
    with TestClient(app) as client:

        class _MockHTTPResponse:
            def __init__(self, status: int, body: bytes) -> None:
                self.status = status
                self._body = body

            def read(self) -> bytes:
                return self._body

            def __enter__(self) -> _MockHTTPResponse:
                return self

            def __exit__(self, *_args: object) -> None:
                return None

        class _MockOpener:
            def open(self, req: Any, timeout: int = 10) -> _MockHTTPResponse:
                path = "/" + req.full_url.split("/", 3)[-1]
                hdrs = dict(req.header_items())
                if req.get_method() == "POST":
                    res = client.post(path, data=req.data, headers=hdrs)
                else:
                    res = client.get(path, headers=hdrs)
                return _MockHTTPResponse(res.status_code, res.content)

        monkeypatch.setattr(
            smoke.urllib.request, "build_opener", lambda *_: _MockOpener()
        )
        monkeypatch.setattr(
            smoke.sys if hasattr(smoke, "sys") else smoke,
            "run_smoke",
            smoke.run_smoke,
        )
        assert smoke.main(["--base-url", "http://testserver"]) == 0

    b64_bad = "data:image/svg+xml;base64," + base64.b64encode(b"<svg/>").decode()
    with pytest.raises(RuntimeError, match="CAPTCHA"):
        smoke._solve_svg_captcha(b64_bad)


def test_upload_extra_limits_and_analytics_endpoints() -> None:
    too_many_cols = ",".join(f"c{i}" for i in range(55)) + "\n" + ",".join(["x"] * 55)
    with pytest.raises(HTTPException) as col_exc:
        parse_csv_bytes(too_many_cols.encode())
    assert col_exc.value.status_code == 400

    many_members = io.BytesIO()
    with zipfile.ZipFile(many_members, "w") as zf:
        for i in range(config.MAX_UPLOAD_ZIP_MEMBERS + 5):
            zf.writestr(f"xl/entry_{i}.xml", "x")
    with pytest.raises(HTTPException) as mem_exc:
        parse_xlsx_bytes(many_members.getvalue())
    assert mem_exc.value.status_code == 413

    with TestClient(app) as client:
        cap = client.get("/api/auth/captcha").json()
        ans = jwt.decode(cap["captcha_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])[
            "ans"
        ]
        tok = client.post(
            "/api/auth/login",
            json={
                "username": "admin@nidaan.demo",
                "password": "NidaanAdmin!2026",
                "captcha_token": cap["captcha_token"],
                "captcha_answer": ans,
            },
        ).json()["access_token"]
        admin_h = {"Authorization": f"Bearer {tok}"}

        assert client.get("/api/admin/roles", headers=admin_h).status_code == 200
        assert client.get("/api/admin/datasets", headers=admin_h).status_code == 200
        assert (
            client.get("/api/admin/system-health", headers=admin_h).status_code == 200
        )
        assert (
            client.get("/api/root-cause/CASE-0001", headers=admin_h).status_code == 200
        )
        assert (
            client.post("/api/issue-cases/analyse", headers=admin_h).status_code == 200
        )
        assert (
            client.get("/api/geographic/hotspots", headers=admin_h).status_code == 200
        )
        assert client.get("/api/repeat-complaints", headers=admin_h).status_code == 200
        assert client.get("/api/closure-integrity", headers=admin_h).status_code == 200

        # Filterable issue-cases and 404/feedback/ward branches
        assert (
            client.get(
                "/api/issue-cases?priority=High&status=Under%20Investigation",
                headers=admin_h,
            ).status_code
            == 200
        )
        assert (
            client.get("/api/issue-cases/CASE-9999", headers=admin_h).status_code == 404
        )
        assert (
            client.get("/api/cases?ward=NonexistentWard-99", headers=admin_h).json()
            == []
        )
        fb_404 = client.post(
            "/api/cases/NONEXISTENT/feedback",
            json={
                "decision": "REJECT",
                "reason": "Field inspection failed verification.",
                "action_completed": True,
            },
        )
        assert fb_404.status_code == 404
        assert client.get("/api/cases/NONEXISTENT").status_code == 404


def test_auth_utils_edge_branches_and_scorecard_empty(tmp_path: Path) -> None:
    from app.auth_utils import (
        _is_jti_revoked,
        get_permissions_for_role,
        revoke_access_token,
        validate_password_max_bytes,
    )
    from core.alerts import detect_burst_alerts
    from core.integrity import _cis_band
    from core.scorecard import compute_macro_f1_on_labeled, compute_repeat_rate

    assert get_permissions_for_role(None) == []
    assert _is_jti_revoked("") is False
    assert revoke_access_token("not-a-jwt") is False
    now = datetime.now(UTC)
    wrong_typ_tok = jwt.encode(
        {
            "sub": "admin@nidaan.demo",
            "typ": "refresh",
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "iat": now,
            "exp": now + timedelta(minutes=10),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert revoke_access_token(wrong_typ_tok) is False
    no_jti_tok = jwt.encode(
        {
            "sub": "admin@nidaan.demo",
            "typ": "access",
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "iat": now,
            "exp": now + timedelta(minutes=10),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert revoke_access_token(no_jti_tok) is False
    with pytest.raises(ValueError, match="72 UTF-8 bytes"):
        validate_password_max_bytes("x" * 73)

    clf = CauseClassifier()
    assert compute_macro_f1_on_labeled(clf, Path("does-not-exist.csv")) == 0.0
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("text,cause_type\n", encoding="utf-8")
    assert compute_macro_f1_on_labeled(clf, empty_csv) == 0.0
    assert compute_repeat_rate([]) == 0.0
    assert detect_burst_alerts([]) == []
    assert _cis_band(90.0) == "healthy"
    assert _cis_band(70.0) == "watch"
    assert _cis_band(40.0) == "review"
    with pytest.raises(ValueError, match="Unsupported URL scheme"):
        smoke._validate_http_url("ftp://bad-host")
