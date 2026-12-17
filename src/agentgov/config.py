from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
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
    log_format: Literal["text", "json"] = "text"
    # OpenTelemetry tracing: JSONL sink by default, OTLP/Langfuse when configured.
    tracing_enabled: bool = False
    trace_file: str = "./data/traces.jsonl"
    cors_origins: list[str] = Field(default_factory=list)
    runtime_backend: Literal["sdk", "fake"] = "sdk"
    # Test/fault-injection hook: delay the deterministic fake runtime between user and
    # agent messages so a session stays active long enough to kill/restart a server.
    fake_runtime_delay_seconds: float = Field(default=0.0, ge=0)
    # Sandboxed sessions run the SDK agent server in a Docker container. Docker
    # must be running and its CLI on PATH; the image must match the SDK version.
    sandbox_enabled: bool = False
    sandbox_image: str = "ghcr.io/openhands/agent-server:1.69.0-python"
    workspace_root: str = "./data/workspaces"
    state_root: str = "./data/sessions"
    reports_root: str = "./reports"
    # Optional SDK LLM-summarizing condenser trigger; None disables compaction.
    context_compaction_max_events: int | None = Field(default=None, ge=8)
    # Required for project management and API-key bootstrap; never committed.
    admin_api_key: SecretStr | None = None
    # Optional bearer token for the Prometheus scrape endpoint. When unset, /metrics
    # remains open for local development; bind the gateway to a trusted network.
    metrics_token: SecretStr | None = None


class LlmSettings(BaseSettings):
    """Model credentials for the OpenHands SDK runtime, read from the same .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    model: str | None = Field(default=None, validation_alias="LLM_MODEL")
    api_key: SecretStr | None = Field(default=None, validation_alias="LLM_API_KEY")
    base_url: str | None = Field(default=None, validation_alias="LLM_BASE_URL")


@lru_cache
def get_settings() -> Settings:
    return Settings()
