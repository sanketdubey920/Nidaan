"""End-to-end smoke check script for local or containerized NIDAAN deployments."""

from __future__ import annotations

import argparse
import base64
import json
import logging
import os
import re
import urllib.error
import urllib.request
from http.cookiejar import CookieJar

_logger = logging.getLogger("nidaan.smoke")
_SVG_CODE_RE = re.compile(r"<text[^>]*>([A-Za-z0-9]+)</text>")


def _validate_http_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Unsupported URL scheme for smoke check: {url}")
    return url


def _http_json(
    opener: urllib.request.OpenerDirector,
    url: str,
    method: str = "GET",
    payload: dict[str, object] | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, object]]:
    safe_url = _validate_http_url(url)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(  # noqa: S310
        safe_url, data=body, headers=req_headers, method=method
    )
    with opener.open(req, timeout=10) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, json.loads(raw)


def _solve_svg_captcha(image_data_uri: str) -> str:
    _, b64 = image_data_uri.split(",", 1)
    svg = base64.b64decode(b64).decode("utf-8")
    match = _SVG_CODE_RE.search(svg)
    if not match:
        raise RuntimeError("Unable to extract CAPTCHA challenge text from SVG.")
    return match.group(1)


def run_smoke(
    base_url: str,
    frontend_url: str | None = None,
    username: str | None = None,
    password: str | None = None,
) -> dict[str, object]:
    """Verify /api/health, CAPTCHA login, role endpoint, and home page."""
    resolved_user = username or os.getenv("NIDAAN_SMOKE_USER", "admin@nidaan.demo")
    resolved_pass = password or os.getenv("NIDAAN_SMOKE_PASS", "NidaanAdmin!2026")
    base = _validate_http_url(base_url).rstrip("/")
    jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    health_status, health_data = _http_json(opener, f"{base}/api/health")
    if health_status != 200 or health_data.get("status") != "ok":
        raise RuntimeError(f"Health check failed: {health_status} {health_data}")

    cap_status, cap_data = _http_json(opener, f"{base}/api/auth/captcha")
    if cap_status != 200 or "captcha_token" not in cap_data:
        raise RuntimeError(f"CAPTCHA check failed: {cap_status}")
    code = _solve_svg_captcha(str(cap_data["image_data_uri"]))

    login_status, login_data = _http_json(
        opener,
        f"{base}/api/auth/login",
        method="POST",
        payload={
            "username": resolved_user,
            "password": resolved_pass,
            "captcha_token": cap_data["captcha_token"],
            "captcha_answer": code,
        },
    )
    token = str(login_data.get("access_token", ""))
    if login_status != 200 or not token:
        raise RuntimeError(f"Login smoke check failed: {login_status}")

    role_status, role_data = _http_json(
        opener,
        f"{base}/api/admin/overview",
        headers={"Authorization": f"Bearer {token}"},
    )
    if role_status != 200 or "kpis" not in role_data:
        raise RuntimeError(f"Role endpoint smoke check failed: {role_status}")

    home_url = _validate_http_url(frontend_url or base).rstrip("/") + "/"
    home_req = urllib.request.Request(home_url, method="GET")  # noqa: S310
    with opener.open(home_req, timeout=10) as res:
        html = res.read().decode("utf-8", errors="replace")
        if res.status != 200 or "NIDAAN" not in html:
            raise RuntimeError(f"Public home smoke check failed: {res.status}")

    return {
        "health_status": health_status,
        "login_status": login_status,
        "role_status": role_status,
        "home_url": home_url,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for deployment smoke verification."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="NIDAAN live deployment smoke script.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--frontend-url", default=None)
    args = parser.parse_args(argv)
    result = run_smoke(base_url=args.base_url, frontend_url=args.frontend_url)
    _logger.info("Smoke check passed: %s", json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
