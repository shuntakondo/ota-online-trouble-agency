"""FastAPI application entrypoint for the OTA backend."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401 — ensure models are registered with the metadata
from .config import get_settings
from .database import Base, SessionLocal, engine
from .routers import ai_routes, incidents, services, stats
from .seed import seed_if_empty

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables (idempotent). For Postgres in production, prefer Alembic
    # migrations — create_all is used here to keep the demo zero-setup.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    if settings.seed_on_startup:
        async with SessionLocal() as db:
            await seed_if_empty(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "OTA — Online Trouble Agency. An incident-response operations platform with "
        "AI triage, an AI copilot, and automated postmortems powered by Claude."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(incidents.router)
app.include_router(services.router)
app.include_router(stats.router)
app.include_router(ai_routes.router)


@app.get("/api/health", tags=["meta"])
async def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "ai_enabled": settings.ai_enabled,
        "ai_provider": settings.ai_provider,
        "model": settings.ai_model,
    }


@app.get("/", tags=["meta"])
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/health",
    }
