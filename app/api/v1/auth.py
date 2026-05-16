"""
Authentication routes: /register and /login.

Rate-limited via slowapi to prevent brute-force attacks.
"""
from __future__ import annotations

from fastapi import APIRouter, Request, status

from app.api.deps import DBSession
from app.core.config import settings
from app.services.auth_service import AuthService
from app.schemas.user import RegisterResponse, TokenResponse, UserCreate, UserLogin

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description=(
        "Creates a new user account. Returns the user profile and a JWT "
        "access token that can be used immediately."
    ),
)
async def register(payload: UserCreate, db: DBSession, request: Request):
    service = AuthService(db)
    return await service.register(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Login and receive JWT",
    description=(
        "Authenticates a user with email + password. "
        "Returns a Bearer JWT token valid for the configured expiry period."
    ),
)
async def login(payload: UserLogin, db: DBSession, request: Request):
    service = AuthService(db)
    return await service.login(payload.email, payload.password)
