"""Application configuration, loaded from environment / .env file."""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "OTA — Online Trouble Agency"
    app_version: str = "0.1.0"

    # Database. SQLite by default so the project runs with zero setup;
    # swap for Postgres in production via DATABASE_URL.
    database_url: str = "sqlite+aiosqlite:///./ota.db"

    # Anthropic / Claude. Optional — AI features degrade gracefully when absent.
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-fable-5"

    # Comma-separated CORS origins.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    seed_on_startup: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
