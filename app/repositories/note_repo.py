from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.note import Note
from app.models.shared_note import Permission, SharedNote
from app.models.user import User
from app.repositories.base import BaseRepository


class NoteRepository(BaseRepository[Note]):
    """
    Database operations for Notes and SharedNotes.

    Design note: all 'visible to user' queries apply a soft-delete filter
    (deleted_at IS NULL) and check ownership OR share access in a single
    query to avoid N+1 issues.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Note, session)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _active_note_filter(self):
        """Filter clause that excludes soft-deleted notes."""
        return Note.deleted_at.is_(None)

    def _visibility_filter(self, user_id: uuid.UUID):
        """
        Filter clause: note is owned by user OR shared with user.
        Used in list/search queries.
        """
        return or_(
            Note.owner_id == user_id,
            Note.id.in_(
                select(SharedNote.note_id).where(SharedNote.shared_with_id == user_id)
            ),
        )

    # ── Queries ───────────────────────────────────────────────────────────────

    async def get_visible_by_id(self, note_id: uuid.UUID, user_id: uuid.UUID) -> Note | None:
        """
        Fetch a single note visible to the user (owner or shared).
        Returns None if not found OR if soft-deleted.
        """
        result = await self.session.execute(
            select(Note).where(
                and_(
                    Note.id == note_id,
                    self._active_note_filter(),
                    self._visibility_filter(user_id),
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_owned_by_id(self, note_id: uuid.UUID, user_id: uuid.UUID) -> Note | None:
        """Fetch a note only if the user is the owner."""
        result = await self.session.execute(
            select(Note).where(
                and_(
                    Note.id == note_id,
                    Note.owner_id == user_id,
                    self._active_note_filter(),
                )
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Note], int]:
        """
        Paginated list of all notes visible to a user (owned + shared).

        Returns:
            (notes, total_count)
        """
        base_filter = and_(self._active_note_filter(), self._visibility_filter(user_id))

        # Count query
        count_result = await self.session.execute(
            select(func.count()).select_from(Note).where(base_filter)
        )
        total = count_result.scalar_one()

        # Data query with pagination — pinned notes first
        offset = (page - 1) * page_size
        result = await self.session.execute(
            select(Note)
            .where(base_filter)
            .order_by(Note.is_pinned.desc(), Note.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        notes = list(result.scalars().all())
        return notes, total

    async def full_text_search(
        self,
        user_id: uuid.UUID,
        query: str,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Note], int]:
        """
        PostgreSQL full-text search across title + content.

        Uses to_tsvector / plainto_tsquery for case-insensitive,
        stemmed, multi-word search. The 'english' config handles
        stop words and stemming.
        """
        ts_query = func.plainto_tsquery("english", query)
        ts_vector = func.to_tsvector("english", func.coalesce(Note.title, "") + " " + func.coalesce(Note.content, ""))

        base_filter = and_(
            self._active_note_filter(),
            self._visibility_filter(user_id),
            ts_vector.op("@@")(ts_query),
        )

        count_result = await self.session.execute(
            select(func.count()).select_from(Note).where(base_filter)
        )
        total = count_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self.session.execute(
            select(Note)
            .where(base_filter)
            .order_by(
                # Rank by relevance — most relevant first
                func.ts_rank(ts_vector, ts_query).desc(),
                Note.updated_at.desc(),
            )
            .offset(offset)
            .limit(page_size)
        )
        notes = list(result.scalars().all())
        return notes, total

    # ── Mutations ─────────────────────────────────────────────────────────────

    async def create_note(self, owner_id: uuid.UUID, title: str, content: str | None, is_pinned: bool) -> Note:
        return await self.create(
            owner_id=owner_id,
            title=title,
            content=content,
            is_pinned=is_pinned,
        )

    async def soft_delete(self, note: Note) -> Note:
        """Mark a note as deleted without removing it from the DB."""
        note.deleted_at = datetime.now(timezone.utc)
        return await self.save(note)

    # ── Share operations ──────────────────────────────────────────────────────

    async def get_share(self, note_id: uuid.UUID, user_id: uuid.UUID) -> SharedNote | None:
        """Check if a specific note is shared with a specific user."""
        result = await self.session.execute(
            select(SharedNote).where(
                and_(
                    SharedNote.note_id == note_id,
                    SharedNote.shared_with_id == user_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def create_share(
        self,
        note_id: uuid.UUID,
        shared_with_id: uuid.UUID,
        permission: Permission,
    ) -> SharedNote:
        share = SharedNote(
            note_id=note_id,
            shared_with_id=shared_with_id,
            permission=permission,
        )
        self.session.add(share)
        await self.session.flush()
        await self.session.refresh(share)
        return share

    async def update_share_permission(self, share: SharedNote, permission: Permission) -> SharedNote:
        share.permission = permission
        return await self.save(share)

    async def get_share_permission(self, note_id: uuid.UUID, user_id: uuid.UUID) -> Permission | None:
        """Return the permission level for a user on a specific note, or None."""
        share = await self.get_share(note_id, user_id)
        return share.permission if share else None
