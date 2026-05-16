"""
FastAPI application factory.

Responsibilities:
  - Create the FastAPI app with full OpenAPI metadata
  - Register all routers
  - Attach middleware (CORS, logging, rate limiting)
  - Register global exception handlers
  - Expose health check endpoint
"""
from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from jose import JWTError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import AppException
from app.middleware.logging_middleware import LoggingMiddleware

logger = logging.getLogger(__name__)

# ── Rate limiter (keyed by client IP) ─────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address, default_limits=[])


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "A production-grade multi-user Notes API with JWT authentication, "
            "full-text search, soft delete, note sharing, and rate limiting.\n\n"
            "**Auth**: Use `POST /api/v1/auth/login` to get a Bearer token, "
            "then click **Authorize** above and paste it."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        contact={
            "name": settings.OWNER_NAME,
            "email": settings.OWNER_EMAIL,
        },
    )

    # ── State ──────────────────────────────────────────────────────────────────
    app.state.limiter = limiter

    # ── Middleware (order matters: added last = runs first) ────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(SlowAPIMiddleware)

    # ── Rate limit handlers ────────────────────────────────────────────────────
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ── Apply rate limits to auth routes ──────────────────────────────────────
    # Decorate at router level using the limiter instance
    from app.api.v1 import auth as auth_module
    limiter.limit(settings.RATE_LIMIT_AUTH)(auth_module.register)
    limiter.limit(settings.RATE_LIMIT_AUTH)(auth_module.login)

    # ── Global exception handler ───────────────────────────────────────────────
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "status_code": exc.status_code},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal error occurred.", "status_code": 500},
        )

    # ── Routers ────────────────────────────────────────────────────────────────
    app.include_router(api_router)

    # ── Health check ───────────────────────────────────────────────────────────
    @app.get("/health", tags=["Health"], summary="Health check")
    async def health_check():
        return {"status": "ok", "version": settings.APP_VERSION}

    # Convenience redirect: /about → /api/v1/about (per spec)
    from fastapi.responses import RedirectResponse

    @app.get("/about", include_in_schema=False)
    async def about_redirect():
        return RedirectResponse(url="/api/v1/about")

    return app


app = create_app()
