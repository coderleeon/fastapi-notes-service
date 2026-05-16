"""
Shared FastAPI dependencies — injected into route handlers.

Keeping all dependency functions in one place makes the dependency graph
explicit and easy to mock in tests.
"""
from __future__ import annotations

from typing import Annotated, AsyncGenerator

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InvalidTokenError
from app.core.security import decode_access_token
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.services.auth_service import AuthService

# ── Database session ──────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Per-request database session.

    FastAPI will call this generator, yield the session to the handler,
    then close it (and roll back on unhandled exceptions) after the response.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise

DBSession = Annotated[AsyncSession, Depends(get_db)]

# ── JWT bearer extractor ──────────────────────────────────────────────────────

_bearer = HTTPBearer(auto_error=False)

async def get_current_user(
    db: DBSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    """
    Extract and validate the Bearer JWT, return the authenticated User.

    Raises InvalidTokenError (401) for any auth failure so the client
    always gets a consistent response.
    """
    if credentials is None:
        raise InvalidTokenError()

    try:
        payload = decode_access_token(credentials.credentials)
        user_id: str = payload.get("sub", "")
    except JWTError:
        raise InvalidTokenError()

    service = AuthService(db)
    return await service.get_current_user_by_id(user_id)


CurrentUser = Annotated[User, Depends(get_current_user)]
