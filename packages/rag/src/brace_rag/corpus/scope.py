"""Scheme-scoped ingestion ranges (ADR-021). Pure functions.

Corpus v1 ingests only the pages the scheme registry cites (``eligibility_pages`` and
``status_evidence``) plus ``context`` pages on each side, instead of all 4,390 pages of the Policy
Notes, most of which is department budget text unrelated to the 22 schemes. The ranges are written
into ``data/manifest.yaml`` (``ingest_pages``) so a run is reproducible from the manifest alone.
"""

from dataclasses import dataclass

from brace_rag.corpus.manifest import Manifest, compress_ranges
from brace_rag.corpus.registry import SchemeRegistry


@dataclass(frozen=True, slots=True)
class DocScope:
    """The ingest ranges for one document and how many pages they hold."""

    doc_id: str
    pages_total: int | None
    ranges: list[str]
    pages: int
    cited: list[int]


def cited_pages(registry: SchemeRegistry) -> dict[str, set[int]]:
    """doc_id -> every page the registry cites for any scheme."""
    out: dict[str, set[int]] = {}
    for scheme in registry.schemes:
        for ref in [*scheme.eligibility_pages, *scheme.status_evidence]:
            out.setdefault(ref.doc_id, set()).add(ref.page)
    return out


def scope_ranges(registry: SchemeRegistry, manifest: Manifest, context: int) -> list[DocScope]:
    """Ranges per manifest document: cited pages +- ``context``, clipped and merged. A document the
    registry never cites gets an empty range list (nothing ingested) and is reported."""
    cited = cited_pages(registry)
    out: list[DocScope] = []
    for doc in manifest.documents:
        pages = cited.get(doc.doc_id, set())
        last = doc.pages or max(pages, default=0) + context
        selected = {
            q for p in pages for q in range(max(1, p - context), min(last, p + context) + 1)
        }
        out.append(
            DocScope(
                doc_id=doc.doc_id,
                pages_total=doc.pages,
                ranges=compress_ranges(sorted(selected)),
                pages=len(selected),
                cited=sorted(pages),
            )
        )
    return out


def apply_scope(manifest: Manifest, scopes: list[DocScope]) -> Manifest:
    """A copy of the manifest with ``ingest_pages`` set from ``scopes``."""
    by_id = {s.doc_id: s for s in scopes}
    docs = [
        d.model_copy(update={"ingest_pages": by_id[d.doc_id].ranges}) if d.doc_id in by_id else d
        for d in manifest.documents
    ]
    return manifest.model_copy(update={"documents": docs})
