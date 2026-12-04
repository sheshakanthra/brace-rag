"""Build a Qdrant collection from ``data/processed/chunks.jsonl`` (docs/05 §6)."""

import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from qdrant_client import QdrantClient

from brace_rag.index.embed import Embedder, EmbeddingCache, embed_with_cache
from brace_rag.index.qdrant_store import (
    DENSE,
    SPARSE,
    collection_name,
    corpus_version,
    create_collection,
    set_alias,
    upsert_chunks,
)
from brace_rag.ingest.models import Chunk


@dataclass(frozen=True, slots=True)
class BuildResult:
    """What :func:`build_index` did."""

    collection: str
    corpus_version: str
    count: int
    embedded: int
    cached: int
    seconds: float
    alias_previous: str | None
    alias_set: bool


def _layout(client: QdrantClient, name: str) -> tuple[int, bool]:
    """``(dense dim, has sparse)`` of an existing collection."""
    params = client.get_collection(name).config.params
    vectors: Any = params.vectors
    return int(vectors[DENSE].size), SPARSE in (params.sparse_vectors or {})


def build_index(
    client: QdrantClient,
    chunks: Sequence[Chunk],
    embedder: Embedder,
    cache: EmbeddingCache,
    use_sparse: bool = True,
    swap_alias: bool = True,
) -> BuildResult:
    """Embed (cache-aware), create ``chunks_<version>_<model>``, upsert, optionally swap the alias.

    An existing collection with the same name holds the same chunks and model. When its vector
    layout also matches, points are upserted in place (same ids, idempotent) instead of deleting
    the collection: deleting would drop the live ``chunks`` alias while serving. A layout mismatch
    (e.g. dense-only vs hybrid) recreates it. The previous alias target is kept (blue/green).
    """
    t0 = time.perf_counter()
    version = corpus_version(chunks)
    name = collection_name(version, embedder.model_id)
    vectors, embedded = embed_with_cache(
        embedder, [(c.chunk_id, c.embed_text) for c in chunks], cache
    )
    sparse = use_sparse and embedder.has_sparse
    if not (client.collection_exists(name) and _layout(client, name) == (embedder.dim, sparse)):
        create_collection(client, name, embedder.dim, sparse, recreate=True)
    upsert_chunks(client, name, chunks, vectors, sparse, embedder.model_id)
    previous = set_alias(client, name) if swap_alias else None
    return BuildResult(
        collection=name,
        corpus_version=version,
        count=len(chunks),
        embedded=embedded,
        cached=len(chunks) - embedded,
        seconds=time.perf_counter() - t0,
        alias_previous=previous,
        alias_set=swap_alias,
    )
