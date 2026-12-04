"""``brace search``: hybrid retrieval from the command line (docs/phases/PHASE-03 task 03.6).

Until Phase 05 adds LLM query understanding, the English and Tamil variants come from ``--en`` and
``--ta``. Schemes named in the question are resolved from the registry and used as a filter when
the resolver is confident (docs/05 §7).
"""

from pathlib import Path
from typing import Annotated

import typer

from brace_cli import runtime
from brace_cli.paths import RepoPaths
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.config import load_thresholds
from brace_rag.corpus.registry import load_registry
from brace_rag.index.embed import DEFAULT_MODEL
from brace_rag.retrieve.hybrid import Candidate, RetrievalResult, Retriever
from brace_rag.retrieve.rerank import DEFAULT_RERANKER

SNIPPET_CHARS = 160


def _fmt(x: float | None, digits: int = 3) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def _pages(c: Candidate) -> str:
    a, b = c.payload.get("page_start"), c.payload.get("page_end")
    return f"p{a}" if a == b else f"p{a}-{b}"


def snippet(text: str, n: int = SNIPPET_CHARS) -> str:
    """One-line excerpt."""
    flat = " ".join(text.split())
    return flat if len(flat) <= n else flat[: n - 1] + "…"


def render(res: RetrievalResult, explain: bool, lang: str | None) -> list[str]:
    """Printable lines for a result."""
    lines: list[str] = []
    if explain:
        lines.append(f"variants: {res.variants}" + (f"  (lang={lang})" if lang else ""))
        filt = ", ".join(res.scheme_filter) or "none"
        lines.append(
            f"scheme filter: {filt}"
            + ("  (dropped: < 3 results)" if res.scheme_filter_dropped else "")
        )
        t = res.timings_ms
        lines.append(
            "timings ms: "
            + "  ".join(f"{k}={t.get(k, 0):.0f}" for k in ("embed", "qdrant", "rerank", "total"))
        )
        lines.append(f"confidence: {_fmt(res.confidence)}")
    for i, c in enumerate(res.final, start=1):
        head = f"#{i} {c.doc_id} {_pages(c)} [{c.payload.get('section')}] "
        if explain:
            head += (
                f"dense={_fmt(c.dense)} sparse={_fmt(c.sparse)} rrf={_fmt(c.rrf, 4)} "
                f"fused#{c.fused_rank} rerank={_fmt(c.rerank)}"
            )
        else:
            head += f"score={_fmt(c.final)}"
        lines.append(head)
        lines.append(f"    {snippet(c.text)}")
    if not res.final:
        lines.append("no results")
    return lines


def search(
    query: Annotated[str, typer.Argument(help="The question, in Tamil, English or Tanglish.")],
    lang: Annotated[
        str | None, typer.Option(help="Query language: ta or en (informational until Phase 05).")
    ] = None,
    en: Annotated[str | None, typer.Option("--en", help="English query variant.")] = None,
    ta: Annotated[str | None, typer.Option("--ta", help="Tamil query variant.")] = None,
    k: Annotated[int | None, typer.Option(help="Results to show (default: final_k).")] = None,
    explain: Annotated[bool, typer.Option(help="Show retrieval scores per stage.")] = False,
    section: Annotated[
        str | None, typer.Option(help="Boost chunks of this section (intent).")
    ] = None,
    rerank: Annotated[bool, typer.Option(help="Rerank with the cross-encoder.")] = True,
    root: Annotated[Path | None, typer.Option("--root", help="Repo root.")] = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
    reranker: runtime.RerankerOption = DEFAULT_RERANKER,
) -> None:
    """Hybrid search over the index, printing the top chunks."""
    if lang is not None and lang not in ("ta", "en"):
        raise typer.BadParameter("--lang must be ta or en")
    paths = RepoPaths.resolve(root)
    cfg = load_thresholds(paths.thresholds).retrieval
    resolver = SchemeResolver(load_registry(paths.registry))
    scheme_ids, conf = resolver.confident_ids(query, cfg.scheme_filter_min_confidence)
    embedder = runtime.make_embedder(model)
    rr = runtime.make_reranker(reranker) if rerank else None
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        retriever = Retriever(client, embedder, cfg, reranker=rr)
        res = retriever.search(
            query,
            variants=[en, ta],
            scheme_ids=scheme_ids,
            scheme_confidence=conf,
            intent_section=section,
            k=k,
        )
    for line in render(res, explain, lang):
        typer.echo(line)
