"""
Aggregate all v1 routers into a single APIRouter.
Imported by main.py.
"""
from fastapi import APIRouter

from app.api.v1.about import router as about_router
from app.api.v1.auth import router as auth_router
from app.api.v1.notes import router as notes_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(notes_router)
api_router.include_router(about_router)
