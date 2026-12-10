"""How much does the corpus say about a scheme? (the q006 lesson, Phase 06)

Some schemes appear in the corpus only as one line of a list or a table: "National Family
Benefit Scheme | Bread winner of the Below Poverty Line family, Age: 18 to 59 years". A fluent
answer built on such a line easily says more than the line does ("a scheme for the main
earner"), and no number or citation guard can see that. So when a question names such a scheme,
the pipeline tells the model, and the coverage guard requires the answer to say what the documents
do not state and not to say what the scheme is for. An answer that will not comply is not shown
(UNGROUNDED_ANSWER).

A scheme is *thinly covered* when no chunk of the index is about that scheme alone (tagged with
this one scheme only) and the text that follows its name anywhere in the corpus, up to the next
scheme name and at most ``WINDOW_TOKENS`` tokens per mention, adds up to fewer than
``min_tokens`` tokens. It is measured over the whole index once at start-up, not over the chunks
one question retrieved: a well-documented scheme is not thin just because one search found little.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from brace_rag.answer.resolve import SchemeResolver, normalize

WINDOW_TOKENS = 40


@dataclass(frozen=True, slots=True)
class SchemeCoverage:
    """What the corpus holds about one scheme."""

    mention_tokens: int = 0
    own_chunks: int = 0  # chunks tagged with this scheme only

    def thin(self, min_tokens: int) -> bool:
        """Little text near its name, and no chunk of its own."""
        return self.own_chunks == 0 and self.mention_tokens < min_tokens


def _mentions(
    tokens: list[str], aliases: list[tuple[str, tuple[str, ...]]]
) -> list[tuple[int, int, str]]:
    """``(start, end, scheme_id)`` of every alias found in ``tokens``, without overlaps."""
    taken: set[int] = set()
    found: list[tuple[int, int, str]] = []
    for scheme_id, alias in aliases:  # longest first, so "national disability pension" wins
        n = len(alias)
        for i in range(len(tokens) - n + 1):
            if tuple(tokens[i : i + n]) == alias and not taken & set(range(i, i + n)):
                found.append((i, i + n, scheme_id))
                taken.update(range(i, i + n))
    return sorted(found)


def mention_tokens(text: str, resolver: SchemeResolver) -> dict[str, int]:
    """Tokens of ``text`` that follow a mention of each scheme (the mention included)."""
    tokens = normalize(text).split()
    hits = _mentions(tokens, resolver.alias_tokens())
    covered: dict[str, set[int]] = {}
    for start, end, scheme_id in hits:
        stop = min([s for s, _, other in hits if s >= end and other != scheme_id] + [len(tokens)])
        covered.setdefault(scheme_id, set()).update(range(start, min(end + WINDOW_TOKENS, stop)))
    return {scheme_id: len(idx) for scheme_id, idx in covered.items()}


def table_only(text: str) -> bool:
    """Only table lines: a row of a list is not a chunk *about* the scheme, even when it is the
    only scheme in it (row tables, ADR-036, give every row a chunk of its own)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return bool(lines) and all(line.startswith("|") for line in lines)


def corpus_coverage(
    chunks: Iterable[Mapping[str, Any]], resolver: SchemeResolver
) -> dict[str, SchemeCoverage]:
    """Coverage of every scheme over index payloads (``text`` and ``scheme_ids``)."""
    tokens: dict[str, int] = {}
    own: dict[str, int] = {}
    for chunk in chunks:
        ids: Sequence[str] = chunk.get("scheme_ids") or ()
        text = str(chunk.get("text", ""))
        mentions = mention_tokens(text, resolver)
        # About this scheme alone: tagged with it only, not just a table row, and, if it names the
        # scheme, saying a full window about it (a list of names whose other entries the chunker
        # missed is not about any of them).
        if (
            len(ids) == 1
            and not table_only(text)
            and mentions.get(ids[0], WINDOW_TOKENS) >= WINDOW_TOKENS
        ):
            own[ids[0]] = own.get(ids[0], 0) + 1
        for scheme_id, n in mentions.items():
            tokens[scheme_id] = tokens.get(scheme_id, 0) + n
    return {s: SchemeCoverage(tokens.get(s, 0), own.get(s, 0)) for s in sorted({*tokens, *own})}


def thin_in_corpus(coverage: Mapping[str, SchemeCoverage], min_tokens: int) -> frozenset[str]:
    """The thinly covered schemes (none when ``min_tokens`` is 0)."""
    if min_tokens <= 0:
        return frozenset()
    return frozenset(s for s, c in coverage.items() if c.thin(min_tokens))
