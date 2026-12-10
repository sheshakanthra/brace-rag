"""Fact grounding (docs/05-RAG-PIPELINE.md §7): which proposed facts the user really stated.

An LLM proposes facts; this deterministic code accepts one only when the user's own words say it.
Everything else becomes a suggestion that the user must confirm. Accepting too little costs a tap;
accepting too much costs a wrong verdict, so every doubt goes to a suggestion.
"""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass

from brace_engine.evaluator import json_value
from brace_engine.facts import Fact, FactsRegistry, FactValueError, parse_value
from brace_rag.answer.words import find_phrase, has_any, tokens
from brace_rag.config import FactLexicon, NumericCue
from brace_rag.ingest.normalize import extract_numbers
from brace_rag.ingest.tamil import tamil_digits_to_ascii

NEGATION_WINDOW = 3  # words on either side of a phrase
TOPIC_WINDOW = 2  # words after a phrase
_APOSTROPHE = re.compile(r"['’]")  # noqa: RUF001
_NUMBER = r"(?P<n>\d{1,3})"
_SENTENCE = re.compile(r"[.!?\n]+(?=\s|$)")
# Tanglish scale words, so that "40 aayiram" reads like "40 ஆயிரம்".
_TANGLISH_SCALES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<=\d)\s*k\b", re.I), " thousand"),
    (re.compile(r"\b(?:aayiram|ayiram|aayram|ayram)\b", re.I), "thousand"),
    (re.compile(r"\b(?:latcham|laksham|latchu|lacham|ilatcham)\b", re.I), "lakh"),
    (re.compile(r"\b(?:kodi|kodigal)\b", re.I), "crore"),
)
_BOOLS = {"yes": True, "no": False}
_NUMERIC_TYPES = frozenset({"integer", "decimal", "money_inr"})
# A number a model wrote as a string: "96,000", "1,20,000", "₹72,000", "Rs. 5000", "62.5".
_NUMBER_STRING = re.compile(
    r"(?:₹|rs\.?|inr)?\s*(?P<n>\d{1,3}(?:,\d{2,3})+|\d+)(?P<f>\.\d+)?", re.IGNORECASE
)


@dataclass(frozen=True, slots=True)
class Grounded:
    """``accepted`` go to the engine; ``suggested`` are chips to confirm. Plain JSON values."""

    accepted: dict[str, object]
    suggested: dict[str, object]


def normalize_numbers(text: str) -> str:
    """Tamil digits as ASCII and Tanglish scale words as English ones."""
    out = tamil_digits_to_ascii(unicodedata.normalize("NFC", text))
    for pattern, word in _TANGLISH_SCALES:
        out = pattern.sub(word, out)
    return out


def _from_patterns(question: str, cue: NumericCue) -> set[float]:
    text = _APOSTROPHE.sub("", question).casefold()
    return {
        float(m.group("n"))
        for pattern in cue.patterns
        for m in re.finditer(rf"(?<![\d.,]){pattern}".replace("{n}", _NUMBER), text)
        if not text[m.end("n") : m.end("n") + 1].isdigit()
    }


def _from_sentences(question: str, cue: NumericCue) -> set[float]:
    found: set[float] = set()
    for sentence in _SENTENCE.split(question):
        words = tokens(sentence)
        if not all(has_any(words, group) for group in cue.requires):
            continue
        if has_any(words, cue.forbids):
            continue
        numbers = [n for n in extract_numbers(sentence) if n.kind in ("amount", "count")]
        if len(numbers) == 1 and numbers[0].value is not None:
            found.add(numbers[0].value)
        elif numbers:
            return set()  # several numbers: no telling which is the income
    return found


def _numeric_ok(value: object, question: str, cue: NumericCue) -> bool:
    """The question states exactly one number for this fact, and it is ``value``."""
    stated = _from_sentences(question, cue) if cue.requires else _from_patterns(question, cue)
    return isinstance(value, int | float) and stated == {float(value)}


def _stated_values(question: str, options: Mapping[str, tuple[str, ...]], lex: FactLexicon) -> set:
    """Lexicon values that the question states about the person."""
    out: set[str] = set()
    for sentence in _SENTENCE.split(question):
        words = tokens(sentence)
        for value, phrases in options.items():
            for start, end in (span for p in phrases for span in find_phrase(words, p)):
                near = words[max(0, start - NEGATION_WINDOW) : start]
                near += words[end : end + NEGATION_WINDOW]
                after = words[end : end + TOPIC_WINDOW]
                if not has_any(near, lex.negation) and not has_any(after, lex.topic):
                    out.add(value)
    return out


def _as_number(fact: Fact, raw: object) -> object:
    """Models write 62.0 for 62, or "96,000" for 96000: undo that for numeric facts. Anything else
    is returned as it came, for :func:`parse_value` to accept or reject. The number must still be
    the one the user stated (:func:`_numeric_ok`), so this only fixes the model's spelling."""
    if fact.type in _NUMERIC_TYPES and isinstance(raw, str):
        m = _NUMBER_STRING.fullmatch(raw.strip())
        if m is not None:
            digits = m.group("n").replace(",", "")
            raw = float(digits + m.group("f")) if m.group("f") else int(digits)
    return int(raw) if isinstance(raw, float) and raw.is_integer() else raw


def _is_grounded(
    fact_id: str, fact: Fact, value: object, question: str, about_self: bool, lex: FactLexicon
) -> bool:
    cue = lex.numeric.get(fact_id)
    if cue is not None:
        return _numeric_ok(value, question, cue)
    options = lex.values.get(fact_id)
    if options is None or not about_self:
        return False
    stated = _stated_values(question, options, lex)
    if len(stated) != 1:
        return False  # nothing stated, or two values at once
    only = stated.pop()
    return value is _BOOLS[only] if fact.type == "boolean" else value == only


def names_a_person(question: str, lexicon: FactLexicon) -> bool:
    """The question is about a particular person: the asker ("I", "enakku") or a relative or
    friend ("my son", "Appa ..."). False for general questions ("who is it for?")."""
    words = tokens(normalize_numbers(question))
    return has_any(words, lexicon.speaker) or has_any(words, lexicon.relatives)


def ground_facts(
    question: str,
    proposed: Mapping[str, object],
    registry: FactsRegistry,
    lexicon: FactLexicon,
    confirmed: Mapping[str, object] | None = None,
) -> Grounded:
    """Split ``proposed`` into accepted and suggested facts. Unknown facts and values that do not
    fit their fact are dropped; facts the user already confirmed are never overridden."""
    text = normalize_numbers(question)
    about_self = has_any(tokens(text), lexicon.speaker)
    accepted: dict[str, object] = {}
    suggested: dict[str, object] = {}
    for fact_id, raw in proposed.items():
        fact = registry.facts.get(fact_id)
        if fact is None or raw is None or fact_id in (confirmed or {}):
            continue
        value = _as_number(fact, raw)
        try:
            typed = json_value(parse_value(fact, value))
        except FactValueError:
            continue
        ok = _is_grounded(fact_id, fact, typed, text, about_self, lexicon)
        (accepted if ok else suggested)[fact_id] = typed
    return Grounded(accepted, suggested)
