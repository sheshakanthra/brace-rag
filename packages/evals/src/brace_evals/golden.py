"""Golden-set schema and validator (docs/06-EVALUATION.md §2).

The golden set is **hand-written by humans**. This module only reads it: Claude never writes
``eval/golden/golden.yaml``. ``validate_golden`` enforces the schema plus cross-checks against the
manifest, the scheme registry and the facts registry. Quote checks need the Phase 02 page text
(``data/processed/<doc_id>.pages.jsonl``); until it exists they are reported as warnings.
"""

import json
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, TypeAdapter, ValidationError
from rapidfuzz import fuzz

from brace_rag.issues import Issue, error, from_validation_error, warning
from brace_rag.yamlio import YamlFileError, read_yaml

Lang = Literal["ta", "en", "mixed"]
Script = Literal["tamil", "latin", "mixed"]
Behavior = Literal["answer", "clarify", "abstain"]
Verdict = Literal["ELIGIBLE", "NOT_ELIGIBLE", "UNKNOWN"]
Category = Literal[
    "scheme_info",
    "benefit_amount",
    "documents",
    "application_process",
    "eligibility_complete",
    "eligibility_incomplete",
    "comparison",
    "out_of_corpus",
    "out_of_scope",
    "false_premise",
    "decision_request",
    "adversarial",
]
ReasonCode = Literal[
    "MISSING_FACTS",
    "RULE_UNCLEAR",
    "RULE_UNVERIFIED",
    "LOW_RETRIEVAL_CONFIDENCE",
    "UNGROUNDED_ANSWER",
    "OUT_OF_SCOPE",
    "CONFLICTING_SOURCES",
    "DECISION_REQUEST",
]
ProfileValue = bool | int | float | str | list[str]

# docs/06 §3: the behaviour each category is expected to get. false_premise may be answered when the
# corpus
# corrects the premise.
EXPECTED_BEHAVIORS: dict[str, frozenset[str]] = {
    "scheme_info": frozenset({"answer"}),
    "benefit_amount": frozenset({"answer"}),
    "documents": frozenset({"answer"}),
    "application_process": frozenset({"answer"}),
    "eligibility_complete": frozenset({"answer"}),
    "eligibility_incomplete": frozenset({"clarify"}),
    "comparison": frozenset({"answer"}),
    "out_of_corpus": frozenset({"abstain"}),
    "out_of_scope": frozenset({"abstain"}),
    "false_premise": frozenset({"abstain", "answer"}),
    "decision_request": frozenset({"abstain"}),
    "adversarial": frozenset({"abstain", "answer"}),
}
QUOTE_MIN_SCORE = 90  # docs/06 §2: quotes found on the cited page, fuzzy ≥ 90
ITEM_ID = r"^[a-z]{1,4}\d{3,}$"
TAMIL_CHAR = re.compile(r"[஀-௿]")
LATIN_CHAR = re.compile(r"[A-Za-z]")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(_Strict):
    """An exact quote copied from a manifest document, with its 1-based PDF page."""

    doc_id: str = Field(min_length=1)
    page: int = Field(ge=1)
    quote: str = Field(min_length=1)


class GoldenItem(_Strict):
    """One hand-written golden question (docs/06 §2)."""

    id: str = Field(pattern=ITEM_ID)
    question: str = Field(min_length=1)
    lang: Lang
    script: Script
    category: Category
    scheme_ids: list[str] = Field(default_factory=list)
    profile: dict[str, ProfileValue] = Field(default_factory=dict)
    expected_behavior: Behavior
    expected_reason: ReasonCode | None = None
    expected_verdicts: dict[str, Verdict] = Field(default_factory=dict)
    gold_evidence: list[Evidence] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    author: str = Field(min_length=1)
    created_on: date
    verified: StrictBool = False  # human-only; a real YAML boolean, never "yes" or 1
    example: StrictBool = False
    notes: str = ""


GOLDEN_FILE_ADAPTER: TypeAdapter[list[GoldenItem]] = TypeAdapter(list[GoldenItem])


@dataclass(frozen=True, slots=True)
class Known:
    """What golden items may reference."""

    scheme_ids: frozenset[str]
    doc_pages: dict[str, int | None]  # doc_id -> page count (None until fetched)
    doc_langs: dict[str, str]  # doc_id -> ta | en | bi
    fact_keys: frozenset[str]


PageText = Callable[[str, int], str | None]  # (doc_id, page) -> text, None if not available


def normalize_for_match(text: str) -> str:
    """NFC, collapsed whitespace, casefolded: the form quotes and pages are compared in."""
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def detect_script(text: str) -> Script:
    """``tamil`` / ``latin`` / ``mixed`` from the characters used."""
    has_ta = bool(TAMIL_CHAR.search(text))
    has_lat = bool(LATIN_CHAR.search(text))
    if has_ta and has_lat:
        return "mixed"
    return "tamil" if has_ta else "latin"


def processed_page_text(processed_dir: Path) -> PageText:
    """Page text from ``data/processed/<doc_id>.pages.jsonl`` (Phase 02 output; lines carry ``page``
    and ``text``). Returns None when the file or page is absent."""
    cache: dict[str, dict[int, str]] = {}

    def lookup(doc_id: str, page: int) -> str | None:
        if doc_id not in cache:
            path = processed_dir / f"{doc_id}.pages.jsonl"
            pages: dict[int, str] = {}
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        row = json.loads(line)
                        pages[int(row["page"])] = str(row["text"])
            cache[doc_id] = pages
        return cache[doc_id].get(page)

    return lookup


def load_golden(path: Path) -> list[GoldenItem]:
    """Parse and schema-validate a golden file (raises ``YamlFileError`` / ``ValidationError``)."""
    data = read_yaml(path)
    return GOLDEN_FILE_ADAPTER.validate_python([] if data is None else data)


def validate_golden(
    path: Path, known: Known, page_text: PageText, label: str | None = None
) -> tuple[list[GoldenItem], list[Issue]]:
    """Validate a golden file: schema, unique ids, known references, quotes and consistency
    checks. ``label`` names the file in issues (default: the path as given)."""
    where = label or path.as_posix()
    try:
        items = load_golden(path)
    except YamlFileError as exc:
        return [], [error(where, str(exc))]
    except ValidationError as exc:
        return [], from_validation_error(where, exc)

    issues: list[Issue] = []
    seen: set[str] = set()
    for item in items:
        loc = f"{where}#{item.id}"
        if item.id in seen:
            issues.append(error(loc, "duplicate id"))
        seen.add(item.id)
        issues += _check_item(loc, item, known, page_text)
    return items, issues


def _check_item(loc: str, item: GoldenItem, known: Known, page_text: PageText) -> list[Issue]:
    issues: list[Issue] = []
    for s in item.scheme_ids:
        if s not in known.scheme_ids:
            issues.append(error(loc, f"unknown scheme_id {s!r} (not in rules/registry.yaml)"))
    for key in item.profile:
        if key not in known.fact_keys:
            issues.append(error(loc, f"profile key {key!r} is not in rules/facts.yaml"))
    extra = sorted(set(item.expected_verdicts) - set(item.scheme_ids))
    if extra:
        issues.append(error(loc, f"expected_verdicts for schemes not in scheme_ids: {extra}"))
    if item.expected_verdicts:
        issues.append(
            warning(loc, "expected_verdicts completeness is checked once rules exist (Phase 04)")
        )
    if item.expected_behavior == "answer" and not item.gold_evidence:
        issues.append(error(loc, "answer items need gold_evidence (exact quote + page)"))
    if item.expected_behavior == "clarify" and not item.gold_evidence:
        issues.append(warning(loc, "gold_evidence is recommended for clarify items"))
    allowed = EXPECTED_BEHAVIORS[item.category]
    if item.expected_behavior not in allowed:
        issues.append(
            warning(loc, f"category {item.category} usually expects {'/'.join(sorted(allowed))}")
        )
    script = detect_script(item.question)
    if script != item.script:
        issues.append(warning(loc, f"script is {item.script!r} but the question looks {script!r}"))
    for ev in item.gold_evidence:
        issues += _check_evidence(loc, ev, known, page_text)
    return issues


def _check_evidence(loc: str, ev: Evidence, known: Known, page_text: PageText) -> list[Issue]:
    if ev.doc_id not in known.doc_pages:
        return [error(loc, f"gold_evidence doc_id {ev.doc_id!r} is not in data/manifest.yaml")]
    pages = known.doc_pages[ev.doc_id]
    if pages is not None and ev.page > pages:
        return [error(loc, f"page {ev.page} > {pages} pages in {ev.doc_id}")]
    text = page_text(ev.doc_id, ev.page)
    if text is None:
        return [
            warning(
                loc,
                f"quote not checked: {ev.doc_id} p{ev.page} has no extracted text (not ingested "
                "yet, or outside the document's ingest_pages scope, ADR-021)",
            )
        ]
    score = fuzz.partial_ratio(normalize_for_match(ev.quote), normalize_for_match(text))
    if score < QUOTE_MIN_SCORE:
        return [
            error(loc, f"quote not found on {ev.doc_id} p{ev.page} (best match {score:.0f} < 90)")
        ]
    return []
