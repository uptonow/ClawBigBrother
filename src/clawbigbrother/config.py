"""Pydantic settings and configuration."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="CLAWBB_",
        extra="ignore",
    )

    # App
    app_name: str = Field(default="ClawBigBrother", description="Application name")
    debug: bool = Field(default=False, description="Debug mode")

    # Server
    host: str = Field(default="0.0.0.0", description="Bind host")
    port: int = Field(default=8000, description="Bind port")

    # Postgres
    database_url: str = Field(
        default="postgresql+asyncpg://clawbb:clawbb@localhost:5432/clawbb",
        description="Async Postgres URL",
    )
    database_url_sync: str = Field(
        default="postgresql://clawbb:clawbb@localhost:5432/clawbb",
        description="Sync Postgres URL for Alembic/migrations",
    )

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis URL")
    redis_stream_events: str = Field(
        default="clawbb.events", description="Redis stream name for events"
    )
    redis_stream_consumer_group: str = Field(
        default="clawbb-workers", description="Consumer group name"
    )

    # Policy
    policies_path: Path = Field(
        default=Path("config/policies.yaml"), description="Path to YAML policies"
    )
    workspace_watch_path: Path = Field(
        default=Path("workspace"), description="Directory to watch for file events"
    )
    risk_hold_threshold: int = Field(
        default=50, ge=0, le=100, description="Risk score above which to HOLD"
    )
    rate_limit_window_seconds: int = Field(default=60, description="Rate limit window")
    rate_limit_max_per_window: int = Field(default=100, description="Max actions per window")

    # Logging
    log_level: str = Field(default="INFO", description="Log level")
    log_json: bool = Field(default=True, description="Use JSON structured logs")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
