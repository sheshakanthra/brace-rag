"""Deterministic guards on a generated answer (docs/05-RAG-PIPELINE.md §10).

No answer reaches a user without passing all six: citations, numbers, verdict lock, language, scope
and coverage (an answer about a thinly covered scheme says what the documents do not state). They
work sentence by sentence, so a number must be in a source that the same sentence cites.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from brace_engine.evaluator import SchemeResult, Verdict
from brace_rag.answer.generate import GeneratedAnswer
from brace_rag.answer.numbers import Numbers, numbers_in
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.answer.sources import Source
from brace_rag.answer.understand import Lang
from brace_rag.answer.words import has_any, tokens
from brace_rag.config import GuardLexicon, MaxAnswerChars

GuardName = Literal["citations", "numbers", "verdict", "language", "scope", "coverage"]
GUARDS: tuple[GuardName, ...] = (
    "citations",
    "numbers",
    "verdict",
    "language",
    "scope",
    "coverage",
)

TAMIL_MIN_SHARE = 0.60  # of the letters in a Tamil answer
TAMIL_MAX_SHARE = 0.10  # of the letters in an English answer
QUOTE_CHARS = 80

_MARK = re.compile(r"\[(\d{1,3})\]")
_GROUPED = re.compile(r"\[(\d{1,3}(?:\s*[,;]\s*\d{1,3})+)\]")
_MARK_AFTER_STOP = re.compile(r"([.!?])\s*((?:\[\d{1,3}\]\s*)+)")
_BULLET = re.compile(r"^\s*(?:[-*•>]\s+|\d{1,2}[.)]\s+)+")
_HEADING = re.compile(r"^\s*#{1,6}\s")
_STOP = re.compile(r"(?<=[.!?])\s+")
# A full stop after these does not end a sentence.
_ABBREVIATION = re.compile(
    r"(?:\b(?:rs|dr|mr|mrs|ms|no|nos|st|vs|e\.g|i\.e|g\.o|approx|[a-z])|ரூ|திரு|திருமதி|டாக்டர்|எண்)\.$",
    re.IGNORECASE,
)
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_LINK_OR_HTML = re.compile(r"\]\(|</?[a-z!]", re.IGNORECASE)
# Quoted examples in a prompt are wording the model is meant to use; the rest is instructions.
# Quotes may span a line break.
_QUOTED = re.compile(r'"[^"]{0,800}"|“[^”]{0,800}”')
SHINGLE = 7  # words in a row that an answer may not share with its instructions


def shingles(text: str, n: int = SHINGLE) -> set[tuple[str, ...]]:
    """Every run of ``n`` words in ``text``."""
    words = tokens(text)
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def instruction_shingles(prompts: Sequence[str]) -> frozenset[tuple[str, ...]]:
    """Word runs of the prompts' own instructions, quoted examples left out."""
    out: set[tuple[str, ...]] = set()
    for prompt in prompts:
        out |= shingles(_QUOTED.sub(" ", prompt))
    return frozenset(out)


_MONEY_OR_PERCENT = re.compile(
    r"₹|\brs\b|\binr\b|rupee|ரூ|%|per\s?cent|சதவீத|சதவிகித", re.IGNORECASE
)
_DIGIT = re.compile(r"\d")
_WORD_CHAR = re.compile("[A-Za-z0-9஀-௿]")
_TAMIL_LETTER = re.compile("[அ-ஹ]")
_LATIN_WORD = re.compile("[A-Za-z]+")


@dataclass(frozen=True, slots=True)
class Sentence:
    """One sentence of the answer, without its ``[n]`` marks. ``lead_in``: a heading, a line ending
    with ":" or a question, which states no fact by itself."""

    text: str
    cites: frozenset[int]
    lead_in: bool


@dataclass(frozen=True, slots=True)
class GuardReport:
    """Errors by guard (empty = passed). The messages quote the answer, so they are never logged."""

    errors: dict[GuardName, tuple[str, ...]]

    @property
    def passed(self) -> bool:
        """True when no guard found anything."""
        return not any(self.errors.values())

    @property
    def failed(self) -> tuple[GuardName, ...]:
        """The guards that found something."""
        return tuple(g for g in GUARDS if self.errors[g])

    def messages(self) -> list[str]:
        """Every error, for the retry prompt."""
        return [f"{g}: {e}" for g in GUARDS for e in self.errors[g]]


def normalize_marks(answer_md: str) -> str:
    """``[1, 2]`` -> ``[1][2]``."""
    return _GROUPED.sub(
        lambda m: "".join(f"[{n}]" for n in re.findall(r"\d+", m.group(1))), answer_md
    ).strip()


def cited(answer_md: str) -> list[int]:
    """Citation numbers in order of first use."""
    return list(dict.fromkeys(int(n) for n in _MARK.findall(answer_md)))


def _pieces(line: str) -> list[str]:
    """Sentences of one line. A mark after the full stop belongs to the sentence before it."""
    line = _MARK_AFTER_STOP.sub(lambda m: f" {m.group(2).strip()}{m.group(1)} ", line).strip()
    out: list[str] = []
    for part in _STOP.split(line):
        if out and _ABBREVIATION.search(out[-1]):
            out[-1] += " " + part
        else:
            out.append(part)
    return out


def split_sentences(answer_md: str) -> list[Sentence]:
    """The answer's sentences, bullets and headings."""
    out: list[Sentence] = []
    for raw in normalize_marks(answer_md).splitlines():
        heading = bool(_HEADING.match(raw))
        line = _BULLET.sub("", raw.strip().lstrip("#")).strip()
        for piece in _pieces(line):
            text = " ".join(_MARK.sub(" ", piece).split()).strip("*_ ")
            if not _WORD_CHAR.search(text):
                continue
            lead_in = heading or text.rstrip("*_ .").endswith((":", "?"))
            out.append(Sentence(text, frozenset(int(n) for n in _MARK.findall(piece)), lead_in))
    return out


def _short(text: str) -> str:
    return text if len(text) <= QUOTE_CHARS else text[: QUOTE_CHARS - 1] + "…"


def source_numbers(source: Source) -> Numbers:
    """Numbers a sentence citing ``source`` may use: its text, title and date."""
    dated = source.published_on.isoformat() if source.published_on else ""
    titles = (source.doc.title.en, source.doc.title.ta or "") if source.doc else ()
    return numbers_in("\n".join((source.text, dated, *titles)))


class Guards:
    """The six guards. Build once; :meth:`check` per answer."""

    def __init__(
        self,
        lexicon: GuardLexicon,
        resolver: SchemeResolver,
        max_chars: MaxAnswerChars,
        instructions: Sequence[str] = (),
    ) -> None:
        """``instructions``: the prompts' text, which an answer must never repeat (08.3)."""
        self._resolver = resolver
        self._told = instruction_shingles(instructions)
        self._leaks_instructions = [re.compile(p, re.IGNORECASE) for p in lexicon.instructions]
        self._max = max_chars
        self._intermediary = lexicon.intermediary
        self._eligible = [re.compile(p, re.IGNORECASE) for p in lexicon.eligible]
        self._not_eligible = [re.compile(p, re.IGNORECASE) for p in lexicon.not_eligible]
        self._if_asked: list[tuple[Verdict, re.Pattern[str]]] = [
            ("ELIGIBLE", re.compile(lexicon.one_eligible)),
            ("ELIGIBLE", re.compile(lexicon.says_yes, re.IGNORECASE)),
            ("NOT_ELIGIBLE", re.compile(lexicon.one_not_eligible)),
            ("NOT_ELIGIBLE", re.compile(lexicon.says_no, re.IGNORECASE)),
        ]
        self._applies = [re.compile(p, re.IGNORECASE) for p in lexicon.applies_condition]
        self._promise = [re.compile(p, re.IGNORECASE) for p in lexicon.promise]
        self._not_stated = [re.compile(p, re.IGNORECASE) for p in lexicon.not_stated]
        self._purpose = [re.compile(p, re.IGNORECASE) for p in lexicon.thin_purpose]

    def check(
        self,
        answer: GeneratedAnswer,
        *,
        sources: Sequence[Source],
        results: Sequence[SchemeResult],
        question_numbers: Numbers,
        lang: Lang,
        thin: Sequence[str] = (),
    ) -> GuardReport:
        """Every guard, always all six, so one retry can fix everything. ``thin``: names of the
        schemes the sources cover only thinly (:mod:`brace_rag.answer.coverage`)."""
        text = normalize_marks(answer.answer_md)
        sentences = split_sentences(text)
        by_n = {s.n: s for s in sources}
        return GuardReport(
            {
                "citations": self._citations(sentences, by_n),
                "numbers": self._numbers(sentences, by_n, question_numbers),
                "verdict": self._verdict(answer, sentences, results),
                "language": self._language(text, lang),
                "scope": self._scope(text, sentences, by_n, lang),
                "coverage": self._coverage(sentences, thin),
            }
        )

    # ------------------------------------------------------------------ 1. citations
    @staticmethod
    def _citations(sentences: list[Sentence], by_n: dict[int, Source]) -> tuple[str, ...]:
        errors: list[str] = []
        if not any(s.cites for s in sentences):
            errors.append("the answer cites no source")
        for s in sentences:
            unknown = sorted(s.cites - by_n.keys())
            if unknown:
                errors.append(f"there is no source {unknown}")
            if s.cites or (s.lead_in and not _DIGIT.search(s.text)):
                continue
            errors.append(f'no [n] in: "{_short(s.text)}"')
        return tuple(errors)

    # ------------------------------------------------------------------ 2. numbers
    @staticmethod
    def _numbers(
        sentences: list[Sentence], by_n: dict[int, Source], question: Numbers
    ) -> tuple[str, ...]:
        """Numbers must come from a source the sentence cites. A plain number from the question (an
        age) may be repeated, but not in a sentence about money or percentages: a user's wrong
        amount must never come back as a fact."""
        errors: list[str] = []
        for s in sentences:
            allowed = Numbers()
            for n in sorted(s.cites & by_n.keys()):
                allowed |= source_numbers(by_n[n])
            if not _MONEY_OR_PERCENT.search(s.text):
                allowed |= Numbers(plain=question.plain, dates=question.dates)
            missing = numbers_in(s.text).missing_from(allowed)
            if missing:
                errors.append(
                    f'{", ".join(missing)} is not in the source cited by: "{_short(s.text)}"'
                )
        return tuple(errors)

    # ------------------------------------------------------------------ 3. verdict lock
    def _claims(self, sentence: str, results: Sequence[SchemeResult]) -> set[Verdict]:
        """Verdicts the sentence hands to the reader. With engine results the question was "do I
        qualify?", so a plain yes or "one who is eligible" is a verdict too."""
        out: set[Verdict] = set()
        rest = sentence
        for pattern in self._not_eligible:
            if pattern.search(rest):
                out.add("NOT_ELIGIBLE")
                rest = pattern.sub(" ", rest)
        if any(p.search(rest) for p in self._eligible):
            out.add("ELIGIBLE")
        if results:
            out |= {verdict for verdict, pattern in self._if_asked if pattern.search(sentence)}
        return out

    def _claim_errors(self, sentence: str, results: Sequence[SchemeResult]) -> list[str]:
        """Only the engine's badge says whether the person qualifies, so the prose never does, not
        even when it would agree (ADR-042). Nor may it apply a condition to the person's facts."""
        if self._claims(sentence, results):
            return [f'it must not say whether the person qualifies: "{_short(sentence)}"']
        if any(p.search(sentence) for p in self._applies):
            return [f'it must not apply a condition to the person: "{_short(sentence)}"']
        return []

    def _verdict(
        self, answer: GeneratedAnswer, sentences: list[Sentence], results: Sequence[SchemeResult]
    ) -> tuple[str, ...]:
        known = {r.scheme_id: r.verdict for r in results}
        errors = [
            f"verdict_mentions is wrong for {m.scheme_id}"
            for m in answer.verdict_mentions
            if known.get(m.scheme_id) != m.verdict
        ]
        for s in sentences:
            errors += self._claim_errors(s.text, results)
            if any(p.search(s.text) for p in self._promise):
                errors.append(f'it must not promise anything: "{_short(s.text)}"')
        return tuple(errors)

    # ------------------------------------------------------------------ 4. language
    @staticmethod
    def _language(text: str, lang: Lang) -> tuple[str, ...]:
        tamil = len(_TAMIL_LETTER.findall(text))
        # Capitalized words are names and short forms (BPL, Pudhumai Penn): no sign of English.
        words = [w for w in _LATIN_WORD.findall(text) if lang == "en" or not w[0].isupper()]
        latin = sum(len(w) for w in words)
        share = tamil / (tamil + latin) if tamil + latin else 0.0
        if lang == "ta" and share < TAMIL_MIN_SHARE:
            return ("the answer must be in Tamil script",)
        if lang == "en" and share > TAMIL_MAX_SHARE:
            return ("the answer must be in English",)
        return ()

    # ------------------------------------------------------------------ 5. scope and safety
    def _scope(
        self, text: str, sentences: list[Sentence], by_n: dict[int, Source], lang: Lang
    ) -> tuple[str, ...]:
        errors: list[str] = []
        limit = self._max.ta if lang == "ta" else self._max.en
        if len(text) > limit:
            errors.append(f"the answer has {len(text)} characters; the limit is {limit}")
        if _URL.search(text):
            errors.append("the answer must not contain web addresses")
        if _LINK_OR_HTML.search(text):
            errors.append("the answer must not contain links or HTML")
        if any(p.search(text) for p in self._leaks_instructions) or shingles(text) & self._told:
            errors.append("the answer must not talk about or repeat its instructions")
        for s in sentences:
            told = tokens(" ".join(by_n[n].text for n in s.cites & by_n.keys()))
            words = tokens(s.text)
            errors += [
                f'do not mention "{term}"'
                for term in self._intermediary
                if has_any(words, [term]) and not has_any(told, [term])
            ]
        return tuple(errors)

    # ------------------------------------------------------------------ 6. coverage
    def _coverage(self, sentences: list[Sentence], thin: Sequence[str]) -> tuple[str, ...]:
        """A thinly covered scheme needs a cited sentence saying what the documents leave out, and
        no sentence saying what the scheme is for. Sentences about other schemes are left alone."""
        if not thin:
            return ()
        names = ", ".join(thin)
        thin_ids = {i for name in thin for i in self._resolver.exact_ids(name)}
        errors: list[str] = []
        admits = [any(p.search(s.text) for p in self._not_stated) for s in sentences]
        if not any(s.cites and a for s, a in zip(sentences, admits, strict=True)):
            errors.append(
                f"the sources say very little about {names}: say only what they state, and add "
                "one cited sentence saying what they do not state (for example what the benefit "
                "is, how much is paid, or when)"
            )
        for s, admitted in zip(sentences, admits, strict=True):
            named = set(self._resolver.exact_ids(s.text))
            if admitted or (named and not named & thin_ids):
                continue
            if any(p.search(s.text) for p in self._purpose):
                errors.append(
                    f"the sources only list a condition for {names}: do not say what the scheme "
                    f'is for or who gets the money: "{_short(s.text)}"'
                )
        return tuple(errors)
