from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.shared_note import Permission


# ── Request schemas ───────────────────────────────────────────────────────────

class NoteCreate(BaseModel):
    """Payload for POST /notes."""
    title: str = Field(min_length=1, max_length=255, description="Note title")
    content: str | None = Field(default=None, description="Note body (markdown supported)")
    is_pinned: bool = Field(default=False)


class NoteUpdate(BaseModel):
    """Payload for PUT /notes/{id} — all fields optional (partial update)."""
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None)
    is_pinned: bool | None = Field(default=None)


class ShareRequest(BaseModel):
    """Payload for POST /notes/{id}/share."""
    email: str = Field(description="Email of the user to share with")
    permission: Permission = Field(default=Permission.read)


# ── Response schemas ──────────────────────────────────────────────────────────

class SharedWithRead(BaseModel):
    """Embedded representation of a share entry."""
    user_id: uuid.UUID
    email: str
    permission: Permission

    model_config = {"from_attributes": True}


class NoteRead(BaseModel):
    """Full note representation returned to the client."""
    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    content: str | None
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    shared_with: list[SharedWithRead] = []

    model_config = {"from_attributes": True}


class NoteReadMinimal(BaseModel):
    """Lightweight note for list responses (omits large content field)."""
    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    is_pinned: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Pagination wrapper ────────────────────────────────────────────────────────

class PaginatedNotes(BaseModel):
    """Paginated list of notes."""
    items: list[NoteRead]
    total: int
    page: int
    page_size: int
    pages: int


class ShareResponse(BaseModel):
    """Returned after a successful share operation."""
    message: str
    note_id: uuid.UUID
    shared_with_email: str
    permission: Permission
