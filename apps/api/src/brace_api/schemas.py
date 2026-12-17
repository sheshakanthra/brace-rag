"""Response models (Pydantic v2): the source of truth for the OpenAPI contract."""

from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from brace_api.errors import Lang
from brace_engine.evaluator import ReasonCode, Verdict
from brace_engine.facts import FactType, Period, Sensitivity
from brace_rag.answer.pipeline import AskReason, Mode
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
    # The person may share their (PII-scrubbed) question with feedback: STORE_QUESTION_TEXT.
    share_question: bool = False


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


# --------------------------------------------------------------------------- ask
class AskRequest(BaseModel):
    """``POST /v1/ask``."""

    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
    lang: Lang | None = Field(
        default=None, description="Answer language; default: the language of the question"
    )
    facts: dict[str, Any] = Field(
        default_factory=dict[str, Any],
        max_length=100,
        description="Facts the user confirmed. They go to the rules engine, never to an LLM",
    )
    scheme_ids: list[str] | None = Field(default=None, max_length=10)
    session_id: UUID | None = Field(default=None, description="Accepted, not stored")


class Citation(BaseModel):
    """Source ``[n]`` of an answer."""

    n: int
    chunk_id: str
    doc_id: str
    title: str
    published_on: date | None
    page: int
    section: str
    snippet: str
    url: str | None = Field(description="The official PDF at the cited page")


class CoveredScheme(BaseModel):
    """A scheme the corpus covers."""

    scheme_id: str
    name: LocalizedName


class AskVersions(BaseModel):
    """What the answer was made from."""

    corpus: str
    rules: str
    prompts: dict[str, int]
    thresholds: int


class AskResponse(BaseModel):
    """``POST /v1/ask``. ``answer_md`` is a checked answer when ``mode`` is ``answer``, otherwise a
    fixed message. Verdicts are in ``eligibility`` (from the rules engine) and nowhere else; ``[n]``
    in its texts points into that result's own ``cites``."""

    mode: Mode
    reason_code: AskReason | None
    lang: Lang
    answer_md: str
    citations: list[Citation]
    eligibility: list[SchemeResultOut]
    facts_used: dict[str, Any]
    proposed_facts: dict[str, Any] = Field(
        description="Facts the question seems to state: ask the user to confirm, then send as facts"
    )
    followup_questions: list[NextQuestion]
    sources_only: list[Citation]
    notes: list[str]
    covered_schemes: list[CoveredScheme]
    disclaimer: str
    trace_id: str
    versions: AskVersions


class SourceOut(BaseModel):
    """``GET /v1/sources/{chunk_id}``."""

    chunk_id: str
    doc_id: str
    title: LocalizedName
    published_on: date | None
    page_start: int
    page_end: int
    section: str
    text: str
    source_url: str | None
    page_url: str | None


class FeedbackRequest(BaseModel):
    """``POST /v1/feedback``."""

    model_config = ConfigDict(extra="forbid")

    trace_id: str = Field(pattern=r"^[A-Za-z0-9._-]{8,64}$")
    helpful: bool
    reason: Literal["wrong", "unclear", "missing", "other"] | None = None
    comment: str | None = Field(default=None, max_length=500)
    # Sent only when the person ticked "share my question"; stored (scrubbed) only if the server
    # allows it (STORE_QUESTION_TEXT).
    question: str | None = Field(default=None, max_length=1000)
