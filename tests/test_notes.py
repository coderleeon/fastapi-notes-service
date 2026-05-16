"""
Tests for notes CRUD endpoints.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers, create_user_and_login

pytestmark = pytest.mark.asyncio


class TestCreateNote:
    async def test_create_note_success(self, client: AsyncClient):
        token = await create_user_and_login(client, "creator@example.com")
        resp = await client.post(
            "/api/v1/notes",
            json={"title": "My First Note", "content": "Hello world"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "My First Note"
        assert data["content"] == "Hello world"
        assert "id" in data
        assert "created_at" in data

    async def test_create_note_requires_title(self, client: AsyncClient):
        token = await create_user_and_login(client, "notitle@example.com")
        resp = await client.post(
            "/api/v1/notes",
            json={"content": "No title here"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 422

    async def test_create_note_empty_title_rejected(self, client: AsyncClient):
        token = await create_user_and_login(client, "emptytitle@example.com")
        resp = await client.post(
            "/api/v1/notes",
            json={"title": "", "content": "Empty title"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 422

    async def test_create_note_unauthenticated(self, client: AsyncClient):
        resp = await client.post("/api/v1/notes", json={"title": "Test"})
        assert resp.status_code == 401


class TestListNotes:
    async def test_list_notes_empty(self, client: AsyncClient):
        token = await create_user_and_login(client, "empty_lister@example.com")
        resp = await client.get("/api/v1/notes", headers=auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_list_notes_returns_own_notes(self, client: AsyncClient):
        token = await create_user_and_login(client, "lister@example.com")
        for i in range(3):
            await client.post(
                "/api/v1/notes",
                json={"title": f"Note {i}"},
                headers=auth_headers(token),
            )
        resp = await client.get("/api/v1/notes", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["total"] == 3

    async def test_list_notes_pagination(self, client: AsyncClient):
        token = await create_user_and_login(client, "paginator@example.com")
        for i in range(5):
            await client.post(
                "/api/v1/notes",
                json={"title": f"Paginated Note {i}"},
                headers=auth_headers(token),
            )
        resp = await client.get(
            "/api/v1/notes?page=1&page_size=2",
            headers=auth_headers(token),
        )
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5
        assert data["pages"] == 3

    async def test_notes_isolated_between_users(self, client: AsyncClient):
        token_a = await create_user_and_login(client, "user_a@example.com")
        token_b = await create_user_and_login(client, "user_b@example.com")
        await client.post(
            "/api/v1/notes",
            json={"title": "User A note"},
            headers=auth_headers(token_a),
        )
        resp = await client.get("/api/v1/notes", headers=auth_headers(token_b))
        assert resp.json()["total"] == 0


class TestGetNote:
    async def test_get_note_by_id(self, client: AsyncClient):
        token = await create_user_and_login(client, "getter@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Specific Note", "content": "Content here"},
            headers=auth_headers(token),
        )
        note_id = create_resp.json()["id"]
        resp = await client.get(f"/api/v1/notes/{note_id}", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["title"] == "Specific Note"

    async def test_get_nonexistent_note(self, client: AsyncClient):
        token = await create_user_and_login(client, "miss@example.com")
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = await client.get(f"/api/v1/notes/{fake_id}", headers=auth_headers(token))
        assert resp.status_code == 404

    async def test_get_other_users_note_returns_404(self, client: AsyncClient):
        token_a = await create_user_and_login(client, "owner_get@example.com")
        token_b = await create_user_and_login(client, "other_get@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Private"},
            headers=auth_headers(token_a),
        )
        note_id = create_resp.json()["id"]
        resp = await client.get(f"/api/v1/notes/{note_id}", headers=auth_headers(token_b))
        assert resp.status_code == 404


class TestUpdateNote:
    async def test_update_note_success(self, client: AsyncClient):
        token = await create_user_and_login(client, "updater@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Original"},
            headers=auth_headers(token),
        )
        note_id = create_resp.json()["id"]
        resp = await client.put(
            f"/api/v1/notes/{note_id}",
            json={"title": "Updated Title"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Title"

    async def test_partial_update_preserves_other_fields(self, client: AsyncClient):
        token = await create_user_and_login(client, "partial@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Keep This", "content": "Keep this too"},
            headers=auth_headers(token),
        )
        note_id = create_resp.json()["id"]
        resp = await client.put(
            f"/api/v1/notes/{note_id}",
            json={"is_pinned": True},
            headers=auth_headers(token),
        )
        data = resp.json()
        assert data["title"] == "Keep This"
        assert data["content"] == "Keep this too"
        assert data["is_pinned"] is True

    async def test_update_other_users_note_forbidden(self, client: AsyncClient):
        token_a = await create_user_and_login(client, "ownr_upd@example.com")
        token_b = await create_user_and_login(client, "thief_upd@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Mine"},
            headers=auth_headers(token_a),
        )
        note_id = create_resp.json()["id"]
        resp = await client.put(
            f"/api/v1/notes/{note_id}",
            json={"title": "Stolen"},
            headers=auth_headers(token_b),
        )
        # B cannot see A's note, so gets 404 (not 403) to avoid leaking existence
        assert resp.status_code == 404


class TestDeleteNote:
    async def test_delete_note_success(self, client: AsyncClient):
        token = await create_user_and_login(client, "deleter@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "To Delete"},
            headers=auth_headers(token),
        )
        note_id = create_resp.json()["id"]

        del_resp = await client.delete(f"/api/v1/notes/{note_id}", headers=auth_headers(token))
        assert del_resp.status_code == 204

        # Soft-deleted note should no longer be visible
        get_resp = await client.get(f"/api/v1/notes/{note_id}", headers=auth_headers(token))
        assert get_resp.status_code == 404

    async def test_delete_other_users_note_returns_404(self, client: AsyncClient):
        token_a = await create_user_and_login(client, "ownr_del@example.com")
        token_b = await create_user_and_login(client, "thief_del@example.com")
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "Not yours"},
            headers=auth_headers(token_a),
        )
        note_id = create_resp.json()["id"]
        resp = await client.delete(f"/api/v1/notes/{note_id}", headers=auth_headers(token_b))
        assert resp.status_code == 404

    async def test_deleted_note_excluded_from_list(self, client: AsyncClient):
        token = await create_user_and_login(client, "list_del@example.com")
        resp = await client.post(
            "/api/v1/notes",
            json={"title": "Will be deleted"},
            headers=auth_headers(token),
        )
        note_id = resp.json()["id"]
        await client.delete(f"/api/v1/notes/{note_id}", headers=auth_headers(token))

        list_resp = await client.get("/api/v1/notes", headers=auth_headers(token))
        assert list_resp.json()["total"] == 0
