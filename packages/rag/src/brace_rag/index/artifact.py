"""Portable index artifact: ``data/index/{chunks.parquet,meta.json}`` (docs/05 §6, ADR-007).

Production never runs ingestion or document embedding: it loads this artifact into Qdrant.
Dense vectors are stored as float16 (the collection is built from float16-rounded vectors too, so
export -> load is exact), sparse vectors as int32 indices + float32 values, payloads as canonical
JSON.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from brace_rag.index.embed import Encoded, SparseVec
from brace_rag.index.qdrant_store import (
    ALIAS,
    DENSE,
    SPARSE,
    alias_target,
    create_collection,
    describe,
    dumps_payload,
    make_point,
    scroll_all,
    set_alias,
    upsert_points,
    version_from_name,
)

FORMAT_VERSION = 1
PARQUET = "chunks.parquet"
META = "meta.json"
_SCHEMA = pa.schema(
    [
        ("point_id", pa.string()),
        ("chunk_id", pa.string()),
        ("dense", pa.list_(pa.float16())),
        ("sparse_indices", pa.list_(pa.int32())),
        ("sparse_values", pa.list_(pa.float32())),
        ("payload", pa.string()),
    ]
)


class IndexMeta(BaseModel):
    """``data/index/meta.json``."""

    model_config = ConfigDict(extra="forbid")

    format_version: int = FORMAT_VERSION
    collection: str
    corpus_version: str
    model_id: str
    dim: int = Field(gt=0)
    has_sparse: bool
    count: int = Field(ge=0)
    dense_dtype: str = "float16"
    parquet_sha256: str
    created_at: str


@dataclass(frozen=True, slots=True)
class ExportResult:
    """Paths and sizes written by :func:`export_collection`."""

    parquet: Path
    meta: Path
    parquet_bytes: int
    meta_bytes: int
    count: int


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _vectors(record: qm.Record) -> tuple[list[float], SparseVec]:
    vec: Any = record.vector
    dense = list(vec[DENSE])
    sp = vec.get(SPARSE)
    sparse = SparseVec(tuple(sp.indices), tuple(sp.values)) if sp is not None else SparseVec()
    return dense, sparse


def export_collection(client: QdrantClient, collection: str, out_dir: Path) -> ExportResult:
    """Write every point of ``collection`` to ``out_dir`` as the index artifact."""
    _, model_id, has_sparse = describe(client, collection)
    corpus_version = version_from_name(collection)
    records = scroll_all(client, collection)
    rows: dict[str, list[Any]] = {k: [] for k in _SCHEMA.names}
    dim = 0
    for r in records:
        dense, sparse = _vectors(r)
        dim = len(dense)
        payload = r.payload or {}
        rows["point_id"].append(str(r.id))
        rows["chunk_id"].append(str(payload.get("chunk_id", "")))
        rows["dense"].append(np.asarray(dense, dtype=np.float16))
        rows["sparse_indices"].append(list(sparse.indices))
        rows["sparse_values"].append(list(sparse.values))
        rows["payload"].append(dumps_payload(payload))
    table = pa.table(
        {
            "point_id": pa.array(rows["point_id"], pa.string()),
            "chunk_id": pa.array(rows["chunk_id"], pa.string()),
            "dense": pa.array(rows["dense"], pa.list_(pa.float16())),
            "sparse_indices": pa.array(rows["sparse_indices"], pa.list_(pa.int32())),
            "sparse_values": pa.array(rows["sparse_values"], pa.list_(pa.float32())),
            "payload": pa.array(rows["payload"], pa.string()),
        },
        schema=_SCHEMA,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet = out_dir / PARQUET
    pq.write_table(table, parquet, compression="zstd")
    meta = IndexMeta(
        collection=collection,
        corpus_version=corpus_version,
        model_id=model_id,
        dim=dim,
        has_sparse=has_sparse,
        count=len(records),
        parquet_sha256=_sha256(parquet),
        created_at=datetime.now(UTC).isoformat(timespec="seconds"),
    )
    meta_path = out_dir / META
    meta_path.write_text(meta.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return ExportResult(
        parquet, meta_path, parquet.stat().st_size, meta_path.stat().st_size, len(records)
    )


def read_meta(index_dir: Path) -> IndexMeta:
    """Parse ``meta.json``."""
    return IndexMeta.model_validate_json((index_dir / META).read_text(encoding="utf-8"))


class ArtifactIntegrityError(ValueError):
    """The parquet file does not match the hash in meta.json."""


def load_artifact(
    client: QdrantClient, index_dir: Path, collection: str | None = None, recreate: bool = True
) -> tuple[IndexMeta, str]:
    """Rebuild a collection from the artifact. Returns (meta, collection name)."""
    meta = read_meta(index_dir)
    parquet = index_dir / PARQUET
    if _sha256(parquet) != meta.parquet_sha256:
        raise ArtifactIntegrityError(f"{parquet} does not match meta.json parquet_sha256")
    name = collection or meta.collection
    create_collection(client, name, meta.dim, meta.has_sparse, recreate=recreate)
    points = [
        make_point(
            r["point_id"],
            json.loads(r["payload"]),
            Encoded(
                tuple(float(x) for x in r["dense"]),
                SparseVec(tuple(r["sparse_indices"]), tuple(r["sparse_values"])),
            ),
            meta.has_sparse,
        )
        for r in pq.read_table(parquet).to_pylist()
    ]
    upsert_points(client, name, points)
    return meta, name


def sync_artifact(client: QdrantClient, index_dir: Path, alias: str = ALIAS) -> str | None:
    """Make ``alias`` serve the artifact in ``index_dir`` (docs/10 §6, the server's start-up path).

    Nothing happens when the alias already points at the artifact's collection, so a restart is
    cheap. Otherwise the collection is rebuilt from the artifact (checksum first) and the alias
    swapped to it; the previous collection is kept for a rollback (blue/green). Returns the
    collection loaded, or None when it was already live."""
    meta = read_meta(index_dir)
    if alias_target(client, alias) == meta.collection:
        return None
    _, name = load_artifact(client, index_dir)
    set_alias(client, name, alias)
    return name
