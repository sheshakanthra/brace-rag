"""Runtime settings from the environment and ``.env`` (documented in ``.env.example``).

Tunables (thresholds, k, weights) live in versioned ``config/*.yaml``, not here.
"""

from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """API settings. Unknown keys in the environment are ignored (other components own them)."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", frozen=True
    )

    app_env: Literal["dev", "test", "prod"] = "dev"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list[str])

    rules_dir: str = "rules"
    manifest_path: str = "data/manifest.yaml"
    thresholds_path: str = "config/thresholds.yaml"

    qdrant_url: str | None = None
    qdrant_path: str | None = None
    qdrant_alias: str = "chunks"
    # The data/index artifact to serve: loaded into Qdrant at start-up when the alias points
    # elsewhere (docs/10 §6). Empty: use whatever the alias points at (local dev).
    index_dir: str = ""

    embed_model: str = "BAAI/bge-m3"

    llm_enabled: bool = True
    streaming_enabled: bool = True
    store_question_text: bool = False
    sqlite_path: str = "var/brace.sqlite"

    api_max_body_bytes: int = Field(default=16_384, ge=1024)
    # One question may take this long in all (LLM calls have their own, shorter timeouts); then 504.
    ask_timeout_s: float = Field(default=30.0, gt=0)
    # Threads for model work (query embedding, retrieval, guards). One keeps the 2-CPU VM from
    # thrashing, and a question that times out while queued never starts its work (ADR-046).
    inference_workers: int = Field(default=1, ge=1, le=8)
    rate_limit_default: str = "60/minute"
    rate_limit_ask: str = "10/minute;100/day"
    rate_limit_sources: str = "120/minute"
    rate_limit_feedback: str = "30/minute"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Accept ``CORS_ORIGINS=a,b`` as well as a list."""
        if isinstance(value, str):
            return [o.strip() for o in value.split(",") if o.strip()]
        return value

    @field_validator("qdrant_url", "qdrant_path", mode="before")
    @classmethod
    def _blank_is_none(cls, value: object) -> object:
        """Treat ``QDRANT_URL=`` (empty) as unset."""
        if isinstance(value, str) and not value.strip():
            return None
        return value
