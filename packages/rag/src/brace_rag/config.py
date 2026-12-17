"""Typed loaders for versioned tunables in ``config/`` (thresholds are data, not code)."""

from datetime import date
from pathlib import Path
from typing import Literal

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
    # A named scheme with less source text than this is "thin": the answer must say what the
    # documents do not state (brace_rag.answer.coverage). 0 turns the check off.
    thin_scheme_tokens: int = Field(ge=0)


class Limits(_Strict):
    """Request limits."""

    question_max_chars: int = Field(gt=0)
    max_next_questions: int = Field(gt=0)


class Calibration(_Strict):
    """How ``tau_retrieval`` and ``final_k`` were chosen (``brace eval calibrate``, docs/06 §7)."""

    date: date
    split: Literal["dev"]
    n: int = Field(ge=0)
    objective: str
    value: float = Field(ge=0, le=1)
    harmful_rate: float | None = Field(default=None, ge=0, le=1)
    recall_at_5: float | None = Field(default=None, ge=0, le=1)
    report: str


class Thresholds(_Strict):
    """Schema of ``config/thresholds.yaml``. ``version`` is bumped whenever a value changes."""

    version: int = Field(ge=1)
    retrieval: RetrievalThresholds
    abstention: AbstentionThresholds
    generation: GenerationThresholds
    limits: Limits
    calibration: Calibration | None = None


def load_thresholds(path: Path) -> Thresholds:
    """Read and validate ``config/thresholds.yaml``.

    Raises ``pydantic.ValidationError`` on unknown keys or out-of-range values.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Thresholds.model_validate(raw)


# --------------------------------------------------------------------------- lexicons
Phrases = tuple[str, ...]


class NumericCue(_Strict):
    """How the user's words state a number. See ``config/fact_lexicon.yaml``."""

    patterns: Phrases = ()
    requires: tuple[Phrases, ...] = ()
    forbids: Phrases = ()


class FactLexicon(_Strict):
    """Schema of ``config/fact_lexicon.yaml``."""

    version: int = Field(ge=1)
    speaker: Phrases
    relatives: Phrases = ()
    negation: Phrases
    topic: Phrases
    numeric: dict[str, NumericCue]
    values: dict[str, dict[str, Phrases]]


class IntentLexicon(_Strict):
    """Schema of ``config/intent_lexicon.yaml``. Order of ``intents`` is priority."""

    version: int = Field(ge=1)
    intents: dict[str, Phrases]
    tanglish: Phrases


class GuardLexicon(_Strict):
    """Schema of ``config/guard_lexicon.yaml``."""

    version: int = Field(ge=1)
    eligible: Phrases
    not_eligible: Phrases
    one_eligible: str
    one_not_eligible: str
    says_yes: str
    says_no: str
    applies_condition: Phrases
    instructions: Phrases
    promise: Phrases
    intermediary: Phrases
    not_stated: Phrases
    thin_purpose: Phrases


class Lexicons(_Strict):
    """Every lexicon the answer pipeline uses."""

    facts: FactLexicon
    intents: IntentLexicon
    guards: GuardLexicon


def load_lexicons(config_dir: Path) -> Lexicons:
    """Read the three lexicons from ``config/`` (raises on a missing or invalid file)."""

    def read(name: str) -> object:
        return yaml.safe_load((config_dir / name).read_text(encoding="utf-8"))

    return Lexicons.model_validate(
        {
            "facts": read("fact_lexicon.yaml"),
            "intents": read("intent_lexicon.yaml"),
            "guards": read("guard_lexicon.yaml"),
        }
    )
