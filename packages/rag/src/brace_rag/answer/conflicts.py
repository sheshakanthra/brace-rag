"""Sources that disagree (docs/05-RAG-PIPELINE.md §11).

Looks for one benefit amount, age limit or income limit per scheme and document. It is deliberately
conservative: a document that states two values, or a chunk about several schemes whose sentence
does not name one, says nothing. A false alarm here hides a good answer.
"""

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from brace_rag.answer.resolve import SchemeResolver
from brace_rag.answer.sources import Source
from brace_rag.answer.understand import Intent
from brace_rag.ingest.normalize import extract_numbers

ConflictField = Literal["benefit_amount", "age_limit", "income_limit"]

FIELDS_BY_INTENT: dict[Intent, tuple[ConflictField, ...]] = {
    "benefit_amount": ("benefit_amount",),
    "eligibility": ("age_limit", "income_limit"),
    "scheme_info": ("benefit_amount", "age_limit", "income_limit"),
    "comparison": ("benefit_amount", "age_limit", "income_limit"),
}
NAMED = 0.95  # resolver confidence at which a sentence names a scheme

_SENTENCE = re.compile(r"(?<=[.;!?])\s+(?=\D)|\n\s*\n|\n(?=\s*(?:[-*•|]|\(?\d{1,2}[.)]\s))")
_INCOME = re.compile(r"\bincome\b|வருமான", re.IGNORECASE)
_PERIOD = re.compile(
    r"per\s+(?:month|annum|year)|monthly|a month|annually|மாதந்தோறும்|மாதம்|மாதாந்திர|ஆண்டுக்கு|ஆண்டுதோறும்",
    re.IGNORECASE,
)
_BENEFIT = re.compile(
    r"pension|assistance|grant|allowance|relief|benefit|ஓய்வூதிய|உதவித்தொகை|நிதியுதவி|நிவாரண",
    re.IGNORECASE,
)
_AGE = re.compile(
    r"(?:\bage\D{0,25}?(\d{1,2})\b|(\d{1,2})\s*(?:years?(?:\s+of\s+age|\s+and\s+above|\s+old)|வயது))",
    re.IGNORECASE,
)
_EDITION = re.compile(r"-(?:en|ta)$")


@dataclass(frozen=True, slots=True)
class Conflict:
    """Documents that state different values. ``preferred``: the newest, if the dates tell."""

    scheme_id: str
    field: ConflictField
    sources: tuple[Source, ...]
    preferred: Source | None


def edition(doc_id: str) -> str:
    """The Tamil and English editions of one document count as one document."""
    return _EDITION.sub("", doc_id)


def _values(sentence: str) -> dict[ConflictField, set[float]]:
    amounts = {
        n.value for n in extract_numbers(sentence) if n.kind == "amount" and n.value is not None
    }
    out: dict[ConflictField, set[float]] = {}
    if _INCOME.search(sentence):
        out["income_limit"] = amounts
    elif _BENEFIT.search(sentence) and _PERIOD.search(sentence):
        out["benefit_amount"] = amounts
    out["age_limit"] = {float(a or b) for a, b in _AGE.findall(sentence)}
    return out


def _schemes(source: Source, sentence: str, resolver: SchemeResolver) -> set[str]:
    named = {m.scheme_id for m in resolver.resolve(sentence) if m.confidence >= NAMED}
    if named:
        return named
    return set(source.scheme_ids) if len(source.scheme_ids) == 1 else set()


def _newest(sources: Sequence[Source]) -> Source | None:
    """The one newest source, or None when a date is missing or tied."""
    dates = [s.published_on for s in sources if s.published_on is not None]
    latest = max(dates, default=date.min)
    if len(dates) < len(sources) or dates.count(latest) != 1:
        return None
    return next(s for s in sources if s.published_on == latest)


def find_conflicts(
    sources: Sequence[Source],
    scheme_ids: Collection[str],
    intent: Intent,
    resolver: SchemeResolver,
) -> list[Conflict]:
    """Conflicts about ``scheme_ids`` in the fields that ``intent`` asks about."""
    wanted = FIELDS_BY_INTENT.get(intent, ())
    if not wanted or not scheme_ids:
        return []
    # (scheme, field) -> document -> value -> the first source that states it
    stated: dict[tuple[str, ConflictField], dict[str, dict[float, Source]]] = {}
    for source in sources:
        for sentence in _SENTENCE.split(source.text):
            stated_here = _values(sentence)
            values: dict[ConflictField, set[float]] = {
                f: v for f in wanted if (v := stated_here.get(f))
            }
            if not values:
                continue
            for scheme_id in _schemes(source, sentence, resolver) & set(scheme_ids):
                for field, found in values.items():
                    for value in found:
                        by_doc = stated.setdefault((scheme_id, field), {})
                        by_doc.setdefault(edition(source.doc_id), {}).setdefault(value, source)
    out: list[Conflict] = []
    for (scheme_id, field), by_doc in sorted(stated.items(), key=lambda kv: kv[0]):
        single = [next(iter(v.items())) for v in by_doc.values() if len(v) == 1]
        if len({value for value, _ in single}) > 1:
            involved = tuple(source for _, source in single)
            out.append(Conflict(scheme_id, field, involved, _newest(involved)))
    return out
