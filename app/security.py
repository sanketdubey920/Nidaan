"""Security headers, PII-safe logging setup, and POST rate limiting."""

from __future__ import annotations

import logging
import re
import threading
import time
import uuid
from collections import defaultdict, deque

from fastapi import HTTPException, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.config import ENV_NAME, MAX_JSON_BODY_BYTES, RATE_LIMIT_PER_MIN
from core.redaction import PIIRedactingFilter

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
_req_logger = logging.getLogger("nidaan.request")


def configure_pii_safe_logging() -> None:
    """Attach PIIRedactingFilter to root and uvicorn loggers."""
    pii_filter = PIIRedactingFilter()
    for name in (
        "",
        "uvicorn",
        "uvicorn.error",
        "uvicorn.access",
        "nidaan",
        "nidaan.request",
    ):
        logger = logging.getLogger(name)
        if not any(isinstance(f, PIIRedactingFilter) for f in logger.filters):
            logger.addFilter(pii_filter)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Attach correlation ID (X-Request-ID) and emit safe request timing logs."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        raw_id = request.headers.get("X-Request-ID", "").strip()
        request_id = raw_id if _REQUEST_ID_RE.match(raw_id) else uuid.uuid4().hex[:16]
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        response.headers["X-Request-ID"] = request_id
        _req_logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach strict HTTP security headers to every response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            "img-src 'self' data: https://*.tile.openstreetmap.org; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none';"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        if ENV_NAME.lower() == "production" or request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        if request.url.path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store"
        return response


class RequestBodyLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized non-upload payloads before JSON parsing or buffering."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.method in {"POST", "PUT", "PATCH"}:
            is_upload = request.url.path == "/api/complaints/upload"
            limit = 6 * 1024 * 1024 if is_upload else MAX_JSON_BODY_BYTES
            raw_len = request.headers.get("content-length")
            if raw_len and raw_len.isdigit() and int(raw_len) > limit:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Request payload exceeds allowed size limit."},
                )
            if not is_upload:
                body = await request.body()
                if len(body) > limit:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload exceeds 1 MB JSON limit."},
                    )
        return await call_next(request)


class PostRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, max_per_minute: int = RATE_LIMIT_PER_MIN) -> None:
        self.max_per_minute = max_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune_stale_clients(self, now: float) -> None:
        """Evict idle client buckets so memory usage stays bounded."""
        stale_ips = [
            ip for ip, q in self._hits.items() if not q or (now - q[-1] > 60.0)
        ]
        for ip in stale_ips:
            del self._hits[ip]

    def check(self, request: Request) -> None:
        """Raise 429 if client exceeds request rate limit within 60 seconds."""
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 1000:
                self._prune_stale_clients(now)
            bucket = self._hits[client_ip]
            while bucket and now - bucket[0] > 60.0:
                bucket.popleft()
            if len(bucket) >= self.max_per_minute:
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Try again shortly.",
                )
            bucket.append(now)
