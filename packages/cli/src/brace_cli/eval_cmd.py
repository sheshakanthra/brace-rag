"""``brace eval retrieval | bakeoff | latency`` (docs/06 §5.1, §9; PHASE-03 tasks 03.8-03.10)."""

import json
import statistics
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

import typer

from brace_cli import runtime
from brace_cli.golden_cmd import _split_config, load_known
from brace_cli.paths import RepoPaths, today_ist
from brace_evals.bakeoff import (
    BakeoffConfig,
    BakeoffResult,
    MemoReranker,
    PairEmbedder,
    rank_results,
    results_table,
    run_config,
    to_ranked,
)
from brace_evals.golden import GoldenItem, load_golden
from brace_evals.probe import probe_queries, probe_targets
from brace_evals.provenance import file_sha, git_head
from brace_evals.retrieval import (
    RetrievalReport,
    baseline_from,
    evaluate,
    gate,
    to_json,
    to_markdown,
)
from brace_evals.stats import SplitConfig
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.config import load_thresholds
from brace_rag.corpus.manifest import load_manifest
from brace_rag.corpus.registry import load_registry
from brace_rag.index.embed import DEFAULT_MODEL, Embedder
from brace_rag.index.qdrant_store import alias_target
from brace_rag.ingest.config import load_ingest_config
from brace_rag.ingest.models import Chunk
from brace_rag.ingest.pipeline import chunk_document, extract_document, load_chunks
from brace_rag.ingest.structure import load_sections
from brace_rag.ingest.tokens import hf_counter
from brace_rag.retrieve.hybrid import Retriever
from brace_rag.retrieve.rerank import DEFAULT_RERANKER, Reranker
from brace_rag.yamlio import write_text_atomic

RootOption = Annotated[
    Path | None,
    typer.Option("--root", help="Repo root (default: search upward from the current folder)."),
]
EVAL_K = 10  # Recall@10 needs ten chunks after rerank and diversity


def _run_dir(paths: RepoPaths, suffix: str) -> Path:
    return paths.eval_reports / f"{today_ist().isoformat()}-{git_head(paths.root)}-{suffix}"


def _provenance(
    paths: RepoPaths, collection: str | None, model: str, reranker: str
) -> dict[str, Any]:
    thresholds = load_thresholds(paths.thresholds)
    return {
        "git": f"HEAD {git_head(paths.root)} (working tree not checked)",
        "corpus (manifest sha256)": file_sha(paths.manifest),
        "chunks sha256": file_sha(paths.chunks),
        "rules version": f"registry v{load_registry(paths.registry).version}",
        "thresholds version": thresholds.version,
        "collection": collection or "n/a",
        "embedding model": model,
        "reranker": reranker,
        "query variants": "original only (LLM query_en/query_ta arrive in Phase 05)",
        "LLM cache hit rate": "n/a (no LLM calls in retrieval eval)",
        "date": today_ist().isoformat(),
    }


def _golden_items(paths: RepoPaths) -> tuple[Path, list[GoldenItem]]:
    """golden.yaml, else the template; no file at all means no items."""
    golden = paths.golden if paths.golden.exists() else paths.golden_template
    return golden, (load_golden(golden) if golden.exists() else [])


def _write_json(path: Path, data: Any) -> None:
    write_text_atomic(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def retrieval(
    split: Annotated[str, typer.Option(help="dev | test | all")] = "dev",
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
    rerank: runtime.RerankOption = False,
    reranker: runtime.RerankerOption = DEFAULT_RERANKER,
    ci: Annotated[
        bool, typer.Option(help="Fail if Recall@5 or Hit@5 drops > 0.03 vs the baseline.")
    ] = False,
    write_baseline: Annotated[
        bool, typer.Option(help="Write eval/baselines/retrieval.json from this run (test split).")
    ] = False,
) -> None:
    """Recall@{1,3,5,10}, Hit@k, MRR@10, nDCG@10 on the golden set, pre and post rerank."""
    if split not in ("dev", "test", "all"):
        raise typer.BadParameter("--split must be dev, test or all")
    if write_baseline and split != "test":
        raise typer.BadParameter("the baseline comes from the test split only (docs/06 §9)")
    paths = RepoPaths.resolve(root)
    split_cfg = _split_config(paths)
    if split_cfg is None:
        typer.echo(f"{paths.rel(paths.split_config)} is missing (created in Phase 03).", err=True)
        raise typer.Exit(1)
    golden, items = _golden_items(paths)
    known, _ = load_known(paths)
    cfg = load_thresholds(paths.thresholds).retrieval
    resolver = SchemeResolver(load_registry(paths.registry))
    needs_models = any(
        not i.example and i.verified and i.expected_behavior == "answer" for i in items
    )
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        collection = alias_target(client)
        report: RetrievalReport
        if needs_models:
            retriever = Retriever(
                client,
                runtime.make_embedder(model),
                cfg,
                reranker=runtime.make_reranker(reranker) if rerank else None,
            )

            def search(q: str) -> Any:
                ids, conf = resolver.confident_ids(q, cfg.scheme_filter_min_confidence)
                res = retriever.search(q, scheme_ids=ids, scheme_confidence=conf, k=EVAL_K)
                return (
                    [to_ranked(c) for c in res.fused],
                    [to_ranked(c) for c in res.final],
                    res.confidence,
                )

            report = evaluate(items, split, split_cfg, known.doc_langs, search)
        else:
            report = evaluate(items, split, split_cfg, known.doc_langs, _no_search)
    report.provenance = {
        "golden file": paths.rel(golden),
        **_provenance(paths, collection, model, reranker if rerank else "none"),
    }
    out = _run_dir(paths, split)
    _write_json(out / "retrieval.json", to_json(report))
    write_text_atomic(out / "retrieval.md", to_markdown(report))
    post = report.overall["post"]
    fmt = {k: ("n/a" if v is None else f"{v:.3f}") for k, v in post.items()}
    typer.echo(
        f"{split}: N={report.n} (excluded: {report.excluded or 'none'})  "
        f"recall@5={fmt['recall@5']} hit@5={fmt['hit@5']} mrr@10={fmt['mrr@10']}"
    )
    typer.echo(f"wrote {paths.rel(out / 'retrieval.md')}")
    if write_baseline:
        _write_json(paths.retrieval_baseline, baseline_from(report))
        typer.echo(f"wrote {paths.rel(paths.retrieval_baseline)} (N={report.n})")
    if ci:
        if not paths.retrieval_baseline.exists():
            typer.echo("no baseline: nothing to gate", err=True)
            return
        baseline = json.loads(paths.retrieval_baseline.read_text(encoding="utf-8"))
        fails = gate(report, baseline)
        if not baseline.get("n"):
            typer.echo("baseline has N=0 verified items: gate inactive until it is rebuilt")
        for f in fails:
            typer.echo(f"REGRESSION {f}", err=True)
        if fails:
            raise typer.Exit(1)


def _no_search(_q: str) -> Any:  # pragma: no cover - never called when no item is eligible
    raise AssertionError("no eligible items: search must not run")


# --------------------------------------------------------------------------- bake-off
E5 = "intfloat/multilingual-e5-large-instruct"
QWEN3 = "Qwen/Qwen3-Embedding-0.6B"
INSTRUCT = "Instruct: Given a question, retrieve passages that answer the question\nQuery: "
EMBED_MODELS: dict[str, tuple[str, str]] = {  # key -> (model id, query prefix)
    "bge-m3": (DEFAULT_MODEL, ""),
    "e5-large-instruct": (E5, INSTRUCT),
    "qwen3-emb-0.6b": (QWEN3, INSTRUCT),
}
CHUNK_TARGETS: dict[int, tuple[int, int, int]] = {  # target -> (target_min, target_max, hard_max)
    300: (250, 350, 500),
    450: (350, 500, 700),
    600: (500, 700, 900),
}
# Stage A compares every first-stage dimension on the fused (RRF) ranking: bge-reranker-v2-m3 costs
# ~2.8 s per (query, chunk) pair on CPU, so reranking every configuration is outside the time-box.
# Stage B measures the reranker on the stage-A baseline with a 20-candidate pool (docs/05 §13 cap).
_NR = "none"
DEFAULT_CONFIGS: tuple[BakeoffConfig, ...] = (
    BakeoffConfig("fused", reranker=_NR),
    BakeoffConfig("fused-dense-only", sparse=False, reranker=_NR),
    BakeoffConfig("fused-no-variants", variants=False, reranker=_NR),
    BakeoffConfig("fused-chunk-300", chunk_target=300, reranker=_NR),
    BakeoffConfig("fused-chunk-600", chunk_target=600, reranker=_NR),
    BakeoffConfig("fused-e5+bge-sparse", embed="e5-large-instruct", reranker=_NR),
    BakeoffConfig("fused-qwen3+bge-sparse", embed="qwen3-emb-0.6b", reranker=_NR),
    BakeoffConfig("fused-e5-dense", embed="e5-large-instruct", sparse=False, reranker=_NR),
    BakeoffConfig("fused-qwen3-dense", embed="qwen3-emb-0.6b", sparse=False, reranker=_NR),
    BakeoffConfig("rerank-bge@20", fused_k=20),
)


def rechunk(paths: RepoPaths, target: int) -> list[Chunk]:
    """Chunks of every ingested document at another chunk target (extraction is cached)."""
    cfg = load_ingest_config(paths.ingest_config)
    tmin, tmax, hard = CHUNK_TARGETS[target]
    cfg = cfg.model_copy(
        update={
            "chunk": cfg.chunk.model_copy(
                update={"target_min": tmin, "target_max": tmax, "hard_max": hard}
            )
        }
    )
    manifest = load_manifest(paths.manifest)
    registry = load_registry(paths.registry)
    lexicon = load_sections(paths.sections_config)
    count = hf_counter(cfg.chunk.tokenizer)
    out: list[Chunk] = []
    for doc in manifest.documents:
        pdf = paths.raw_dir / doc.filename
        if not pdf.exists():
            continue
        raw, cached = extract_document(doc, pdf, paths.processed_dir / "cache", cfg, None)
        if not cached:
            typer.echo(f"warning: {doc.doc_id} was re-extracted (cache miss)", err=True)
        out.extend(chunk_document(doc, raw, registry, lexicon, count, cfg)[1])
    return out


def bakeoff(
    root: RootOption = None,
    only: Annotated[
        str | None, typer.Option(help="Comma-separated config names (default: all).")
    ] = None,
) -> None:
    """Compare embedding / sparse / reranker / variants / chunk-size configurations (dev only)."""
    paths = RepoPaths.resolve(root)
    configs = [c for c in DEFAULT_CONFIGS if not only or c.name in only.split(",")]
    registry = load_registry(paths.registry)
    known, _ = load_known(paths)
    thresholds = load_thresholds(paths.thresholds).retrieval
    queries, targets = probe_queries(registry), probe_targets(registry)
    split_cfg = _split_config(paths) or SplitConfig(13, 0.4)
    _, items = _golden_items(paths)
    dev_n = evaluate(items, "dev", split_cfg, known.doc_langs, _no_search).n

    embedders: dict[str, Embedder] = {}
    rerankers: dict[str, Reranker | None] = {"none": None}
    chunk_sets: dict[int, list[Chunk]] = {450: load_chunks(paths.chunks)}

    def embedder_for(key: str, sparse: bool) -> Embedder:
        if "bge-m3" not in embedders:
            embedders["bge-m3"] = runtime.make_embedder(DEFAULT_MODEL)
        if key == "bge-m3":
            return embedders["bge-m3"]
        if key not in embedders:
            from brace_rag.index.embed import DenseSTEmbedder

            model_id, prefix = EMBED_MODELS[key]
            embedders[key] = DenseSTEmbedder(model_id, query_prefix=prefix)
        return PairEmbedder(embedders[key], embedders["bge-m3"]) if sparse else embedders[key]

    results: list[BakeoffResult] = []
    for cfg in configs:
        typer.echo(f"config {cfg.name} ...", err=True)
        if cfg.chunk_target not in chunk_sets:
            chunk_sets[cfg.chunk_target] = rechunk(paths, cfg.chunk_target)
        if cfg.reranker not in rerankers:
            rerankers[cfg.reranker] = MemoReranker(runtime.make_reranker(f"BAAI/{cfg.reranker}"))
        emb = embedder_for(cfg.embed, cfg.sparse)
        res = run_config(
            cfg,
            chunk_sets[cfg.chunk_target],
            emb,
            rerankers[cfg.reranker],
            paths.embedding_cache_dir / "bakeoff",
            thresholds,
            queries,
            targets,
            known.doc_langs,
        )
        results.append(res)
        a = res.probe["all"]
        typer.echo(
            f"  {cfg.name}: hit@5={a['hit@5']:.3f} mrr@10={a['mrr@10']:.3f} "
            f"total={res.latency_ms['total']:.0f} ms/query"
        )
    ranked = rank_results(results)
    out = _run_dir(paths, "bakeoff")
    _write_json(
        out / "bakeoff.json",
        {
            "dev_n": dev_n,
            "selection": "probe hit@5 (dev split has no verified items)"
            if dev_n == 0
            else "dev recall@5",
            "results": [
                {
                    "config": asdict(r.config),
                    "probe": r.probe,
                    "latency_ms": r.latency_ms,
                    "chunks": r.chunks,
                    "index_seconds": r.index_seconds,
                }
                for r in ranked
            ],
        },
    )
    md = [
        "# Retrieval bake-off",
        "",
        f"Golden dev split: N = {dev_n} verified answer item(s). "
        + (
            "Selection therefore uses the **registry probe** (a proxy: scheme names → cited pages; "
            "see `packages/evals/src/brace_evals/probe.py`), not Recall@5."
            if dev_n == 0
            else "Selection uses dev Recall@5."
        ),
        "",
        "Per-form columns are hit@5 for queries written as the English name, the Tamil name",
        "and the first Tanglish alias. Latency is the mean per query on this CPU (no GPU).",
        "",
        *results_table(ranked),
        "",
    ]
    write_text_atomic(out / "bakeoff.md", "\n".join(md))
    typer.echo(f"wrote {paths.rel(out / 'bakeoff.md')}")


# --------------------------------------------------------------------------- latency
def _pct(values: list[float], q: float) -> float:
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, round(q * (len(ordered) - 1))))
    return ordered[idx]


def latency(
    n: Annotated[int, typer.Option(help="Queries to time.")] = 50,
    warmup: Annotated[int, typer.Option(help="Untimed warm-up queries.")] = 3,
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
    rerank: runtime.RerankOption = False,
    reranker: runtime.RerankerOption = DEFAULT_RERANKER,
) -> None:
    """p50/p95 per stage (embed, qdrant, rerank, total) over probe queries on this machine."""
    paths = RepoPaths.resolve(root)
    cfg = load_thresholds(paths.thresholds).retrieval
    queries = probe_queries(load_registry(paths.registry))
    texts = [q.text for q in queries]
    texts = (texts * (n // max(1, len(texts)) + 1))[:n]
    stages: dict[str, list[float]] = {"embed": [], "qdrant": [], "rerank": [], "total": []}
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        retriever = Retriever(
            client,
            runtime.make_embedder(model),
            cfg,
            reranker=runtime.make_reranker(reranker) if rerank else None,
        )
        for t in texts[:warmup]:
            retriever.search(f"{t} warmup")
        for t in texts:
            res = retriever.search(t)
            for k in stages:
                stages[k].append(res.timings_ms[k])
    summary = {
        k: {"p50": _pct(v, 0.5), "p95": _pct(v, 0.95), "mean": statistics.fmean(v)}
        for k, v in stages.items()
    }
    out = _run_dir(paths, "latency")
    _write_json(out / "latency.json", {"n": len(texts), "warmup": warmup, "ms": summary})
    lines = [
        f"# Retrieval latency: {len(texts)} probe queries, {warmup} warm-up, CPU only",
        "",
        "| Stage | p50 ms | p95 ms | mean ms |",
        "|---|---|---|---|",
        *(
            f"| {k} | {s['p50']:.0f} | {s['p95']:.0f} | {s['mean']:.0f} |"
            for k, s in summary.items()
        ),
        "",
    ]
    write_text_atomic(out / "latency.md", "\n".join(lines))
    for line in lines[2:]:
        typer.echo(line)
    typer.echo(f"wrote {paths.rel(out / 'latency.md')}")
