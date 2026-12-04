"""Ingestion orchestration: manifest → pages.jsonl → chunks.jsonl (docs/05 §3-5).

Extraction (layout + repair chain + OCR) runs per page in a process pool and is cached in
``data/processed/cache/<doc_id>.raw.jsonl``, keyed by the PDF's sha256, the page set and the
extraction settings. Structure and chunking are cheap and always re-run from the cache.
"""

import json
import os
import time
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from brace_rag.corpus.manifest import Document, Manifest
from brace_rag.corpus.registry import SchemeRegistry
from brace_rag.ingest.chunk import DocMeta, SchemeRef, build_chunks
from brace_rag.ingest.config import IngestConfig
from brace_rag.ingest.models import Chunk, PageRecord
from brace_rag.ingest.structure import SectionLexicon, remove_headers_footers, to_units
from brace_rag.ingest.tokens import TokenCounter
from brace_rag.yamlio import write_text_atomic

Progress = Callable[[str], None]

# Bump when extraction code changes output (layout, repair chain, OCR, reconciliation): it is part
# of the cache key, so cached pages are re-extracted.
EXTRACTOR_VERSION = 5  # 5: OCR numbers aligned with the text layer's digits


class OcrUnavailableError(RuntimeError):
    """Tesseract or its Tamil data is missing (human install, see docs/03)."""


def check_tesseract(lang: str) -> str:
    """Return the Tesseract version; raise :class:`OcrUnavailableError` if a language is missing."""
    import pytesseract

    try:
        version = str(pytesseract.get_tesseract_version())
        have = set(pytesseract.get_languages(config=""))
    except (pytesseract.TesseractNotFoundError, OSError) as exc:
        raise OcrUnavailableError(f"Tesseract not found: {exc}") from exc
    missing = [lg for lg in lang.split("+") if lg not in have]
    if missing:
        raise OcrUnavailableError(f"Tesseract language data missing: {missing}")
    return version


# --------------------------------------------------------------------------- extraction
@dataclass(frozen=True, slots=True)
class PageTask:
    """One page to extract (picklable for the process pool)."""

    pdf: str
    doc_id: str
    lang: str
    page: int
    config_json: str


def _init_worker() -> None:
    os.environ["OMP_THREAD_LIMIT"] = "1"  # one Tesseract thread per worker process


def extract_page(task: PageTask) -> PageRecord:
    """Layout + repair chain + OCR for one page (runs inside a worker process)."""
    from brace_rag.ingest.extract import open_pdf, read_layout
    from brace_rag.ingest.ocr import TesseractPageOcr
    from brace_rag.ingest.repair import process_page

    t0 = time.perf_counter()
    cfg = IngestConfig.model_validate_json(task.config_json)
    with open_pdf(Path(task.pdf)) as doc:
        page = doc[task.page - 1]
        layout = read_layout(page, task.page)
        ocr = TesseractPageOcr(page, dpi=cfg.ocr.dpi, lang=cfg.ocr.lang)
        record = process_page(task.doc_id, layout, task.lang, cfg, ocr)
    return record.model_copy(update={"extract_seconds": round(time.perf_counter() - t0, 3)})


def _cache_key(doc: Document, pages: list[int], cfg: IngestConfig) -> dict[str, object]:
    return {
        "sha256": doc.sha256,
        "pages": pages,
        "extract_key": cfg.extract_key(),
        "extractor": EXTRACTOR_VERSION,
    }


def _read_jsonl_pages(path: Path) -> list[PageRecord]:
    return [
        PageRecord.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path: Path, rows: Iterable[str]) -> None:
    """Write JSON lines atomically."""
    write_text_atomic(path, "".join(f"{r}\n" for r in rows))


def default_workers(requested: int) -> int:
    """``requested`` or, for 0, cpu_count - 2 capped at 12."""
    if requested > 0:
        return requested
    return max(1, min(12, (os.cpu_count() or 2) - 2))


@dataclass(slots=True)
class DocRun:
    """Outcome of one document."""

    doc_id: str
    pages_total: int
    pages: list[PageRecord] = field(default_factory=list)
    chunks: list[Chunk] = field(default_factory=list)
    seconds: float = 0.0
    cached: bool = False


def extract_document(
    doc: Document,
    pdf: Path,
    cache_dir: Path,
    cfg: IngestConfig,
    pool: ProcessPoolExecutor | None,
    force: bool = False,
    all_pages: bool = False,
) -> tuple[list[PageRecord], bool]:
    """Raw page records for ``doc`` (from cache when valid). Returns (pages, from_cache)."""
    pages = list(range(1, (doc.pages or 0) + 1)) if all_pages else doc.pages_to_ingest()
    key = _cache_key(doc, pages, cfg)
    raw_path = cache_dir / f"{doc.doc_id}.raw.jsonl"
    key_path = cache_dir / f"{doc.doc_id}.raw.key.json"
    fresh = not force and raw_path.exists() and key_path.exists()
    if fresh and json.loads(key_path.read_text(encoding="utf-8")) == key:
        return _read_jsonl_pages(raw_path), True
    config_json = cfg.model_dump_json()
    tasks = [PageTask(str(pdf), doc.doc_id, doc.lang, p, config_json) for p in pages]
    records = list(pool.map(extract_page, tasks)) if pool else [extract_page(t) for t in tasks]
    write_jsonl(raw_path, (r.model_dump_json() for r in records))
    write_text_atomic(key_path, json.dumps(key, indent=2) + "\n")
    return records, False


# --------------------------------------------------------------------------- structure + chunks
def scheme_refs(doc: Document, registry: SchemeRegistry) -> list[SchemeRef]:
    """The registry schemes this document is linked to, with their cited pages in it."""
    refs: list[SchemeRef] = []
    for s in registry.schemes:
        if doc.doc_id not in s.doc_ids and s.scheme_id not in doc.scheme_ids:
            continue
        pages = frozenset(
            r.page for r in [*s.eligibility_pages, *s.status_evidence] if r.doc_id == doc.doc_id
        )
        aliases = tuple(a for a in [*s.aliases.en, *s.aliases.ta] if len(a) >= 3)
        refs.append(SchemeRef(s.scheme_id, s.names.en, s.names.ta, aliases, pages))
    return refs


def chunk_document(
    doc: Document,
    pages: list[PageRecord],
    registry: SchemeRegistry,
    lexicon: SectionLexicon,
    count: TokenCounter,
    cfg: IngestConfig,
) -> tuple[list[PageRecord], list[Chunk]]:
    """Header/footer removal → units → chunks. Returns the final pages and the chunks."""
    final = remove_headers_footers(sorted(pages, key=lambda p: p.page), cfg.layout)
    units = to_units(final, doc.lang, cfg.layout)
    title = doc.title.ta if doc.lang == "ta" and doc.title.ta else doc.title.en
    meta = DocMeta(doc.doc_id, doc.lang, title, doc.published_on, doc.status)
    chunks = build_chunks(units, meta, scheme_refs(doc, registry), lexicon, count, cfg.chunk)
    return final, chunks


def run_ingest(
    manifest: Manifest,
    registry: SchemeRegistry,
    lexicon: SectionLexicon,
    cfg: IngestConfig,
    count: TokenCounter,
    raw_dir: Path,
    processed_dir: Path,
    only: Sequence[str] | None = None,
    workers: int = 0,
    force: bool = False,
    all_pages: bool = False,
    progress: Progress | None = None,
) -> list[DocRun]:
    """Ingest every manifest document (or ``only``); write ``<doc_id>.pages.jsonl`` and the
    combined ``chunks.jsonl`` (chunks of documents not in this run are kept)."""
    say = progress or (lambda _msg: None)
    cache_dir = processed_dir / "cache"
    runs: list[DocRun] = []
    n = default_workers(workers)
    # workers=1 runs in this process (tests, debugging); otherwise a process pool.
    pool = ProcessPoolExecutor(max_workers=n, initializer=_init_worker) if n > 1 else None
    try:
        for doc in manifest.documents:
            if only and doc.doc_id not in only:
                continue
            pdf = raw_dir / doc.filename
            if not pdf.exists():
                say(f"missing    {doc.doc_id} (run `brace corpus fetch`)")
                continue
            t0 = time.perf_counter()
            raw, cached = extract_document(doc, pdf, cache_dir, cfg, pool, force, all_pages)
            pages, chunks = chunk_document(doc, raw, registry, lexicon, count, cfg)
            write_jsonl(
                processed_dir / f"{doc.doc_id}.pages.jsonl", (p.model_dump_json() for p in pages)
            )
            run = DocRun(
                doc.doc_id, doc.pages or 0, pages, chunks, time.perf_counter() - t0, cached
            )
            runs.append(run)
            say(
                f"{'cached' if cached else 'ingested':10} {doc.doc_id}: {len(pages)} page(s), "
                f"{len(chunks)} chunk(s), {run.seconds:.1f}s"
            )
    finally:
        if pool is not None:
            pool.shutdown()
    _merge_chunks(processed_dir / "chunks.jsonl", runs)
    return runs


def _merge_chunks(path: Path, runs: list[DocRun]) -> None:
    redone = {r.doc_id for r in runs}
    kept: list[str] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and json.loads(line)["doc_id"] not in redone:
                kept.append(line)
    fresh = [c.model_dump_json() for r in runs for c in r.chunks]
    write_jsonl(path, [*kept, *fresh])


def load_chunks(path: Path) -> list[Chunk]:
    """Read ``chunks.jsonl``."""
    if not path.exists():
        return []
    return [
        Chunk.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_pages(processed_dir: Path, doc_id: str) -> list[PageRecord]:
    """Read ``<doc_id>.pages.jsonl`` (empty if absent)."""
    path = processed_dir / f"{doc_id}.pages.jsonl"
    return _read_jsonl_pages(path) if path.exists() else []
