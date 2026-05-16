"""
Models package — import all models here so Alembic's env.py
can discover them via Base.metadata.
"""
from app.models.base import Base
from app.models.note import Note
from app.models.shared_note import Permission, SharedNote
from app.models.user import User

__all__ = ["Base", "User", "Note", "SharedNote", "Permission"]
