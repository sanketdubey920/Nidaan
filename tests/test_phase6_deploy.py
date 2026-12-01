"""Phase 6 tests for NIDAAN_DEMO_MODE gating and production seeding behavior."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from database.models import Base, Role, User
from database.seed import seed_roles_only


def test_demo_config_and_health_respect_demo_mode_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("NIDAAN_DEMO_MODE", "true")
    with TestClient(app) as client:
        demo_res = client.get("/api/auth/demo-config")
        assert demo_res.status_code == 200
        assert demo_res.json()["demo_mode"] is True
        assert len(demo_res.json()["profiles"]) == 3
        assert client.get("/api/health").json()["demo_data"] is True

    monkeypatch.setenv("NIDAAN_DEMO_MODE", "false")
    with TestClient(app) as client:
        prod_res = client.get("/api/auth/demo-config")
        assert prod_res.status_code == 200
        assert prod_res.json() == {"demo_mode": False, "profiles": []}
        assert client.get("/api/health").json()["demo_data"] is False


def test_seed_roles_only_creates_rbac_roles_without_demo_users() -> None:
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)

    with session_factory() as db:
        seed_roles_only(db)
        assert db.query(Role).count() == 3
        assert db.query(User).count() == 0
