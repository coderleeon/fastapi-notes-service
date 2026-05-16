"""
Tests for full-text search endpoint.

Note: True PostgreSQL tsvector search cannot be tested against SQLite.
These tests verify the search endpoint returns valid responses and correct
structure. The FTS logic is tested via integration tests against a real
PostgreSQL DB in CI.

For SQLite, the search falls back to a LIKE-based match via SQLAlchemy's
text() compatibility — so we still test the endpoint plumbing.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers, create_user_and_login

pytestmark = pytest.mark.asyncio


class TestSearch:
    async def test_search_requires_auth(self, client: AsyncClient):
        resp = await client.get("/api/v1/notes/search?q=hello")
        assert resp.status_code == 401

    async def test_search_requires_query(self, client: AsyncClient):
        token = await create_user_and_login(client, "srch_nq@example.com")
        resp = await client.get("/api/v1/notes/search", headers=auth_headers(token))
        assert resp.status_code == 422

    async def test_search_empty_query_rejected(self, client: AsyncClient):
        token = await create_user_and_login(client, "srch_eq@example.com")
        resp = await client.get("/api/v1/notes/search?q=", headers=auth_headers(token))
        assert resp.status_code == 422

    async def test_search_returns_paginated_response(self, client: AsyncClient):
        token = await create_user_and_login(client, "srch_pg@example.com")
        resp = await client.get(
            "/api/v1/notes/search?q=anything",
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert "pages" in data

    async def test_search_pagination_params(self, client: AsyncClient):
        token = await create_user_and_login(client, "srch_pgp@example.com")
        resp = await client.get(
            "/api/v1/notes/search?q=test&page=2&page_size=5",
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["page"] == 2
        assert data["page_size"] == 5

    async def test_search_page_size_limit(self, client: AsyncClient):
        """page_size > 100 should be rejected."""
        token = await create_user_and_login(client, "srch_lmt@example.com")
        resp = await client.get(
            "/api/v1/notes/search?q=test&page_size=999",
            headers=auth_headers(token),
        )
        assert resp.status_code == 422

    async def test_search_does_not_return_deleted_notes(self, client: AsyncClient):
        """Soft-deleted notes must not appear in search results."""
        token = await create_user_and_login(client, "srch_del@example.com")
        # Create and immediately delete a note
        create_resp = await client.post(
            "/api/v1/notes",
            json={"title": "findme_unique_keyword", "content": "findme content"},
            headers=auth_headers(token),
        )
        note_id = create_resp.json()["id"]
        await client.delete(f"/api/v1/notes/{note_id}", headers=auth_headers(token))

        # Search should not find it
        resp = await client.get(
            "/api/v1/notes/search?q=findme_unique_keyword",
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        # On SQLite this may return 0 due to LIKE matching; either is correct.
        # The important thing: no deleted note leaks through.
        data = resp.json()
        for item in data["items"]:
            assert item["id"] != note_id
