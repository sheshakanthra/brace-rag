"""Response models (Pydantic v2): the source of truth for the OpenAPI contract."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from brace_api.errors import Lang
from brace_engine.evaluator import ReasonCode, Verdict
from brace_engine.facts import FactType, Period, Sensitivity
from brace_rag.corpus.registry import BeneficiaryTag, Category, Level, SchemeStatus

CheckState = Literal["ok", "fail", "skipped"]


class HealthResponse(BaseModel):
    """Liveness: the process is up."""

    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    """Readiness: dependencies are reachable (later phases add models and index)."""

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


# --------------------------------------------------------------------------- shared
class LocalizedName(BaseModel):
    """A name in both languages (``ta`` is null until read from the Tamil edition)."""

    en: str
    ta: str | None = None


class CiteOut(BaseModel):
    """A numbered citation: ``[n]`` in the text points here."""

    n: int
    doc_id: str
    page: int
    quote: str
    url: str | None = Field(description="The official PDF at the cited page")


class TextWithCite(BaseModel):
    """One cited sentence."""

    text: str
    cite_n: int


# --------------------------------------------------------------------------- GET /v1/facts
class FactOption(BaseModel):
    """One choice of an enum fact."""

    value: str
    label: str


class FactOut(BaseModel):
    """One fact the wizard can ask about."""

    fact_id: str
    type: FactType
    label: str
    question: str
    why: str
    sensitivity: Sensitivity
    min: float | None = None
    max: float | None = None
    unit: str | None = None
    period: Period | None = None
    values: list[FactOption] | None = None


class FactsResponse(BaseModel):
    """``GET /v1/facts``."""

    version: int
    facts: list[FactOut]


# --------------------------------------------------------------------------- evaluate
class EvaluateRequest(BaseModel):
    """``POST /v1/eligibility/evaluate``: what the person told us so far."""

    model_config = ConfigDict(extra="forbid")

    facts: dict[str, Any] = Field(default_factory=dict[str, Any], max_length=100)
    scheme_ids: list[str] | None = Field(default=None, max_length=100)
    as_of: date | None = Field(default=None, description="Defaults to today in India")
    lang: Lang = "ta"
    asked: list[str] = Field(default_factory=list[str], max_length=100)
    declined: list[str] = Field(default_factory=list[str], max_length=100)


class FailedCondition(BaseModel):
    """A condition the person does not meet."""

    fact_id: str
    text: str
    cite_n: int | None


class Benefit(TextWithCite):
    """What the scheme gives."""


class SchemeResultOut(BaseModel):
    """The engine's answer for one scheme."""

    scheme_id: str
    name: LocalizedName
    verdict: Verdict
    reason_code: ReasonCode | None
    reasons: list[str]
    missing_facts: list[str]
    failed_conditions: list[FailedCondition]
    cites: list[CiteOut]
    benefit: Benefit | None


class EvaluationSummary(BaseModel):
    """How many schemes got each verdict (``maybe`` = UNKNOWN)."""

    eligible: int
    maybe: int
    not_eligible: int


class NextQuestion(BaseModel):
    """A fact worth asking for next."""

    fact_id: str
    question: str
    why: str


class EvaluateResponse(BaseModel):
    """``POST /v1/eligibility/evaluate``."""

    results: list[SchemeResultOut]
    summary: EvaluationSummary
    next_questions: list[NextQuestion]
    facts_used: dict[str, Any]
    as_of: date
    rules_version: str


# --------------------------------------------------------------------------- schemes
class SchemeListItem(BaseModel):
    """One row of the scheme directory."""

    scheme_id: str
    name: LocalizedName
    department: LocalizedName
    level: Level
    categories: list[Category]
    tags: list[BeneficiaryTag]
    scheme_status: SchemeStatus
    rule_verified: bool = Field(description="False: the engine always answers RULE_UNVERIFIED")


class SchemeListResponse(BaseModel):
    """``GET /v1/schemes``."""

    schemes: list[SchemeListItem]
    total: int
    rules_version: str


class RuleNode(BaseModel):
    """A readable rule node: a group (all / any / not) or a leaf (cond / unclear)."""

    kind: Literal["all", "any", "not", "cond", "unclear"]
    text: str
    cite_n: int | None = None
    children: list["RuleNode"] = Field(default_factory=list["RuleNode"])


class RuleOut(BaseModel):
    """A verified rule as readable text."""

    version: int
    verified_on: date | None
    eligibility: RuleNode
    exclusions: RuleNode | None


class SchemeDisplay(BaseModel):
    """Cited scheme-page content."""

    benefit: TextWithCite | None
    documents: list[TextWithCite]
    how_to_apply: TextWithCite | None


class SchemeDocument(BaseModel):
    """An official source document."""

    doc_id: str
    title: LocalizedName
    lang: str
    url: str


class SchemeDetail(SchemeListItem):
    """``GET /v1/schemes/{scheme_id}``. ``rule`` and ``display`` stay null until a human verifies
    the rule; ``notice`` then says so."""

    rule: RuleOut | None
    display: SchemeDisplay | None
    notice: str | None
    cites: list[CiteOut]
    documents: list[SchemeDocument]
    rules_version: str
