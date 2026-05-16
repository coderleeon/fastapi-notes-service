"""
Structured request/response logging middleware.

Logs: method, path, status code, duration, and request ID.
Uses Python's standard logging so output goes to whatever handler is configured
(stdout for Docker, file for production).
"""
from __future__ import annotations

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("app.access")


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())[:8]
        start = time.perf_counter()

        # Attach request_id for downstream use if needed
        request.state.request_id = request_id

        logger.info(
            "→ %s %s [req_id=%s]",
            request.method,
            request.url.path,
            request_id,
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error(
                "✗ %s %s [req_id=%s] %.1fms — ERROR: %s",
                request.method,
                request.url.path,
                request_id,
                duration_ms,
                exc,
            )
            raise

        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "← %s %s %d [req_id=%s] %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            request_id,
            duration_ms,
        )

        # Surface request-id in response header for client-side correlation
        response.headers["X-Request-ID"] = request_id
        return response
