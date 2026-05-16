from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.note import Note
    from app.models.user import User


class Permission(str, enum.Enum):
    """Granular access control for shared notes."""
    read = "read"
    write = "write"


class SharedNote(UUIDMixin, TimestampMixin, Base):
    """
    Association between a Note and the User it is shared with.

    Uniqueness constraint ensures a note cannot be shared with the same user twice.
    Permission can be 'read' (view-only) or 'write' (can update).
    """
    __tablename__ = "shared_notes"

    note_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("notes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    shared_with_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    permission: Mapped[Permission] = mapped_column(
        Enum(Permission, name="permission_enum"),
        default=Permission.read,
        nullable=False,
    )

    # Relationships
    note: Mapped["Note"] = relationship("Note", back_populates="shares", lazy="selectin")
    shared_with: Mapped["User"] = relationship("User", back_populates="shared_notes", lazy="selectin")

    __table_args__ = (
        # A note can only be shared once per user
        UniqueConstraint("note_id", "shared_with_id", name="uq_shared_notes_note_user"),
        Index("ix_shared_notes_user", "shared_with_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<SharedNote note={self.note_id} shared_with={self.shared_with_id} "
            f"permission={self.permission}>"
        )
