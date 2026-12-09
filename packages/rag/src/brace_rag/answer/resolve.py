"""Scheme resolver: which registry schemes a question names (docs/05 §7).

An alias index over every scheme's names and aliases (Tamil, English, Tanglish) from
``rules/registry.yaml``. Matching is deterministic:

1. Text is normalized: NFC, casefold, joiners removed, punctuation to spaces. Latin text is also
   *folded* the way Tamil script merges sounds (த = t/d/th, ப = p/b, க = k/g, ச = s/ch/j, long
   vowels = short, doubled letters = single), so ``pudhumai penn``, ``puthumai pen`` and
   ``pudumai pen`` meet.
2. An alias found whole in the question (word-bounded) scores 1.0; found with different spacing
   (``புதுமைப் பெண்`` vs ``புதுமைப்பெண்``) 0.97.
3. Otherwise ``rapidfuzz.fuzz.partial_ratio`` of the alias inside the question (aliases longer than
   the question use the plain ratio, so a short generic question like "pension" cannot match a long
   alias). Scores are scaled by 0.95 so a fuzzy hit never beats an exact one. Aliases shorter than
   8 characters (IGNOAPS, KMUT) only match exactly: fuzzy hits on them are mostly noise.
4. Token coverage, for partly named schemes ("muthulakshmi reddy maternity"): when at least two of
   an alias's distinctive words (≥ 4 characters, not generic), and at least half of them, appear in
   the question (per-word ratio ≥ 80, which tolerates Tamil case endings), the score is
   ``(0.80 + 0.15 · coverage) · mean word score``, so it stays below an exact hit.

Generic words ("scheme", "திட்டம்", "thittam", ...) are also stripped from aliases to make a second,
shorter alias, as long as what remains is distinctive (≥ 6 characters).
"""

import re
import unicodedata
from dataclasses import dataclass

from rapidfuzz import fuzz

from brace_rag.corpus.registry import SchemeRegistry

TOKEN = re.compile(r"[0-9A-Za-z஀-௿]+")
JOINERS = re.compile("[​-‍﻿]")
LATIN = re.compile(r"[a-z]")
GENERIC_WORDS = frozenset(
    {
        "scheme",
        "schemes",
        "thittam",
        "thittamu",
        "yojana",
        "திட்டம்",
        "திட்டத்தின்",
        "திட்டங்கள்",
        "the",
        "of",
        "for",
    }
)
# Applied in order to Latin text (after casefold): digraphs first, then voicing, then lengths.
FOLDS: tuple[tuple[str, str], ...] = (
    ("zh", "l"),
    ("dh", "t"),
    ("th", "t"),
    ("bh", "p"),
    ("ph", "p"),
    ("kh", "k"),
    ("gh", "k"),
    ("sh", "s"),
    ("ch", "s"),
    ("d", "t"),
    ("b", "p"),
    ("g", "k"),
    ("j", "s"),
    ("w", "v"),
    ("ee", "i"),
    ("oo", "u"),
    ("aa", "a"),
    ("ou", "u"),
)
DOUBLED = re.compile(r"([a-z])\1+")
EXACT = 1.0
SPACING = 0.97
FUZZY_SCALE = 0.95
FUZZY_MIN = 85.0
MIN_ALIAS_CHARS = 4
MIN_STRIPPED_CHARS = 6
MIN_FUZZY_ALIAS_CHARS = 8
MIN_WORD_CHARS = 4
WORD_MIN = 80.0
COVER_MIN_WORDS = 2
COVER_MIN_SHARE = 0.5
COVER_BASE = 0.80
COVER_SPAN = 0.15
TIE_MARGIN = 0.05


def fold_latin(token: str) -> str:
    """Tanglish/English folding of one lowercase token (see module docstring)."""
    if not LATIN.search(token):
        return token
    out = token
    for a, b in FOLDS:
        out = out.replace(a, b)
    return DOUBLED.sub(r"\1", out)


def normalize(text: str) -> str:
    """Normalized, folded, space-separated tokens."""
    text = JOINERS.sub("", unicodedata.normalize("NFC", text)).casefold()
    return " ".join(fold_latin(t) for t in TOKEN.findall(text))


@dataclass(frozen=True, slots=True)
class SchemeMatch:
    """A resolved scheme, its confidence (0..1) and the alias that matched."""

    scheme_id: str
    confidence: float
    alias: str


@dataclass(frozen=True, slots=True)
class _Alias:
    scheme_id: str
    surface: str
    norm: str
    compact: str
    words: tuple[str, ...]


def _distinctive(norm: str) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            t for t in norm.split() if len(t) >= MIN_WORD_CHARS and t not in GENERIC_WORDS
        )
    )


def _coverage(words: tuple[str, ...], query_tokens: list[str]) -> float:
    if len(words) < COVER_MIN_WORDS or not query_tokens:
        return 0.0
    scores = [max(fuzz.ratio(w, q) for q in query_tokens) for w in words]
    hits = [s for s in scores if s >= WORD_MIN]
    share = len(hits) / len(words)
    if len(hits) < COVER_MIN_WORDS or share < COVER_MIN_SHARE:
        return 0.0
    return (COVER_BASE + COVER_SPAN * share) * (sum(hits) / len(hits) / 100)


class SchemeResolver:
    """Alias index over the registry. Build once, call :meth:`resolve` per question."""

    def __init__(self, registry: SchemeRegistry, min_confidence: float = 0.8) -> None:
        self._min = min_confidence
        self._aliases: list[_Alias] = []
        for s in registry.schemes:
            surfaces = [s.names.en, *([s.names.ta] if s.names.ta else []), *s.aliases.all()]
            seen: set[str] = set()
            for surface in surfaces:
                for norm in self._forms(surface):
                    if norm in seen:
                        continue
                    seen.add(norm)
                    self._aliases.append(
                        _Alias(
                            s.scheme_id, surface, norm, norm.replace(" ", ""), _distinctive(norm)
                        )
                    )

    @staticmethod
    def _forms(surface: str) -> list[str]:
        norm = normalize(surface)
        forms = [norm] if len(norm.replace(" ", "")) >= MIN_ALIAS_CHARS else []
        stripped = " ".join(t for t in norm.split() if t not in GENERIC_WORDS)
        if stripped != norm and len(stripped.replace(" ", "")) >= MIN_STRIPPED_CHARS:
            forms.append(stripped)
        return forms

    def __len__(self) -> int:
        return len(self._aliases)

    def alias_tokens(self) -> list[tuple[str, tuple[str, ...]]]:
        """``(scheme_id, normalized alias tokens)`` for every alias, longest first."""
        pairs = {(a.scheme_id, tuple(a.norm.split())) for a in self._aliases}
        return sorted(pairs, key=lambda p: (-len(p[1]), p))

    @staticmethod
    def _score(alias: _Alias, query: str, compact: str, tokens: list[str]) -> float:
        if f" {alias.norm} " in f" {query} ":
            return EXACT
        if alias.compact in compact:
            return SPACING
        fuzzy = 0.0
        if len(alias.compact) >= MIN_FUZZY_ALIAS_CHARS:
            if len(alias.compact) > len(compact):
                ratio = fuzz.ratio(alias.compact, compact)
            else:
                ratio = fuzz.partial_ratio(alias.compact, compact)
            fuzzy = ratio / 100 * FUZZY_SCALE if ratio >= FUZZY_MIN else 0.0
        return max(fuzzy, _coverage(alias.words, tokens))

    def resolve(self, question: str) -> list[SchemeMatch]:
        """Schemes named in ``question``, best first; only those at or above ``min_confidence``."""
        query = normalize(question)
        compact = query.replace(" ", "")
        if not compact:
            return []
        tokens = query.split()
        best: dict[str, SchemeMatch] = {}
        for alias in self._aliases:
            score = self._score(alias, query, compact, tokens)
            current = best.get(alias.scheme_id)
            if score > 0 and (current is None or score > current.confidence):
                best[alias.scheme_id] = SchemeMatch(alias.scheme_id, round(score, 4), alias.surface)
        hits = [m for m in best.values() if m.confidence >= self._min]
        return sorted(hits, key=lambda m: (-m.confidence, m.scheme_id))

    def exact_ids(self, text: str) -> list[str]:
        """Schemes whose name or alias ``text`` contains. An alias inside a longer one that also
        matched does not count: "national disability pension" is not the state's "disability
        pension"."""
        query = normalize(text)
        compact = query.replace(" ", "")
        found = [
            a
            for a in self._aliases
            if f" {a.norm} " in f" {query} "
            or (len(a.compact) >= MIN_FUZZY_ALIAS_CHARS and a.compact in compact)
        ]
        kept = [
            a
            for a in found
            if not any(
                a.scheme_id != b.scheme_id and a.compact != b.compact and a.compact in b.compact
                for b in found
            )
        ]
        return list(dict.fromkeys(a.scheme_id for a in kept))

    def confident_ids(
        self, question: str, threshold: float, margin: float = TIE_MARGIN
    ) -> tuple[list[str], float]:
        """``(scheme_ids, confidence)`` for the retrieval filter: when the best score reaches
        ``threshold``, every scheme within ``margin`` of it (near-ties such as the two widow
        pensions), else ``([], best score)``."""
        hits = self.resolve(question)
        if not hits:
            return [], 0.0
        top = hits[0].confidence
        if top < threshold:
            return [], top
        return [m.scheme_id for m in hits if m.confidence >= top - margin], top
