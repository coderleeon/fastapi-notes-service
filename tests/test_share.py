"""
Tests for note sharing functionality.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers, create_user_and_login

pytestmark = pytest.mark.asyncio


class TestShareNote:
    async def test_share_note_success(self, client: AsyncClient):
        token_owner = await create_user_and_login(client, "sharer@example.com")
        # Register target user
        await client.post(
            "/api/v1/auth/register",
            json={"email": "recipient@example.com", "password": "Password123!"},
        )
        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Shared Note"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        resp = await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "recipient@example.com", "permission": "read"},
            headers=auth_headers(token_owner),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["shared_with_email"] == "recipient@example.com"
        assert data["permission"] == "read"

    async def test_shared_user_can_read_note(self, client: AsyncClient):
        token_owner = await create_user_and_login(client, "own_read@example.com")
        token_reader = await create_user_and_login(client, "rdr_read@example.com")

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Readable Note", "content": "Secret content"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        # Share with reader
        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "rdr_read@example.com", "permission": "read"},
            headers=auth_headers(token_owner),
        )

        # Reader should now be able to access the note
        resp = await client.get(f"/api/v1/notes/{note_id}", headers=auth_headers(token_reader))
        assert resp.status_code == 200
        assert resp.json()["title"] == "Readable Note"

    async def test_shared_note_appears_in_reader_list(self, client: AsyncClient):
        token_owner = await create_user_and_login(client, "own_list@example.com")
        token_reader = await create_user_and_login(client, "rdr_list@example.com")

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "List Shared"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]
        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "rdr_list@example.com", "permission": "read"},
            headers=auth_headers(token_owner),
        )

        resp = await client.get("/api/v1/notes", headers=auth_headers(token_reader))
        assert resp.json()["total"] == 1

    async def test_share_with_nonexistent_user(self, client: AsyncClient):
        token = await create_user_and_login(client, "share_ghost@example.com")
        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "My Note"},
            headers=auth_headers(token),
        )
        note_id = note_resp.json()["id"]
        resp = await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "nobody@example.com", "permission": "read"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    async def test_cannot_share_with_yourself(self, client: AsyncClient):
        token = await create_user_and_login(client, "self_share@example.com")
        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Self Share Test"},
            headers=auth_headers(token),
        )
        note_id = note_resp.json()["id"]
        resp = await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "self_share@example.com", "permission": "read"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 403

    async def test_share_updates_permission_if_already_shared(self, client: AsyncClient):
        token_owner = await create_user_and_login(client, "upd_share@example.com")
        await client.post(
            "/api/v1/auth/register",
            json={"email": "upd_rcpt@example.com", "password": "Password123!"},
        )
        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Permission Upgrade"},
            headers=auth_headers(token_owner),
        )
        note_id = note_resp.json()["id"]

        # Share with read
        await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "upd_rcpt@example.com", "permission": "read"},
            headers=auth_headers(token_owner),
        )
        # Upgrade to write
        resp = await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "upd_rcpt@example.com", "permission": "write"},
            headers=auth_headers(token_owner),
        )
        assert resp.status_code == 200
        assert resp.json()["permission"] == "write"

    async def test_non_owner_cannot_share(self, client: AsyncClient):
        token_a = await create_user_and_login(client, "real_owner@example.com")
        token_b = await create_user_and_login(client, "not_owner@example.com")
        await client.post(
            "/api/v1/auth/register",
            json={"email": "target_share@example.com", "password": "Password123!"},
        )

        note_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Owners only"},
            headers=auth_headers(token_a),
        )
        note_id = note_resp.json()["id"]

        # B tries to share A's note
        resp = await client.post(
            f"/api/v1/notes/{note_id}/share",
            json={"email": "target_share@example.com", "permission": "read"},
            headers=auth_headers(token_b),
        )
        assert resp.status_code == 404  # B can't even see A's note
