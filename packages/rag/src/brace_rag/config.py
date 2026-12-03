"""Typed loaders for versioned tunables in ``config/`` (thresholds are data, not code)."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RetrievalThresholds(_Strict):
    """Hybrid retrieval knobs (``docs/05-RAG-PIPELINE.md`` §7)."""

    prefetch_dense: int = Field(gt=0)
    prefetch_sparse: int = Field(gt=0)
    fused_k: int = Field(gt=0)
    final_k: int = Field(gt=0)
    max_chunks_per_doc: int = Field(gt=0)
    section_boost: float = Field(ge=0)
    scheme_filter_min_confidence: float = Field(ge=0, le=1)


class AbstentionThresholds(_Strict):
    """Deterministic abstention triggers (``docs/05-RAG-PIPELINE.md`` §8)."""

    tau_retrieval: float = Field(ge=0, le=1)
    out_of_scope_min_confidence: float = Field(ge=0, le=1)


class MaxAnswerChars(_Strict):
    """Per-language answer length caps."""

    ta: int = Field(gt=0)
    en: int = Field(gt=0)


class GenerationThresholds(_Strict):
    """Answer generation knobs (``docs/05-RAG-PIPELINE.md`` §9)."""

    temperature: float = Field(ge=0, le=2)
    max_regenerations: int = Field(ge=0)
    max_answer_chars: MaxAnswerChars


class Limits(_Strict):
    """Request limits."""

    question_max_chars: int = Field(gt=0)
    max_next_questions: int = Field(gt=0)


class Thresholds(_Strict):
    """Schema of ``config/thresholds.yaml``. ``version`` is bumped whenever a value changes."""

    version: int = Field(ge=1)
    retrieval: RetrievalThresholds
    abstention: AbstentionThresholds
    generation: GenerationThresholds
    limits: Limits


def load_thresholds(path: Path) -> Thresholds:
    """Read and validate ``config/thresholds.yaml``.

    Raises ``pydantic.ValidationError`` on unknown keys or out-of-range values.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Thresholds.model_validate(raw)
