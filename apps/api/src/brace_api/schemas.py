"""Response models (Pydantic v2): the source of truth for the OpenAPI contract."""

from typing import Literal

from pydantic import BaseModel, Field

CheckState = Literal["ok", "fail", "skipped"]


class HealthResponse(BaseModel):
    """Liveness: the process is up."""

    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    """Readiness: dependencies are reachable (later phases add models, rules and index)."""

    status: Literal["ready"] = "ready"
    checks: dict[str, CheckState]


class Features(BaseModel):
    """Runtime feature flags read by the web app (no rebuild needed)."""

    streaming: bool
    voice: bool = False


class EvalSummary(BaseModel):
    """Latest official eval numbers (Phase 06)."""

    date: str
    n_test: int
    recall_at_5: float
    faithfulness: float
    abstention_accuracy: float


class MetaResponse(BaseModel):
    """``GET /v1/meta``: versions, features, latest eval summary (docs/08-API-CONTRACT.md)."""

    corpus_version: str
    corpus_updated_on: str | None = None
    rules_version: str
    index: str
    models: dict[str, str]
    llm: dict[str, str] = Field(default_factory=dict[str, str])
    prompt_versions: dict[str, int] = Field(default_factory=dict[str, int])
    thresholds_version: int | Literal["dev"]
    features: Features
    eval: EvalSummary | None = None
