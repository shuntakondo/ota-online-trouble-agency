"""Dashboard metrics endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import crud
from ..config import get_settings
from ..database import get_db
from ..schemas import StatsResponse

router = APIRouter(prefix="/api/stats", tags=["stats"])
settings = get_settings()


@router.get("", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    return await crud.compute_stats(db, ai_enabled=settings.ai_enabled)
