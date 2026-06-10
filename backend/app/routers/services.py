"""Service catalog endpoints."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .. import crud
from ..database import get_db
from ..schemas import ServiceCreate, ServiceRead

router = APIRouter(prefix="/api/services", tags=["services"])


@router.get("", response_model=List[ServiceRead])
async def list_services(db: AsyncSession = Depends(get_db)):
    return await crud.list_services(db)


@router.post("", response_model=ServiceRead, status_code=201)
async def create_service(payload: ServiceCreate, db: AsyncSession = Depends(get_db)):
    service = await crud.create_service(db, payload)
    read = ServiceRead.model_validate(service)
    read.open_incident_count = 0
    return read
