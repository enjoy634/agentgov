from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from ``AGENTGOV_*`` environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="AGENTGOV_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AgentGov"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./agentgov.db"
    auto_create_tables: bool = True
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=list)


@lru_cache
def get_settings() -> Settings:
    return Settings()
