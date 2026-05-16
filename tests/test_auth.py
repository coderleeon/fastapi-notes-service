"""
Tests for authentication endpoints: /register and /login.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers, create_user_and_login

pytestmark = pytest.mark.asyncio


class TestRegister:
    async def test_register_success(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "alice@example.com",
                "password": "SecurePass1!",
                "full_name": "Alice Smith",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["email"] == "alice@example.com"
        assert "hashed_password" not in data["user"]

    async def test_register_duplicate_email(self, client: AsyncClient):
        payload = {"email": "dup@example.com", "password": "SecurePass1!"}
        await client.post("/api/v1/auth/register", json=payload)
        resp = await client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 409

    async def test_register_invalid_email(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "SecurePass1!"},
        )
        assert resp.status_code == 422

    async def test_register_short_password(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/register",
            json={"email": "test@example.com", "password": "short"},
        )
        assert resp.status_code == 422

    async def test_register_missing_fields(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={})
        assert resp.status_code == 422


class TestLogin:
    async def test_login_success(self, client: AsyncClient):
        email, password = "login_user@example.com", "ValidPass1!"
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password},
        )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data

    async def test_login_wrong_password(self, client: AsyncClient):
        email = "pw_test@example.com"
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "CorrectPass1!"},
        )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "WrongPassword!"},
        )
        assert resp.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "ghost@example.com", "password": "AnyPass123!"},
        )
        assert resp.status_code == 401

    async def test_login_case_insensitive_email(self, client: AsyncClient):
        """Email lookup should be case-insensitive."""
        await client.post(
            "/api/v1/auth/register",
            json={"email": "CaseTest@Example.COM", "password": "ValidPass1!"},
        )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "casetest@example.com", "password": "ValidPass1!"},
        )
        assert resp.status_code == 200


class TestProtectedRoutes:
    async def test_no_token_returns_401(self, client: AsyncClient):
        resp = await client.get("/api/v1/notes")
        assert resp.status_code == 401

    async def test_invalid_token_returns_401(self, client: AsyncClient):
        resp = await client.get(
            "/api/v1/notes",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401
