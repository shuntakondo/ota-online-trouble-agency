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

    # ----- AI provider (pluggable) -----------------------------------------
    # "ollama"    -> free, local, no API key (default). Runs on your machine.
    # "openai"    -> any OpenAI-compatible API (Groq / OpenRouter / Gemini / Together / ...).
    # "anthropic" -> Claude via the Anthropic SDK.
    ai_provider: str = "ollama"

    # Ollama (local, OpenAI-compatible endpoint).
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2"

    # OpenAI-compatible provider (free tiers: Groq, OpenRouter, Gemini, ...).
    # Example (Groq):    OPENAI_BASE_URL=https://api.groq.com/openai/v1
    #                    OPENAI_MODEL=llama-3.3-70b-versatile
    openai_base_url: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"

    # Anthropic / Claude (optional).
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-opus-4-8"

    # Comma-separated CORS origins.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    seed_on_startup: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        if self.ai_provider == "ollama":
            return True  # local, no key required (server assumed running)
        if self.ai_provider == "openai":
            return bool(self.openai_api_key)
        if self.ai_provider == "anthropic":
            return bool(self.anthropic_api_key)
        return False

    @property
    def ai_model(self) -> str:
        if self.ai_provider == "ollama":
            return self.ollama_model
        if self.ai_provider == "openai":
            return self.openai_model
        if self.ai_provider == "anthropic":
            return self.anthropic_model
        return "unknown"


@lru_cache
def get_settings() -> Settings:
    return Settings()
