from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.shared_note import SharedNote


class Note(UUIDMixin, TimestampMixin, Base):
    """
    A user-created note with soft-delete support.

    soft delete: setting `deleted_at` hides the note from all normal queries.
    Full-text search is handled at the query level using PostgreSQL's
    `to_tsvector` function rather than a persisted column, avoiding
    synchronisation issues and keeping the model clean.
    """
    __tablename__ = "notes"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_pinned: Mapped[bool] = mapped_column(default=False, nullable=False)

    # Soft delete: NULL means active; a timestamp marks deletion
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="notes", lazy="selectin")
    shares: Mapped[list["SharedNote"]] = relationship(
        "SharedNote",
        back_populates="note",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Compound index: owner + soft-delete — covers the most common query pattern
    __table_args__ = (
        Index("ix_notes_owner_deleted", "owner_id", "deleted_at"),
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def __repr__(self) -> str:
        return f"<Note id={self.id} title={self.title!r} owner={self.owner_id}>"
