"""Phase 5 backend tests verifying accessible text CAPTCHA alternative."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from app.main import app


def test_accessible_text_captcha_challenge_login_and_replay_rejection() -> None:
    with TestClient(app) as client:
        cap = client.get("/api/auth/captcha")
        assert cap.status_code == 200
        body = cap.json()
        assert "alt_token" in body
        assert "alt_question" in body
        assert "alt_question_hi" in body

        match = re.search(r"(\d+)\s*\+\s*(\d+)", body["alt_question"])
        assert match is not None
        answer = str(int(match.group(1)) + int(match.group(2)))

        # Wrong accessible answer fails
        bad_login = client.post(
            "/api/auth/login",
            json={
                "username": "analyst@nidaan.demo",
                "password": "NidaanAnalyst!2026",
                "captcha_token": body["alt_token"],
                "captcha_answer": "999",
            },
        )
        assert bad_login.status_code == 400

        # Replay of consumed alt_token is also rejected
        replay_login = client.post(
            "/api/auth/login",
            json={
                "username": "analyst@nidaan.demo",
                "password": "NidaanAnalyst!2026",
                "captcha_token": body["alt_token"],
                "captcha_answer": answer,
            },
        )
        assert replay_login.status_code == 400

        # Fresh alt_token succeeds cleanly
        cap2 = client.get("/api/auth/captcha").json()
        match2 = re.search(r"(\d+)\s*\+\s*(\d+)", cap2["alt_question"])
        assert match2 is not None
        ans2 = str(int(match2.group(1)) + int(match2.group(2)))
        ok_login = client.post(
            "/api/auth/login",
            json={
                "username": "analyst@nidaan.demo",
                "password": "NidaanAnalyst!2026",
                "captcha_token": cap2["alt_token"],
                "captcha_answer": ans2,
            },
        )
        assert ok_login.status_code == 200
        assert ok_login.json()["user"]["role"] == "Analyst"
