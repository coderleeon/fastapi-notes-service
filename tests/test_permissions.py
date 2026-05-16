"""
Permission edge case tests.

Covers the boundaries of the read/write permission model and
ensures unauthorized access is properly denied.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers, create_user_and_login

pytestmark = pytest.mark.asyncio


class TestWritePermission:
    async def test_write_permission_allows_update(self, client: AsyncClient):
        """A user with write permission can update note content."""
        token_owner = await create_user_and_login(client, "wp_own@example.com")
        token_writer = await create_user_and_login(client, "wp_wrt@example.com")

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Writable Note", "content": "Original"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        # Share with write permission
        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "wp_wrt@example.com", "permission": "write"},
            headers=auth_headers(token_owner),
        )

        # Writer updates the note
        resp = await client.put(
            f"/api/v1/notes/{note_id}",
            json={"content": "Updated by writer"},
            headers=auth_headers(token_writer),
        )
        assert resp.status_code == 200
        assert resp.json()["content"] == "Updated by writer"

    async def test_read_permission_denies_update(self, client: AsyncClient):
        """A user with only read permission cannot update."""
        token_owner = await create_user_and_login(client, "rp_own@example.com")
        token_reader = await create_user_and_login(client, "rp_rdr@example.com")

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Read-only Note"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "rp_rdr@example.com", "permission": "read"},
            headers=auth_headers(token_owner),
        )

        resp = await client.put(
            f"/api/v1/notes/{note_id}",
            json={"title": "Trying to update"},
            headers=auth_headers(token_reader),
        )
        assert resp.status_code == 403

    async def test_shared_user_cannot_delete(self, client: AsyncClient):
        """Even write-permission users cannot delete — only the owner can."""
        token_owner = await create_user_and_login(client, "del_own@example.com")
        token_writer = await create_user_and_login(client, "del_wrt@example.com")

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Non-deletable"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "del_wrt@example.com", "permission": "write"},
            headers=auth_headers(token_owner),
        )

        # Writer tries to delete
        resp = await client.delete(f"/api/v1/notes/{note_id}", headers=auth_headers(token_writer))
        # Writer can see the note (shared) but delete checks ownership
        assert resp.status_code == 404

    async def test_shared_user_cannot_share(self, client: AsyncClient):
        """Shared users (even with write) cannot share the note further."""
        token_owner = await create_user_and_login(client, "fwd_own@example.com")
        token_writer = await create_user_and_login(client, "fwd_wrt@example.com")
        await client.post(
            "/api/v1/auth/register",
            json={"email": "fwd_tgt@example.com", "password": "Password123!"},
        )

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "No forwarding"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "fwd_wrt@example.com", "permission": "write"},
            headers=auth_headers(token_owner),
        )

        # Writer tries to forward-share
        resp = await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "fwd_tgt@example.com", "permission": "read"},
            headers=auth_headers(token_writer),
        )
        assert resp.status_code == 404  # share route uses get_owned_by_id


class TestHealthAndMeta:
    async def test_health_check(self, client: AsyncClient):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    async def test_about_endpoint(self, client: AsyncClient):
        resp = await client.get("/api/v1/about")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Leeon"
        assert data["email"] == "leeon.01.lj@gmail.com"
        assert "full_text_search" in data["my_features"]
        assert "soft_delete" in data["my_features"]
        assert "rate_limiting" in data["my_features"]

    async def test_openapi_json_accessible(self, client: AsyncClient):
        resp = await client.get("/openapi.json")
        assert resp.status_code == 200
        assert "openapi" in resp.json()
