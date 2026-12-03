"""``brace ingest run | sections-sample | sections-score`` and ``brace corpus scope``."""

import random
import time
from pathlib import Path
from typing import Annotated

import typer

from brace_cli.paths import RepoPaths, today_ist
from brace_rag.corpus.manifest import load_manifest, save_manifest
from brace_rag.corpus.registry import load_registry
from brace_rag.corpus.scope import apply_scope, scope_ranges
from brace_rag.ingest.config import load_ingest_config
from brace_rag.ingest.models import Chunk
from brace_rag.ingest.pipeline import (
    OcrUnavailableError,
    check_tesseract,
    default_workers,
    load_chunks,
    load_pages,
    run_ingest,
)
from brace_rag.ingest.report import RunInfo, render_samples, render_summary
from brace_rag.ingest.structure import load_sections
from brace_rag.ingest.tokens import TokenCounter, hf_counter, whitespace_counter
from brace_rag.yamlio import read_yaml, write_text_atomic, write_yaml

RootOption = Annotated[
    Path | None,
    typer.Option("--root", help="Repo root (default: search upward from the current folder)."),
]

SAMPLE_HEADER = (
    "# Section-classifier check sample (Phase 02, task 02.5). A DEV ARTIFACT, not ground truth.\n"
    "# Written by `brace ingest sections-sample`; `label` filled in by reading each excerpt\n"
    "# (eligibility | benefits | documents | process | contact | general) WITHOUT looking at the\n"
    "# classifier's output. Scored by `brace ingest sections-score`.\n"
)


def scope(
    root: RootOption = None,
    context: Annotated[
        int | None, typer.Option(help="Pages on each side of a cited page (default: config).")
    ] = None,
    write: Annotated[
        bool, typer.Option(help="Write ingest_pages into data/manifest.yaml.")
    ] = False,
) -> None:
    """Derive per-document ingest ranges from rules/registry.yaml (ADR-021)."""
    paths = RepoPaths.resolve(root)
    cfg = load_ingest_config(paths.ingest_config)
    ctx = cfg.chunk.context_pages if context is None else context
    manifest = load_manifest(paths.manifest)
    scopes = scope_ranges(load_registry(paths.registry), manifest, ctx)
    total = sum(s.pages_total or 0 for s in scopes)
    chosen = sum(s.pages for s in scopes)
    for s in scopes:
        typer.echo(f"{s.doc_id:45} {s.pages:4} of {s.pages_total or '?':>4}  {', '.join(s.ranges)}")
        if not s.ranges:
            typer.echo(f"  warning: {s.doc_id} has no registry-cited pages: nothing ingested")
    typer.echo(f"{chosen} of {total} pages in scope (context ±{ctx}).")
    if write:
        save_manifest(paths.manifest, apply_scope(manifest, scopes))
        typer.echo(f"Wrote ingest_pages into {paths.rel(paths.manifest)}.")


def run(
    root: RootOption = None,
    doc: Annotated[
        list[str] | None, typer.Option("--doc", help="Only these doc_ids (repeatable).")
    ] = None,
    workers: Annotated[int, typer.Option(help="OCR worker processes (0 = auto).")] = 0,
    force: Annotated[bool, typer.Option(help="Ignore the extraction cache.")] = False,
    all_pages: Annotated[
        bool, typer.Option(help="Ignore ingest_pages and ingest every page (slow).")
    ] = False,
    fast_tokens: Annotated[
        bool, typer.Option(help="Count tokens by whitespace instead of bge-m3 (debug only).")
    ] = False,
) -> None:
    """Extract, repair/OCR, normalize and chunk -> data/processed/; write the ingestion reports."""
    paths = RepoPaths.resolve(root)
    cfg = load_ingest_config(paths.ingest_config)
    try:
        tesseract = check_tesseract(cfg.ocr.lang)
    except OcrUnavailableError as exc:
        typer.echo(f"{exc}. Install Tesseract 5 with `tam` (docs/03-TECH-STACK.md).", err=True)
        raise typer.Exit(2) from exc
    manifest = load_manifest(paths.manifest)
    registry = load_registry(paths.registry)
    lexicon = load_sections(paths.sections_config)
    counter: TokenCounter = whitespace_counter if fast_tokens else hf_counter(cfg.chunk.tokenizer)
    n_workers = default_workers(workers or cfg.ocr.workers)
    t0 = time.perf_counter()
    runs = run_ingest(
        manifest,
        registry,
        lexicon,
        cfg,
        counter,
        paths.raw_dir,
        paths.processed_dir,
        only=doc,
        workers=n_workers,
        force=force,
        all_pages=all_pages,
        progress=lambda msg: typer.echo(msg, err=True),
    )
    wall = time.perf_counter() - t0
    pages_by_doc = {d.doc_id: load_pages(paths.processed_dir, d.doc_id) for d in manifest.documents}
    pages_by_doc = {k: v for k, v in pages_by_doc.items() if v}
    chunks = load_chunks(paths.processed_dir / "chunks.jsonl")
    info = RunInfo(
        today=today_ist(),
        tesseract=tesseract,
        tokenizer="whitespace (debug)" if fast_tokens else cfg.chunk.tokenizer,
        workers=n_workers,
        wall_seconds=wall,
        cached_docs=sum(r.cached for r in runs),
    )
    write_text_atomic(
        paths.ingestion_summary, render_summary(manifest, pages_by_doc, chunks, cfg, info)
    )
    write_text_atomic(paths.ingestion_samples, render_samples(manifest, chunks, today_ist()))
    typer.echo(
        f"{len(pages_by_doc)}/{len(manifest.documents)} docs, "
        f"{sum(len(v) for v in pages_by_doc.values())} pages, {len(chunks)} chunks "
        f"in {wall:.0f}s. Wrote {paths.rel(paths.ingestion_summary)} and "
        f"{paths.rel(paths.ingestion_samples)}."
    )


def _stratified(chunks: list[Chunk], n: int, seed: str) -> list[Chunk]:
    """``n`` chunks spread over documents round-robin, deterministic."""
    rng = random.Random(seed)  # noqa: S311 - sampling, not security
    by_doc: dict[str, list[Chunk]] = {}
    for c in sorted(chunks, key=lambda c: c.chunk_id):
        by_doc.setdefault(c.doc_id, []).append(c)
    for lst in by_doc.values():
        rng.shuffle(lst)
    out: list[Chunk] = []
    while len(out) < n and any(by_doc.values()):
        for doc_id in sorted(by_doc):
            if by_doc[doc_id] and len(out) < n:
                out.append(by_doc[doc_id].pop())
    return out


def sections_sample(
    root: RootOption = None,
    n: Annotated[int, typer.Option(help="Chunks in the sample.")] = 50,
    overwrite: Annotated[bool, typer.Option(help="Replace an existing sample file.")] = False,
) -> None:
    """Write data/labels/sections.sample.yaml: n chunks with empty labels (no predictions)."""
    paths = RepoPaths.resolve(root)
    if paths.sections_sample.exists() and not overwrite:
        typer.echo(f"{paths.rel(paths.sections_sample)} exists (use --overwrite).", err=True)
        raise typer.Exit(1)
    chunks = load_chunks(paths.processed_dir / "chunks.jsonl")
    items = [
        {
            "chunk_id": c.chunk_id,
            "doc_id": c.doc_id,
            "page": c.page_start,
            "heading": c.heading_path[-1] if c.heading_path else "",
            "excerpt": " ".join(c.text.split())[:400],
            "label": None,
        }
        for c in _stratified(chunks, n, "sections-sample-v1")
    ]
    write_yaml(paths.sections_sample, {"version": 1, "items": items}, header=SAMPLE_HEADER)
    typer.echo(f"Wrote {len(items)} items to {paths.rel(paths.sections_sample)}.")


def sections_score(root: RootOption = None) -> None:
    """Accuracy of the section classifier against data/labels/sections.sample.yaml."""
    paths = RepoPaths.resolve(root)
    data = read_yaml(paths.sections_sample)
    if not isinstance(data, dict):
        raise typer.BadParameter(f"{paths.rel(paths.sections_sample)}: not a mapping")
    raw_items = data.get("items")
    items = raw_items if isinstance(raw_items, list) else []
    by_id = {c.chunk_id: c for c in load_chunks(paths.processed_dir / "chunks.jsonl")}
    correct = scored = missing = 0
    for raw in items:
        if not isinstance(raw, dict) or raw.get("label") is None:
            continue
        chunk = by_id.get(str(raw.get("chunk_id")))
        if chunk is None:
            missing += 1
            continue
        scored += 1
        if chunk.section == raw["label"]:
            correct += 1
        else:
            typer.echo(
                f"miss {chunk.chunk_id} {chunk.doc_id} p{chunk.page_start}: "
                f"label={raw['label']} predicted={chunk.section}"
            )
    acc = correct / scored if scored else 0.0
    typer.echo(
        f"section accuracy: {correct}/{scored} = {acc:.3f} ({missing} labeled chunk(s) "
        "no longer exist)"
    )
