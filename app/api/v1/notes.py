"""
Notes CRUD, sharing, and full-text search routes.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DBSession
from app.schemas.note import (
    NoteCreate,
    NoteRead,
    NoteUpdate,
    PaginatedNotes,
    ShareRequest,
    ShareResponse,
)
from app.services.note_service import NoteService

router = APIRouter(prefix="/notes", tags=["Notes"])


@router.get(
    "",
    response_model=PaginatedNotes,
    summary="List all visible notes",
    description=(
        "Returns all notes owned by or shared with the authenticated user. "
        "Pinned notes appear first. Supports pagination."
    ),
)
async def list_notes(
    db: DBSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
):
    return await NoteService(db).list_notes(current_user, page, page_size)


@router.post(
    "",
    response_model=NoteRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new note",
)
async def create_note(payload: NoteCreate, db: DBSession, current_user: CurrentUser):
    return await NoteService(db).create_note(payload, current_user)


@router.get(
    "/search",
    response_model=PaginatedNotes,
    summary="Full-text search notes",
    description=(
        "Searches title and content using PostgreSQL full-text search. "
        "Case-insensitive, supports multi-word queries. "
        "Only searches notes visible to the authenticated user."
    ),
)
async def search_notes(
    db: DBSession,
    current_user: CurrentUser,
    q: str = Query(min_length=1, description="Search query"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return await NoteService(db).search_notes(current_user, q, page, page_size)


@router.get(
    "/{note_id}",
    response_model=NoteRead,
    summary="Get a specific note",
    description="Returns a single note by ID. User must be owner or have shared access.",
)
async def get_note(note_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    return await NoteService(db).get_note(note_id, current_user)


@router.put(
    "/{note_id}",
    response_model=NoteRead,
    summary="Update a note",
    description=(
        "Partial update — only provided fields are changed. "
        "Owner or users with 'write' permission can update."
    ),
)
async def update_note(
    note_id: uuid.UUID,
    payload: NoteUpdate,
    db: DBSession,
    current_user: CurrentUser,
):
    return await NoteService(db).update_note(note_id, payload, current_user)


@router.delete(
    "/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete a note",
    description="Marks a note as deleted. Only the owner can delete. Data is retained in DB.",
)
async def delete_note(note_id: uuid.UUID, db: DBSession, current_user: CurrentUser):
    await NoteService(db).delete_note(note_id, current_user)


@router.post(
    "/{note_id}/share",
    response_model=ShareResponse,
    status_code=status.HTTP_200_OK,
    summary="Share a note with another user",
    description=(
        "Share a note with a registered user by their email. "
        "Only the owner can share. If already shared, updates the permission."
    ),
)
async def share_note(
    note_id: uuid.UUID,
    payload: ShareRequest,
    db: DBSession,
    current_user: CurrentUser,
):
    return await NoteService(db).share_note(note_id, payload, current_user)
