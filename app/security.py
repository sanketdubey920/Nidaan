"""Security headers, PII-safe logging setup, and POST rate limiting."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.config import RATE_LIMIT_PER_MIN
from core.redaction import PIIRedactingFilter


def configure_pii_safe_logging() -> None:
    """Attach PIIRedactingFilter to root and uvicorn loggers."""
    pii_filter = PIIRedactingFilter()
    for name in ("", "uvicorn", "uvicorn.error", "uvicorn.access", "nidaan"):
        logger = logging.getLogger(name)
        if not any(isinstance(f, PIIRedactingFilter) for f in logger.filters):
            logger.addFilter(pii_filter)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach strict HTTP security headers to every response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "frame-ancestors 'none';"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


class PostRateLimiter:
    """In-memory per-client sliding-window rate limiter for POST routes."""

    def __init__(self, max_per_minute: int = RATE_LIMIT_PER_MIN) -> None:
        self.max_per_minute = max_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, request: Request) -> None:
        """Raise 429 if client exceeds POST rate limit within 60 seconds."""
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = self._hits[client_ip]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= self.max_per_minute:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded for POST requests. Try again shortly.",
            )
        bucket.append(now)
