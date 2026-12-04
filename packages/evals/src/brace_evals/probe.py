"""Registry probe: a PROXY query set for retrieval smoke tests, the bake-off and latency runs.

It is **not** the golden set and its numbers are never reported as Recall@k. Queries are scheme
names from ``rules/registry.yaml`` (English name, Tamil name, first Tanglish alias); a chunk is
relevant when it comes from a page the registry cites for that scheme (``eligibility_pages`` or
``status_evidence``) in the same document. Relevance is page-based, so the probe works across
different chunk sizes.

Why a proxy at all: until humans write verified golden items, the dev split is empty (N = 0), and a
model choice still needs *some* signal, especially for cross-lingual retrieval (a Tamil name must
find the English page and vice versa). Name queries are easier than real questions, so the probe
over-states quality; use it to compare configurations, not to judge them.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from brace_evals.retrieval import RankedChunk
from brace_rag.corpus.registry import SchemeRegistry

PROBE_KS = (1, 5, 10)


@dataclass(frozen=True, slots=True)
class ProbeQuery:
    """One probe query: a scheme name in one form, plus its other-language name as a variant."""

    id: str
    scheme_id: str
    form: str  # en | ta | tanglish
    text: str
    variant: str | None


def probe_queries(registry: SchemeRegistry) -> list[ProbeQuery]:
    """English name, Tamil name and first Tanglish alias of every scheme (when present)."""
    out: list[ProbeQuery] = []
    for s in registry.schemes:
        en, ta = s.names.en, s.names.ta
        out.append(ProbeQuery(f"{s.scheme_id}:en", s.scheme_id, "en", en, ta))
        if ta:
            out.append(ProbeQuery(f"{s.scheme_id}:ta", s.scheme_id, "ta", ta, en))
        if s.aliases.tanglish:
            out.append(
                ProbeQuery(
                    f"{s.scheme_id}:tanglish", s.scheme_id, "tanglish", s.aliases.tanglish[0], en
                )
            )
    return out


def probe_targets(registry: SchemeRegistry) -> dict[str, frozenset[tuple[str, int]]]:
    """scheme_id -> the (doc_id, page) pairs the registry cites for it."""
    return {
        s.scheme_id: frozenset(
            (r.doc_id, r.page) for r in [*s.eligibility_pages, *s.status_evidence]
        )
        for s in registry.schemes
    }


def is_relevant(chunk: RankedChunk, targets: frozenset[tuple[str, int]]) -> bool:
    """The chunk covers a cited page of the scheme."""
    return any(d == chunk.doc_id and chunk.page_start <= p <= chunk.page_end for d, p in targets)


def probe_metrics(
    ranked: Sequence[RankedChunk],
    targets: frozenset[tuple[str, int]],
    doc_langs: Mapping[str, str],
) -> dict[str, float]:
    """hit@k, mrr@10, and per-language hit@5 (a relevant chunk from a ta / en document)."""
    rel = [is_relevant(c, targets) for c in ranked[:10]]
    out = {f"hit@{k}": 1.0 if any(rel[:k]) else 0.0 for k in PROBE_KS}
    first = next((i for i, r in enumerate(rel, 1) if r), None)
    out["mrr@10"] = 1.0 / first if first else 0.0
    for lang in ("ta", "en"):
        out[f"{lang}_hit@5"] = (
            1.0
            if any(
                r and doc_langs.get(c.doc_id) == lang for c, r in zip(ranked[:5], rel, strict=False)
            )
            else 0.0
        )
    return out


ProbeSearch = Callable[[ProbeQuery], list[RankedChunk]]


def run_probe(
    queries: Sequence[ProbeQuery],
    targets: Mapping[str, frozenset[tuple[str, int]]],
    doc_langs: Mapping[str, str],
    search: ProbeSearch,
) -> dict[str, dict[str, float]]:
    """Mean metrics overall and per query form (``n`` included)."""
    rows: dict[str, list[dict[str, float]]] = {"all": []}
    for q in queries:
        t = targets.get(q.scheme_id, frozenset())
        if not t:
            continue
        m = probe_metrics(search(q), t, doc_langs)
        rows["all"].append(m)
        rows.setdefault(q.form, []).append(m)
    out: dict[str, dict[str, float]] = {}
    for name, ms in rows.items():
        keys = ms[0].keys() if ms else ()
        out[name] = {"n": float(len(ms)), **{k: sum(m[k] for m in ms) / len(ms) for k in keys}}
    return out
