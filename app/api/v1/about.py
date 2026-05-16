"""
About endpoint — returns owner info and feature highlights.
"""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import settings

router = APIRouter(tags=["Meta"])


class FeatureDetails(BaseModel):
    full_text_search: str
    soft_delete: str
    rate_limiting: str


class AboutResponse(BaseModel):
    name: str
    email: str
    my_features: FeatureDetails


@router.get(
    "/about",
    response_model=AboutResponse,
    summary="About this API",
    description="Returns owner information and a description of implemented extra features.",
)
async def about() -> AboutResponse:
    return AboutResponse(
        name=settings.OWNER_NAME,
        email=settings.OWNER_EMAIL,
        my_features=FeatureDetails(
            full_text_search=(
                "PostgreSQL full-text search using plainto_tsquery on title + content. "
                "Case-insensitive, multi-word, relevance-ranked. Available at GET /notes/search?q=..."
            ),
            soft_delete=(
                "Notes are never hard-deleted. DELETE sets a deleted_at timestamp. "
                "All active queries filter deleted_at IS NULL. Data is fully recoverable."
            ),
            rate_limiting=(
                "slowapi middleware limits POST /auth/register and POST /auth/login "
                "to 5 requests/minute per IP to protect against brute-force attacks."
            ),
        ),
    )
