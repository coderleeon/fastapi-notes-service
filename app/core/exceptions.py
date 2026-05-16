"""
Centralised exception hierarchy.

All domain-specific exceptions inherit from AppException so that a single
exception handler in main.py can catch them all and return consistent JSON
error responses.
"""
from __future__ import annotations

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base class for all application-level exceptions."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(status_code=status_code, detail=detail)


# ── 400 ───────────────────────────────────────────────────────────────────────

class BadRequestError(AppException):
    def __init__(self, detail: str = "Bad request") -> None:
        super().__init__(status.HTTP_400_BAD_REQUEST, detail)


# ── 401 ───────────────────────────────────────────────────────────────────────

class UnauthorizedError(AppException):
    def __init__(self, detail: str = "Not authenticated") -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, detail)


class InvalidCredentialsError(AppException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")


class TokenExpiredError(AppException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, "Token has expired")


class InvalidTokenError(AppException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_401_UNAUTHORIZED, "Invalid or missing token")


# ── 403 ───────────────────────────────────────────────────────────────────────

class ForbiddenError(AppException):
    def __init__(self, detail: str = "You do not have permission to perform this action") -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, detail)


# ── 404 ───────────────────────────────────────────────────────────────────────

class NotFoundError(AppException):
    def __init__(self, resource: str = "Resource") -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, f"{resource} not found")


# ── 409 ───────────────────────────────────────────────────────────────────────

class ConflictError(AppException):
    def __init__(self, detail: str = "Conflict") -> None:
        super().__init__(status.HTTP_409_CONFLICT, detail)


class EmailAlreadyRegisteredError(ConflictError):
    def __init__(self) -> None:
        super().__init__("A user with this email already exists")


# ── 422 ───────────────────────────────────────────────────────────────────────

class UnprocessableError(AppException):
    def __init__(self, detail: str = "Unprocessable entity") -> None:
        super().__init__(status.HTTP_422_UNPROCESSABLE_ENTITY, detail)


# ── 429 ───────────────────────────────────────────────────────────────────────

class RateLimitExceededError(AppException):
    def __init__(self) -> None:
        super().__init__(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Please slow down.")
