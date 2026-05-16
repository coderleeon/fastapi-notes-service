from __future__ import annotations

import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.models.note import Note
from app.models.shared_note import Permission
from app.models.user import User
from app.repositories.note_repo import NoteRepository
from app.repositories.user_repo import UserRepository
from app.schemas.note import (
    NoteCreate,
    NoteRead,
    NoteUpdate,
    PaginatedNotes,
    ShareRequest,
    ShareResponse,
    SharedWithRead,
)


def _build_note_read(note: Note) -> NoteRead:
    """Convert a Note ORM object into the NoteRead schema."""
    shared_with = [
        SharedWithRead(
            user_id=s.shared_with_id,
            email=s.shared_with.email,
            permission=s.permission,
        )
        for s in note.shares
    ]
    return NoteRead(
        id=note.id,
        owner_id=note.owner_id,
        title=note.title,
        content=note.content,
        is_pinned=note.is_pinned,
        created_at=note.created_at,
        updated_at=note.updated_at,
        shared_with=shared_with,
    )


class NoteService:
    """
    All note-related business logic.

    Permission model:
      - Only the owner can create, update, delete, or share a note.
      - A user with 'write' permission can update content (not delete/share).
      - Any visible user (owner or shared) can read a note.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.note_repo = NoteRepository(session)
        self.user_repo = UserRepository(session)

    async def list_notes(self, user: User, page: int, page_size: int) -> PaginatedNotes:
        notes, total = await self.note_repo.list_for_user(user.id, page, page_size)
        return PaginatedNotes(
            items=[_build_note_read(n) for n in notes],
            total=total,
            page=page,
            page_size=page_size,
            pages=math.ceil(total / page_size) if total else 0,
        )

    async def get_note(self, note_id: uuid.UUID, user: User) -> NoteRead:
        note = await self.note_repo.get_visible_by_id(note_id, user.id)
        if note is None:
            raise NotFoundError("Note")
        return _build_note_read(note)

    async def create_note(self, payload: NoteCreate, user: User) -> NoteRead:
        note = await self.note_repo.create_note(
            owner_id=user.id,
            title=payload.title,
            content=payload.content,
            is_pinned=payload.is_pinned,
        )
        await self.session.commit()
        await self.session.refresh(note)
        return _build_note_read(note)

    async def update_note(self, note_id: uuid.UUID, payload: NoteUpdate, user: User) -> NoteRead:
        """
        Update a note.

        Owners can update anything. Users with 'write' permission can update
        title, content, and is_pinned but not share/delete.
        """
        note = await self.note_repo.get_visible_by_id(note_id, user.id)
        if note is None:
            raise NotFoundError("Note")

        # Permission check: must be owner OR have write permission
        if note.owner_id != user.id:
            perm = await self.note_repo.get_share_permission(note_id, user.id)
            if perm != Permission.write:
                raise ForbiddenError("You only have read access to this note")

        # Apply only the fields that were provided (partial update)
        if payload.title is not None:
            note.title = payload.title
        if payload.content is not None:
            note.content = payload.content
        if payload.is_pinned is not None:
            note.is_pinned = payload.is_pinned

        await self.note_repo.save(note)
        await self.session.commit()
        await self.session.refresh(note)
        return _build_note_read(note)

    async def delete_note(self, note_id: uuid.UUID, user: User) -> None:
        """Only the owner can delete (soft-delete) a note."""
        note = await self.note_repo.get_owned_by_id(note_id, user.id)
        if note is None:
            raise NotFoundError("Note")
        await self.note_repo.soft_delete(note)
        await self.session.commit()

    async def share_note(self, note_id: uuid.UUID, payload: ShareRequest, user: User) -> ShareResponse:
        """
        Share a note with another user.

        Rules:
          - Only the owner can share.
          - Cannot share with yourself.
          - If already shared, update the permission.
          - Target user must exist.
        """
        note = await self.note_repo.get_owned_by_id(note_id, user.id)
        if note is None:
            raise NotFoundError("Note")

        # Resolve target user
        target = await self.user_repo.get_by_email(payload.email)
        if target is None:
            raise NotFoundError("User")

        if target.id == user.id:
            raise ForbiddenError("You cannot share a note with yourself")

        existing_share = await self.note_repo.get_share(note_id, target.id)
        if existing_share:
            # Update permission if already shared
            await self.note_repo.update_share_permission(existing_share, payload.permission)
        else:
            await self.note_repo.create_share(note_id, target.id, payload.permission)

        await self.session.commit()

        return ShareResponse(
            message="Note shared successfully",
            note_id=note_id,
            shared_with_email=target.email,
            permission=payload.permission,
        )

    async def search_notes(
        self,
        user: User,
        query: str,
        page: int,
        page_size: int,
    ) -> PaginatedNotes:
        notes, total = await self.note_repo.full_text_search(user.id, query, page, page_size)
        return PaginatedNotes(
            items=[_build_note_read(n) for n in notes],
            total=total,
            page=page,
            page_size=page_size,
            pages=math.ceil(total / page_size) if total else 0,
        )
