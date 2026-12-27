"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with safe zero-cost local defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ScholarScout AI"
    app_env: Literal["development", "staging", "production"] = "development"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"

    backend_host: str = "127.0.0.1"
    backend_port: int = Field(default=8000, ge=1, le=65535)

    # Comma-separated origins (or list via env). Wildcards are disallowed with credentials.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database (Phase 2 — portable PostgreSQL / Supabase Free)
    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # Local AI / Ollama (Phase 3 — CPU-only, 16 GB RAM optimized)
    ollama_enabled: bool = False
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b-instruct-q4_K_M"
    ollama_num_ctx: int = Field(default=2048, ge=512, le=8192)
    ollama_max_concurrency: int = Field(default=1, ge=1, le=4)
    ollama_request_timeout_seconds: int = Field(default=60, ge=5, le=300)
    ollama_max_prompt_chars: int = Field(default=4000, ge=256, le=16000)
    ollama_max_response_tokens: int = Field(default=512, ge=64, le=2048)

    # Local embeddings (Phase 6)
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_batch_size: int = Field(default=8, ge=1, le=64)

    # Security / rate limiting (Phase 2 / Phase 10)
    rate_limit_requests_per_minute: int = Field(default=30, ge=1, le=600)
    llm_rate_limit_per_minute: int = Field(default=5, ge=1, le=60)

    # Background scheduler & research (Phase 5 / Phase 8)
    scheduler_enabled: bool = False
    research_timeout_seconds: int = Field(default=15, ge=3, le=60)
    research_user_agent: str = "ScholarScoutAI/0.1 (+respectful-official-source-checker)"
    playwright_max_concurrency: int = Field(default=1, ge=1, le=2)

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard_in_production(cls, value: str) -> str:
        return value.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        # Never allow bare '*' alongside allow_credentials=True.
        return [o for o in origins if o != "*"]

    @property
    def database_configured(self) -> bool:
        return bool(self.database_url.strip())

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_anon_key.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
