"""Retrieval metrics on the golden set (docs/06-EVALUATION.md §5.1). No LLM, deterministic.

**Matching.** A chunk matches a gold span when it has the same ``doc_id``, its pages are within ±1
of the gold page, and ``rapidfuzz.partial_ratio(norm(quote), norm(chunk.text)) ≥ 90``.
``norm`` = NFC, Tamil digits → ASCII, casefold, punctuation and whitespace collapsed.

**Per item** *i* with gold spans *Gᵢ* and ranked chunks *R*:
- Recall@k = |{g ∈ Gᵢ matched by a chunk in R[:k]}| / |Gᵢ|; Hit@k = 1 if any span is matched.
- MRR@10 = 1 / rank of the first matching chunk in R[:10] (0 if none).
- nDCG@10, binary: the chunk at rank r is relevant when it matches a gold span that no earlier
  chunk matched; DCG = Σ rel_r / log2(r + 1); IDCG uses min(|Gᵢ|, 10) relevant chunks at the top.

Means are macro over items. Slices: language, category, cross-lingual vs same-language, each with
N. Both the fused list (pre) and the final list (post: diversified, reranked if on) are scored.

**Eligible items:** ``verified: true``, ``example: false``, ``expected_behavior: answer``, at least
one gold span. Everything else is counted as excluded, by reason.
"""

import math
import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from rapidfuzz import fuzz

from brace_evals.golden import Evidence, GoldenItem
from brace_evals.stats import SplitConfig, is_cross_lingual, split_of

KS = (1, 3, 5, 10)
MATCH_MIN = 90.0
PAGE_TOLERANCE = 1
TAMIL_DIGITS = str.maketrans("௦௧௨௩௪௫௬௭௮௯", "0123456789")
PUNCT = re.compile(r"[^\w஀-௿]+")
METRICS = (*(f"recall@{k}" for k in KS), *(f"hit@{k}" for k in KS), "mrr@10", "ndcg@10")


def norm(text: str) -> str:
    """docs/06 §5.1 normal form for matching."""
    text = unicodedata.normalize("NFC", text).translate(TAMIL_DIGITS).casefold()
    return " ".join(PUNCT.sub(" ", text).split())


@dataclass(frozen=True, slots=True)
class RankedChunk:
    """The fields of a retrieved chunk the metrics need."""

    chunk_id: str
    doc_id: str
    page_start: int
    page_end: int
    text: str


def chunk_matches(chunk: RankedChunk, ev: Evidence) -> bool:
    """Same doc, pages within ±1 of the gold page, quote fuzzy-found in the chunk text."""
    if chunk.doc_id != ev.doc_id:
        return False
    if not (chunk.page_start - PAGE_TOLERANCE <= ev.page <= chunk.page_end + PAGE_TOLERANCE):
        return False
    return fuzz.partial_ratio(norm(ev.quote), norm(chunk.text)) >= MATCH_MIN


def item_metrics(ranked: Sequence[RankedChunk], gold: Sequence[Evidence]) -> dict[str, float]:
    """All metrics for one item (see module docstring)."""
    matched_at: list[int | None] = []  # per gold span: first rank (1-based) that matches it
    for ev in gold:
        rank = next((r for r, c in enumerate(ranked[:10], 1) if chunk_matches(c, ev)), None)
        matched_at.append(rank)
    out: dict[str, float] = {}
    for k in KS:
        hits = sum(1 for r in matched_at if r is not None and r <= k)
        out[f"recall@{k}"] = hits / len(gold)
        out[f"hit@{k}"] = 1.0 if hits else 0.0
    first = min((r for r in matched_at if r is not None), default=None)
    out["mrr@10"] = 1.0 / first if first else 0.0
    dcg = 0.0
    claimed: set[int] = set()
    for r, c in enumerate(ranked[:10], 1):
        new = [g for g, ev in enumerate(gold) if g not in claimed and chunk_matches(c, ev)]
        if new:
            claimed.add(new[0])
            dcg += 1 / math.log2(r + 1)
    idcg = sum(1 / math.log2(r + 1) for r in range(1, min(len(gold), 10) + 1))
    out["ndcg@10"] = dcg / idcg if idcg else 0.0
    return out


def eligible(item: GoldenItem) -> str | None:
    """None if the item counts for retrieval metrics, else the exclusion reason."""
    if item.example:
        return "example"
    if not item.verified:
        return "unverified"
    if item.expected_behavior != "answer":
        return "not_answer"
    if not item.gold_evidence:
        return "no_evidence"
    return None


@dataclass(slots=True)
class ItemResult:
    """One evaluated item: metrics pre/post rerank plus a short trace."""

    id: str
    lang: str
    category: str
    cross_lingual: bool
    pre: dict[str, float]
    post: dict[str, float]
    top: list[dict[str, Any]]
    gold: list[dict[str, Any]]
    confidence: float | None


@dataclass(slots=True)
class RetrievalReport:
    """Aggregates, slices, exclusions and per-item results of one run."""

    split: str
    n: int
    excluded: dict[str, int]
    overall: dict[str, dict[str, float | None]]
    slices: dict[str, dict[str, dict[str, Any]]]
    items: list[ItemResult]
    provenance: dict[str, Any] = field(default_factory=dict)


def _mean(rows: Sequence[Mapping[str, float]]) -> dict[str, float | None]:
    if not rows:
        return dict.fromkeys(METRICS)
    return {m: sum(r[m] for r in rows) / len(rows) for m in METRICS}


def _slice(items: Sequence[ItemResult], key: Callable[[ItemResult], str]) -> dict[str, Any]:
    groups: dict[str, list[ItemResult]] = {}
    for it in items:
        groups.setdefault(key(it), []).append(it)
    return {
        name: {
            "n": len(rows),
            "pre": _mean([r.pre for r in rows]),
            "post": _mean([r.post for r in rows]),
        }
        for name, rows in sorted(groups.items())
    }


# A search function: question -> (fused chunks, final chunks, confidence)
SearchFn = Callable[[str], tuple[list[RankedChunk], list[RankedChunk], float | None]]


def evaluate(
    items: Sequence[GoldenItem],
    split: str,
    split_cfg: SplitConfig,
    doc_langs: Mapping[str, str],
    search: SearchFn,
) -> RetrievalReport:
    """Run ``search`` on every eligible item of ``split`` (dev / test / all) and score it."""
    excluded: dict[str, int] = {}
    results: list[ItemResult] = []
    for item in items:
        # Split first, so the report says how many of *this* split's items are unverified etc.
        reason = (
            "other_split"
            if split != "all" and split_of(item.id, split_cfg) != split
            else eligible(item)
        )
        if reason is not None:
            excluded[reason] = excluded.get(reason, 0) + 1
            continue
        fused, final, conf = search(item.question)
        results.append(
            ItemResult(
                id=item.id,
                lang=item.lang,
                category=item.category,
                cross_lingual=is_cross_lingual(item, doc_langs),
                pre=item_metrics(fused, item.gold_evidence),
                post=item_metrics(final, item.gold_evidence),
                top=[
                    {
                        "rank": r,
                        "chunk_id": c.chunk_id,
                        "doc_id": c.doc_id,
                        "pages": [c.page_start, c.page_end],
                    }
                    for r, c in enumerate(final[:5], 1)
                ],
                gold=[{"doc_id": e.doc_id, "page": e.page} for e in item.gold_evidence],
                confidence=conf,
            )
        )
    return RetrievalReport(
        split=split,
        n=len(results),
        excluded=dict(sorted(excluded.items())),
        overall={"pre": _mean([r.pre for r in results]), "post": _mean([r.post for r in results])},
        slices={
            "lang": _slice(results, lambda r: r.lang),
            "category": _slice(results, lambda r: r.category),
            "cross_lingual": _slice(
                results, lambda r: "cross-lingual" if r.cross_lingual else "same-language"
            ),
        },
        items=results,
    )


# --------------------------------------------------------------------------- rendering
def _f(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def to_json(report: RetrievalReport) -> dict[str, Any]:
    """JSON-ready dict of the report."""
    return {
        "split": report.split,
        "n": report.n,
        "excluded": report.excluded,
        "overall": report.overall,
        "slices": report.slices,
        "provenance": report.provenance,
        "items": [
            {
                "id": r.id,
                "lang": r.lang,
                "category": r.category,
                "cross_lingual": r.cross_lingual,
                "pre": r.pre,
                "post": r.post,
                "confidence": r.confidence,
                "top": r.top,
                "gold": r.gold,
            }
            for r in report.items
        ],
    }


SHOWN = ("recall@1", "recall@3", "recall@5", "recall@10", "hit@5", "mrr@10", "ndcg@10")


def to_markdown(report: RetrievalReport) -> str:
    """Human-readable report: overall, slices with N, exclusions and the 10 worst items."""
    p = report.provenance
    lines = [
        f"# Retrieval eval: {report.split} split",
        "",
        "| Provenance | Value |",
        "|---|---|",
        *(f"| {k} | {v} |" for k, v in p.items()),
        "",
        f"**N = {report.n}** eligible item(s). Excluded: "
        + (", ".join(f"{k} {v}" for k, v in report.excluded.items()) or "none")
        + ".",
        "",
    ]
    if report.n == 0:
        lines += [
            "No verified answer items in this split, so every metric is **n/a**.",
            "Metrics count only `verified: true`, non-example items with",
            "`expected_behavior: answer` (docs/06 §5.1).",
            "",
        ]
    header = "| Slice | N | stage | " + " | ".join(SHOWN) + " |"
    sep = "|---|---|---|" + "---|" * len(SHOWN)
    lines += ["## Overall and slices", "", header, sep]
    rows: list[tuple[str, int, dict[str, Any]]] = [
        ("overall", report.n, {"pre": report.overall["pre"], "post": report.overall["post"]})
    ]
    for dim, groups in report.slices.items():
        for name, g in groups.items():
            rows.append((f"{dim}={name}", g["n"], g))
    for name, n, g in rows:
        for stage in ("post", "pre"):
            vals = " | ".join(_f(g[stage][m]) for m in SHOWN)
            label = "final" if stage == "post" else "fused (pre)"
            lines.append(f"| {name} | {n} | {label} | {vals} |")
    worst = sorted(report.items, key=lambda r: (r.post["recall@5"], r.post["mrr@10"], r.id))[:10]
    lines += ["", "## 10 worst items (final recall@5, then MRR)", ""]
    if not worst:
        lines.append("none")
    for r in worst:
        lines.append(
            f"- **{r.id}** ({r.lang}, {r.category}{', cross-lingual' if r.cross_lingual else ''}) "
            f"recall@5={_f(r.post['recall@5'])} mrr={_f(r.post['mrr@10'])} conf={_f(r.confidence)}"
        )
        lines.append(f"  - gold: {', '.join(f'{g["doc_id"]} p{g["page"]}' for g in r.gold)}")
        lines.append(
            "  - top-5: " + ", ".join(f"#{t['rank']} {t['doc_id']} p{t['pages'][0]}" for t in r.top)
        )
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- baseline gate
GATED = ("recall@5", "hit@5")
MAX_DROP = 0.03


def baseline_from(report: RetrievalReport) -> dict[str, Any]:
    """The CI regression floor (docs/06 §9): post-rerank Recall@5 and Hit@5 on the test split."""
    return {
        "split": report.split,
        "n": report.n,
        "metrics": {m: report.overall["post"][m] for m in GATED},
        "provenance": report.provenance,
    }


def gate(report: RetrievalReport, baseline: Mapping[str, Any]) -> list[str]:
    """Failures when a gated metric dropped by more than ``MAX_DROP``. A baseline with N = 0 (no
    verified items yet) gates nothing."""
    base = baseline.get("metrics", {})
    if not baseline.get("n"):
        return []
    fails: list[str] = []
    for m in GATED:
        old, new = base.get(m), report.overall["post"][m]
        if old is None:
            continue
        if new is None or new < old - MAX_DROP:
            fails.append(f"{m}: {_f(new)} < baseline {_f(old)} - {MAX_DROP}")
    return fails
