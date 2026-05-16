from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, model_validator


# ── Request schemas ───────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    """Payload for POST /register."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128, description="At least 8 characters")
    full_name: str | None = Field(default=None, max_length=150)

    @model_validator(mode="after")
    def _no_whitespace_password(self) -> "UserCreate":
        if self.password.isspace():
            raise ValueError("Password cannot be blank whitespace")
        return self


class UserLogin(BaseModel):
    """Payload for POST /login."""
    email: EmailStr
    password: str = Field(min_length=1)


# ── Response schemas ──────────────────────────────────────────────────────────

class UserRead(BaseModel):
    """Safe public representation of a User — never exposes hashed_password."""
    id: uuid.UUID
    email: EmailStr
    full_name: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """Returned on successful login."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RegisterResponse(BaseModel):
    """Returned on successful registration."""
    user: UserRead
    access_token: str
    token_type: str = "bearer"
