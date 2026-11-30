"""API integration, security header, negative input, and BeautifulSoup A11Y tests."""

from __future__ import annotations

import pytest
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


def test_api_health_and_security_headers(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["demo_data"] is True
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in resp.headers
    assert "Referrer-Policy" in resp.headers


def test_api_cases_feedback_and_scorecard(client: TestClient) -> None:
    cases_resp = client.get("/api/cases")
    assert cases_resp.status_code == 200
    cases = cases_resp.json()
    assert len(cases) > 0
    cid = cases[0]["case_id"]

    detail = client.get(f"/api/cases/{cid}")
    assert detail.status_code == 200

    fb = client.post(
        f"/api/cases/{cid}/feedback",
        json={
            "decision": "ACCEPT",
            "reason": "Verified in ward",
            "action_completed": True,
        },
    )
    assert fb.status_code == 200
    assert fb.json()["decision"] == "ACCEPT"

    sc = client.get("/api/scorecard")
    assert sc.status_code == 200
    assert sc.json()["demo_data"] is True
    assert sc.json()["acceptance_rate"] > 0


def test_api_ops_endpoints(client: TestClient) -> None:
    assert client.get("/api/integrity").status_code == 200
    assert client.get("/api/alerts").status_code == 200
    assert client.get("/api/escalations").status_code == 200
    assert client.get("/api/replay?week=12").status_code == 200
    assert client.get("/api/brief").status_code == 200
    assert client.get("/api/audit").status_code == 200

    imp = client.get("/api/interventions/INT-001/impact")
    assert imp.status_code == 200
    assert imp.json()["label"] == "Indicative, not causal proof"

    created = client.post(
        "/api/interventions",
        json={
            "ward": "SYN-W02",
            "control_ward": "SYN-W13",
            "service_category": "power",
            "intervention_date": "2026-08-01",
            "description": "Upgraded transformer capacity",
        },
    )
    assert created.status_code == 200

    intake = client.post(
        "/api/intake/check",
        json={
            "ward": "SYN-W01",
            "service_category": "water",
            "text": "Main water pipeline phati hai, pani nahi aa raha",
        },
    )
    assert intake.status_code == 200
    assert "message" in intake.json()


def test_api_negative_and_oversized_inputs(client: TestClient) -> None:
    assert client.get("/api/cases/CASE-9999").status_code == 404
    assert client.get("/api/interventions/INT-999/impact").status_code == 404
    assert (
        client.post(
            "/api/cases/CASE-0001/feedback",
            json={"decision": "INVALID", "reason": "bad"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/intake/check",
            json={"ward": "SYN-W01", "service_category": "water", "text": "x" * 2500},
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "path",
    [
        "/?lang=en",
        "/?lang=hi",
        "/integrity?lang=en",
        "/impact?lang=en",
        "/intake?lang=en",
        "/scorecard?lang=en",
        "/brief?lang=en",
        "/audit?lang=en",
    ],
)
def test_accessibility_wcag_checks(client: TestClient, path: str) -> None:
    resp = client.get(path)
    assert resp.status_code == 200
    soup = BeautifulSoup(resp.text, "html.parser")

    html_tag = soup.find("html")
    assert html_tag is not None
    expected_lang = "hi" if "lang=hi" in path else "en"
    assert html_tag.get("lang") == expected_lang

    assert len(soup.find_all("h1")) == 1
    for landmark in ("header", "nav", "main", "footer"):
        assert soup.find(landmark) is not None

    for img in soup.find_all("img"):
        assert img.get("alt") is not None

    for table in soup.find_all("table"):
        assert table.find("caption") is not None

    for ctrl in soup.find_all(["input", "select", "textarea"]):
        if ctrl.get("type") == "hidden":
            continue
        cid = ctrl.get("id")
        assert cid is not None
        assert soup.find("label", attrs={"for": cid}) is not None
