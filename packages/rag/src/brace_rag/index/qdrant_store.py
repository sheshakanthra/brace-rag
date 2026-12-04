"""Qdrant collections for chunks (docs/05 §6).

- One collection per corpus version and model: ``chunks_<corpus_version>_<model>``, with a named
  dense vector ``dense`` (cosine) and, for models that have one, a sparse vector ``sparse``.
- The alias ``chunks`` points at the live collection. Reindexing is blue/green: build a new
  collection, smoke-test it, then :func:`set_alias`.
- Dual mode, same code path: ``QDRANT_URL`` -> server, otherwise ``QDRANT_PATH`` -> embedded local
  mode (tests, CI, laptops without Docker).
"""

import hashlib
import json
import uuid
import warnings
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from brace_rag.index.embed import Encoded, model_slug, text_sha
from brace_rag.ingest.models import Chunk

ALIAS = "chunks"
DENSE = "dense"
SPARSE = "sparse"
PAYLOAD_INDEXES: dict[str, qm.PayloadSchemaType] = {
    "scheme_ids": qm.PayloadSchemaType.KEYWORD,
    "section": qm.PayloadSchemaType.KEYWORD,
    "lang": qm.PayloadSchemaType.KEYWORD,
    "doc_id": qm.PayloadSchemaType.KEYWORD,
    "doc_status": qm.PayloadSchemaType.KEYWORD,
}


class StoreConfigError(ValueError):
    """Neither QDRANT_URL nor QDRANT_PATH is usable."""


@contextmanager
def open_client(url: str | None = None, path: Path | None = None) -> Iterator[QdrantClient]:
    """A client for the server at ``url`` or, without one, the embedded store at ``path``."""
    if url:
        client = QdrantClient(url=url, timeout=60)
    elif path is not None:
        path.mkdir(parents=True, exist_ok=True)
        client = QdrantClient(path=str(path))
    else:
        raise StoreConfigError("set QDRANT_URL (server) or QDRANT_PATH (embedded local mode)")
    try:
        yield client
    finally:
        client.close()


def corpus_version(chunks: Sequence[Chunk]) -> str:
    """8-hex fingerprint of the chunk set: ids plus embed-text hashes, order-independent."""
    keys = sorted(f"{c.chunk_id}:{text_sha(c.embed_text)}" for c in chunks)
    return hashlib.sha1("\n".join(keys).encode(), usedforsecurity=False).hexdigest()[:8]


def collection_name(version: str, model_id: str) -> str:
    """``chunks_<corpus_version>_<model>``."""
    return f"chunks_{version}_{model_slug(model_id)}"


def point_id(chunk_id: str) -> str:
    """Deterministic UUID for a 16-hex chunk id (Qdrant ids are uints or UUIDs)."""
    return str(uuid.UUID(hex=chunk_id.ljust(32, "0")))


def chunk_payload(chunk: Chunk) -> dict[str, Any]:
    """Everything the retriever and UI need; the embed text stays out (display != embed text)."""
    payload = chunk.model_dump(mode="json", exclude={"embed_text"})
    payload["embed_sha"] = text_sha(chunk.embed_text)
    return payload


def as_float16(vec: Sequence[float]) -> list[float]:
    """Round to float16 and back: the precision the artifact stores, so round trips are exact."""
    return np.asarray(vec, dtype=np.float16).astype(np.float32).tolist()


def create_collection(
    client: QdrantClient, name: str, dim: int, sparse: bool, recreate: bool = False
) -> None:
    """Create ``name`` (dense cosine + optional sparse) with the payload indexes."""
    if client.collection_exists(name):
        if not recreate:
            raise FileExistsError(f"collection {name} exists (use recreate)")
        client.delete_collection(name)
    client.create_collection(
        name,
        vectors_config={DENSE: qm.VectorParams(size=dim, distance=qm.Distance.COSINE)},
        sparse_vectors_config={SPARSE: qm.SparseVectorParams()} if sparse else None,
    )
    with warnings.catch_warnings():
        # Embedded mode ignores payload indexes (filters still work); the server uses them.
        warnings.filterwarnings("ignore", message="Payload indexes have no effect")
        for field, schema in PAYLOAD_INDEXES.items():
            client.create_payload_index(name, field_name=field, field_schema=schema)


def make_point(pid: str, payload: dict[str, Any], enc: Encoded, sparse: bool) -> qm.PointStruct:
    """A point with named dense (+ sparse) vectors."""
    vector: dict[str, Any] = {DENSE: as_float16(enc.dense)}
    if sparse:
        vector[SPARSE] = qm.SparseVector(
            indices=list(enc.sparse.indices), values=list(enc.sparse.values)
        )
    return qm.PointStruct(id=pid, vector=vector, payload=payload)


def upsert_points(
    client: QdrantClient, name: str, points: Sequence[qm.PointStruct], batch: int = 64
) -> None:
    """Upsert in batches (in point-id order) and wait for each batch.

    A fixed insertion order makes equal-score ties resolve the same way in a built collection and
    in one loaded from the artifact.
    """
    ordered = sorted(points, key=lambda p: str(p.id))
    for i in range(0, len(ordered), batch):
        client.upsert(name, points=ordered[i : i + batch], wait=True)


def upsert_chunks(
    client: QdrantClient,
    name: str,
    chunks: Sequence[Chunk],
    encoded: Sequence[Encoded],
    sparse: bool,
    model_id: str,
) -> int:
    """Upsert chunks with their embeddings (payload records ``embed_model``). Returns the count."""
    points = [
        make_point(point_id(c.chunk_id), {**chunk_payload(c), "embed_model": model_id}, e, sparse)
        for c, e in zip(chunks, encoded, strict=True)
    ]
    upsert_points(client, name, points)
    return len(points)


def alias_target(client: QdrantClient, alias: str = ALIAS) -> str | None:
    """The collection ``alias`` points at, if any."""
    for a in client.get_aliases().aliases:
        if a.alias_name == alias:
            return a.collection_name
    return None


def set_alias(client: QdrantClient, collection: str, alias: str = ALIAS) -> str | None:
    """Atomically point ``alias`` at ``collection``; returns the previous target (kept, not
    deleted: blue/green keeps the old collection for one release)."""
    if not client.collection_exists(collection):
        raise KeyError(f"no collection {collection}")
    previous = alias_target(client, alias)
    ops: list[qm.CreateAliasOperation | qm.DeleteAliasOperation] = []
    if previous is not None:
        ops.append(qm.DeleteAliasOperation(delete_alias=qm.DeleteAlias(alias_name=alias)))
    ops.append(
        qm.CreateAliasOperation(
            create_alias=qm.CreateAlias(collection_name=collection, alias_name=alias)
        )
    )
    client.update_collection_aliases(change_aliases_operations=ops)
    return previous


def version_from_name(name: str) -> str:
    """The corpus version inside ``chunks_<version>_<model>`` (``""`` for other names)."""
    parts = name.split("_", 2)
    return parts[1] if len(parts) == 3 and parts[0] == "chunks" else ""


def describe(client: QdrantClient, name: str) -> tuple[int, str, bool]:
    """``(points, embed_model, has_sparse)`` of a collection."""
    count = client.count(name, exact=True).count
    sample, _ = client.scroll(name, limit=1, with_payload=True, with_vectors=False)
    model = str((sample[0].payload or {}).get("embed_model", "")) if sample else ""
    sparse_cfg = client.get_collection(name).config.params.sparse_vectors or {}
    return count, model, SPARSE in sparse_cfg


def scroll_all(client: QdrantClient, name: str) -> list[qm.Record]:
    """Every point with payload and vectors (for export)."""
    out: list[qm.Record] = []
    offset: Any = None
    while True:
        batch, offset = client.scroll(
            name, limit=256, offset=offset, with_payload=True, with_vectors=True
        )
        out.extend(batch)
        if offset is None:
            return sorted(out, key=lambda r: str(r.id))


def dumps_payload(payload: dict[str, Any]) -> str:
    """Canonical JSON for a payload (stable artifact bytes)."""
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
