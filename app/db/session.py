"""
Async SQLAlchemy engine and session factory.

Using asyncpg driver for maximum performance with FastAPI's async handlers.
A single engine is created at import time; sessions are created per-request
via the dependency in app/api/deps.py.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# ── Engine ────────────────────────────────────────────────────────────────────
# pool_pre_ping validates connections before checkout to handle DB restarts.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,          # SQL logging in debug mode
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=1800,            # recycle connections every 30 min
)

# ── Session factory ───────────────────────────────────────────────────────────
# expire_on_commit=False prevents lazy-load errors after commit in async context
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)
