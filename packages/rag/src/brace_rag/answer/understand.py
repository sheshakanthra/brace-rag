"""Query understanding (docs/05-RAG-PIPELINE.md §7): intent, language and search variants.

A fast LLM reads the PII-scrubbed question. Without an LLM, :func:`heuristic` reads the script and a
keyword lexicon. Nothing here decides eligibility: ``proposed_facts`` go through
:mod:`brace_rag.answer.grounding` first.
"""

import unicodedata
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from brace_engine.facts import FactsRegistry
from brace_rag.answer.words import LATIN, TAMIL, has_any, tokens
from brace_rag.config import IntentLexicon
from brace_rag.llm import LLM, LLMError, Prompt, load_prompt
from brace_rag.pii import Scrubbed

Lang = Literal["ta", "en"]
InputLang = Literal["ta", "en", "mixed"]
Script = Literal["tamil", "latin", "mixed"]
Intent = Literal[
    "scheme_info",
    "eligibility",
    "documents",
    "application_process",
    "benefit_amount",
    "comparison",
    "out_of_scope",
    "decision_request",
    "greeting",
]
MAX_QUERY_CHARS = 500
HEURISTIC_CONFIDENCE = 0.5


class UnderstandReply(BaseModel):
    """What the LLM must return. Both search variants are mandatory, so a Tanglish question always
    ends up with a Tamil-script and an English query."""

    model_config = ConfigDict(extra="ignore")

    lang: InputLang
    intent: Intent
    scheme_mentions: list[str] = Field(default_factory=list, max_length=10)
    proposed_facts: dict[str, Any] = Field(default_factory=dict, max_length=60)
    query_en: str = Field(min_length=1, max_length=MAX_QUERY_CHARS)
    query_ta: str = Field(min_length=1, max_length=MAX_QUERY_CHARS)
    needs_eligibility: bool
    asks_rule: bool = False
    confidence: float = Field(ge=0, le=1)

    @field_validator("query_en")
    @classmethod
    def _english(cls, value: str) -> str:
        if len(TAMIL.findall(value)) > len(LATIN.findall(value)) or not LATIN.search(value):
            raise ValueError("query_en must be written in English")
        return value

    @field_validator("query_ta")
    @classmethod
    def _tamil(cls, value: str) -> str:
        if len(TAMIL.findall(value)) < len(LATIN.findall(value)) or not TAMIL.search(value):
            raise ValueError("query_ta must be written in Tamil script, not English letters")
        return value


class Understanding(BaseModel):
    """The question, understood."""

    model_config = ConfigDict(frozen=True)

    lang: InputLang
    script: Script
    intent: Intent
    scheme_mentions: tuple[str, ...] = ()
    proposed_facts: dict[str, Any] = Field(default_factory=dict)
    query_en: str | None = None
    query_ta: str | None = None
    needs_eligibility: bool
    # An eligibility question that asks what a rule says ("who counts as family?", the rule for
    # transgender students): answered with that rule when the engine cannot decide yet.
    asks_rule: bool = False
    confidence: float
    source: Literal["llm", "heuristic"]

    @property
    def answer_lang(self) -> Lang:
        """Tanglish gets a Tamil-script answer."""
        return "en" if self.lang == "en" else "ta"


def detect_script(text: str) -> Script:
    """``tamil`` / ``latin`` / ``mixed`` from the letters used."""
    tamil, latin = bool(TAMIL.search(text)), bool(LATIN.search(text))
    if tamil and latin:
        return "mixed"
    return "tamil" if tamil else "latin"


def detect_lang(text: str, lexicon: IntentLexicon) -> InputLang:
    """Language without an LLM: Latin letters with a Tanglish word are ``mixed``."""
    script = detect_script(text)
    if script == "latin":
        return "mixed" if has_any(tokens(text), lexicon.tanglish) else "en"
    return "ta" if script == "tamil" else "mixed"


def heuristic(question: Scrubbed, lexicon: IntentLexicon) -> Understanding:
    """Understanding without an LLM: keywords, the original question only, no facts."""
    words = tokens(question)
    intent: Any = next(
        (name for name, phrases in lexicon.intents.items() if has_any(words, phrases)),
        "scheme_info",
    )
    if intent == "greeting" and len(words) > 4:
        intent = "scheme_info"  # "hello, ..." followed by a question
    return Understanding(
        lang=detect_lang(question, lexicon),
        script=detect_script(question),
        intent=intent,
        needs_eligibility=intent == "eligibility",
        confidence=HEURISTIC_CONFIDENCE,
        source="heuristic",
    )


def facts_text(facts: FactsRegistry) -> str:
    """The facts list for the prompt."""
    lines: list[str] = []
    for fact_id, f in facts.facts.items():
        detail = f.type if not f.values else f"{f.type}: {' | '.join(f.values)}"
        detail += f", {f.period}" if f.period else ""
        lines.append(f"- {fact_id} ({detail}): {f.label.en}")
    return "\n".join(lines)


def understand_prompt(facts: FactsRegistry) -> Prompt:
    """The prompt with its facts list."""
    return load_prompt("understand").fill(facts=facts_text(facts))


def wrap_question(question: Scrubbed) -> str:
    """The question inside tags it cannot close."""
    safe = question.replace("<", "(").replace(">", ")")
    return f"<question>{safe}</question>"


def understand(
    question: Scrubbed, llm: LLM, prompt: Prompt, lexicon: IntentLexicon
) -> Understanding:
    """Understand ``question`` with the LLM, or with :func:`heuristic` when no LLM answers."""
    try:
        reply = llm.complete_json(prompt, wrap_question(question), UnderstandReply).value
    except LLMError:
        return heuristic(question, lexicon)
    eligibility = reply.needs_eligibility and reply.intent == "eligibility"
    return Understanding(
        lang=reply.lang,
        script=detect_script(question),
        intent=reply.intent,
        scheme_mentions=tuple(m.strip() for m in reply.scheme_mentions if m.strip()),
        proposed_facts=reply.proposed_facts,
        query_en=unicodedata.normalize("NFC", reply.query_en),
        query_ta=unicodedata.normalize("NFC", reply.query_ta),
        # Only an eligibility question gets verdicts: "How do I claim it?" with needs_eligibility
        # set would otherwise run the engine and ask for facts instead of saying how to apply.
        needs_eligibility=eligibility,
        asks_rule=eligibility and reply.asks_rule,
        confidence=reply.confidence,
        source="llm",
    )
