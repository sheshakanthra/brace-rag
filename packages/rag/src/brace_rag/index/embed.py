"""Dense + sparse text embeddings (docs/05 §6).

``Embedder`` is the seam: :class:`BGEM3Embedder` wraps ``FlagEmbedding.BGEM3FlagModel`` (dense
1024 + sparse lexical weights from one model), :class:`FakeEmbedder` is a deterministic hash
embedder for tests. Document embeddings are cached on disk by ``(chunk_id, sha1(embed_text),
model)`` so a re-index only embeds new or changed chunks.
"""

import hashlib
import math
import re
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import pyarrow as pa
import pyarrow.parquet as pq

DEFAULT_MODEL = "BAAI/bge-m3"
DENSE_DIM = 1024


@dataclass(frozen=True, slots=True)
class SparseVec:
    """A sparse vector: sorted, unique ``indices`` with matching ``values``."""

    indices: tuple[int, ...] = ()
    values: tuple[float, ...] = ()

    @classmethod
    def from_weights(cls, weights: dict[Any, Any]) -> "SparseVec":
        """From a ``{token_id: weight}`` mapping (bge-m3 ``lexical_weights`` keys are strings)."""
        items = sorted((int(k), float(v)) for k, v in weights.items() if float(v) > 0)
        return cls(tuple(i for i, _ in items), tuple(v for _, v in items))

    def dot(self, other: "SparseVec") -> float:
        """Sparse dot product (the score Qdrant computes for sparse vectors)."""
        theirs = dict(zip(other.indices, other.values, strict=True))
        return sum(v * theirs.get(i, 0.0) for i, v in zip(self.indices, self.values, strict=True))


@dataclass(frozen=True, slots=True)
class Encoded:
    """One text's embeddings. ``dense`` is L2-normalized; ``sparse`` may be empty (dense-only)."""

    dense: tuple[float, ...]
    sparse: SparseVec = field(default_factory=SparseVec)


class Embedder(Protocol):
    """Anything that turns texts into dense (+ optional sparse) vectors."""

    @property
    def model_id(self) -> str: ...

    @property
    def dim(self) -> int: ...

    @property
    def has_sparse(self) -> bool: ...

    def encode_docs(self, texts: Sequence[str]) -> list[Encoded]: ...

    def encode_query(self, text: str) -> Encoded: ...


MODEL_FILES = (
    "*.json",
    "*.txt",
    "*.model",
    "pytorch_model.bin",
    "model.safetensors",
    "*.pt",
    "1_Pooling/*",
)


def local_model_path(model_id: str) -> str:  # pragma: no cover - network / HF cache
    """A local snapshot of ``model_id`` with the PyTorch files only.

    FlagEmbedding's own download fetches the whole repository, including a 2.2 GB ONNX copy of
    bge-m3 we never use; passing a local path avoids that.
    """
    if Path(model_id).is_dir():
        return model_id
    from huggingface_hub import snapshot_download

    return snapshot_download(model_id, allow_patterns=list(MODEL_FILES), ignore_patterns=["onnx/*"])


def model_slug(model_id: str) -> str:
    """``BAAI/bge-m3`` -> ``bge-m3`` (lowercase, safe in collection and file names)."""
    return re.sub(r"[^a-z0-9]+", "-", model_id.rsplit("/", 1)[-1].lower()).strip("-")


def _normalize(vec: Sequence[float]) -> tuple[float, ...]:
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return tuple(float(x) / norm for x in vec)


class FakeEmbedder:
    """Deterministic bag-of-tokens hash embedder: same text, same vectors; no model download.

    Texts sharing words get similar dense vectors and overlapping sparse indices, which is enough
    to test fusion, filtering and ranking end to end.
    """

    def __init__(self, dim: int = 64, model_id: str = "fake/hash-embedder") -> None:
        self._dim = dim
        self._model_id = model_id

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def dim(self) -> int:
        return self._dim

    @property
    def has_sparse(self) -> bool:
        return True

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return re.findall(r"\w+", text.casefold())

    @staticmethod
    def _hash(token: str) -> int:
        return int.from_bytes(
            hashlib.sha1(token.encode(), usedforsecurity=False).digest()[:4], "big"
        )

    def _encode(self, text: str) -> Encoded:
        dense = [0.0] * self._dim
        weights: dict[int, float] = {}
        for tok in self._tokens(text):
            h = self._hash(tok)
            dense[h % self._dim] += 1.0 if (h >> 8) % 2 else -1.0
            weights[h % 50_000] = weights.get(h % 50_000, 0.0) + 0.1
        if not any(dense):
            dense[0] = 1.0
        return Encoded(_normalize(dense), SparseVec.from_weights(weights))

    def encode_docs(self, texts: Sequence[str]) -> list[Encoded]:
        return [self._encode(t) for t in texts]

    def encode_query(self, text: str) -> Encoded:
        return self._encode(text)


class BGEM3Embedder:  # pragma: no cover - needs the 2.2 GB model; covered by `slow` tests
    """``BAAI/bge-m3`` via FlagEmbedding: dense (CLS, normalized) + sparse lexical weights.

    fp16 only on a GPU. Query embeddings are LRU-cached (docs/05 §13).
    """

    def __init__(
        self,
        model_id: str = DEFAULT_MODEL,
        batch_size: int = 8,
        max_length: int = 1024,
        query_cache_size: int = 2048,
    ) -> None:
        import torch
        from FlagEmbedding import BGEM3FlagModel

        gpu = torch.cuda.is_available()
        self._model = BGEM3FlagModel(
            local_model_path(model_id), use_fp16=gpu, devices="cuda:0" if gpu else "cpu"
        )
        self._model_id = model_id
        self._batch = batch_size
        self._max_length = max_length
        self._cache: OrderedDict[str, Encoded] = OrderedDict()
        self._cache_size = query_cache_size

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def dim(self) -> int:
        return DENSE_DIM

    @property
    def has_sparse(self) -> bool:
        return True

    def _run(self, texts: Sequence[str], batch_size: int) -> list[Encoded]:
        out = self._model.encode(
            list(texts),
            batch_size=batch_size,
            max_length=self._max_length,
            return_dense=True,
            return_sparse=True,
            return_colbert_vecs=False,
        )
        dense: Any = out["dense_vecs"]  # ndarray (n, 1024)
        lexical: Any = out["lexical_weights"]  # list of {token_id: weight}
        return [
            Encoded(_normalize(dense[i].tolist()), SparseVec.from_weights(lexical[i]))
            for i in range(len(texts))
        ]

    def encode_docs(self, texts: Sequence[str]) -> list[Encoded]:
        return self._run(texts, self._batch) if texts else []

    def encode_query(self, text: str) -> Encoded:
        hit = self._cache.get(text)
        if hit is not None:
            self._cache.move_to_end(text)
            return hit
        enc = self._run([text], 1)[0]
        self._cache[text] = enc
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return enc


class DenseSTEmbedder:  # pragma: no cover - bake-off only; needs model downloads
    """A dense-only sentence-transformers model (bake-off candidates: e5, Qwen3-Embedding).

    ``query_prefix``/``doc_prefix`` carry each model's instruction format.
    """

    def __init__(
        self,
        model_id: str,
        query_prefix: str = "",
        doc_prefix: str = "",
        batch_size: int = 8,
        max_length: int = 1024,
    ) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_id, device="cpu", trust_remote_code=False)
        native = self._model.max_seq_length  # e5-large: 512 (position embeddings); never exceed it
        self._model.max_seq_length = min(max_length, native) if native else max_length
        self._model_id = model_id
        self._qp = query_prefix
        self._dp = doc_prefix
        self._batch = batch_size
        dim = self._model.get_sentence_embedding_dimension()
        self._dim = int(dim) if dim else 0

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def dim(self) -> int:
        return self._dim

    @property
    def has_sparse(self) -> bool:
        return False

    def _run(self, texts: Sequence[str]) -> list[Encoded]:
        vecs = self._model.encode(
            list(texts), batch_size=self._batch, normalize_embeddings=True, convert_to_numpy=True
        )
        return [Encoded(tuple(float(x) for x in v)) for v in vecs]

    def encode_docs(self, texts: Sequence[str]) -> list[Encoded]:
        return self._run([self._dp + t for t in texts]) if texts else []

    def encode_query(self, text: str) -> Encoded:
        return self._run([self._qp + text])[0]


# --------------------------------------------------------------------------- document cache
def text_sha(text: str) -> str:
    """Short content hash of an embed text (part of the cache key)."""
    return hashlib.sha1(text.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]


_CACHE_SCHEMA = pa.schema(
    [
        ("chunk_id", pa.string()),
        ("text_sha", pa.string()),
        ("dense", pa.list_(pa.float32())),
        ("sparse_indices", pa.list_(pa.int64())),
        ("sparse_values", pa.list_(pa.float32())),
    ]
)


def cache_slug(model_id: str) -> str:
    """File-name key for a model id; composite ids keep every part.

    ``BAAI/bge-m3`` -> ``bge-m3``; ``intfloat/e5+sparse:BAAI/bge-m3`` -> ``e5__bge-m3``.
    (Phase 03 bug: ``model_slug`` alone mapped the composite id to ``bge-m3`` and served bge-m3
    vectors to e5.)
    """
    return "__".join(model_slug(part.removeprefix("sparse:")) for part in model_id.split("+"))


class EmbeddingCache:
    """Document embeddings keyed by ``(chunk_id, text_sha)``, one parquet file per model."""

    def __init__(self, cache_dir: Path, model_id: str) -> None:
        self.path = cache_dir / f"emb-{cache_slug(model_id)}.parquet"
        self._rows: dict[tuple[str, str], Encoded] = {}
        if self.path.exists():
            table = pq.read_table(self.path).to_pylist()
            for r in table:
                sparse = SparseVec(tuple(r["sparse_indices"]), tuple(r["sparse_values"]))
                self._rows[(r["chunk_id"], r["text_sha"])] = Encoded(tuple(r["dense"]), sparse)

    def __len__(self) -> int:
        return len(self._rows)

    def get(self, chunk_id: str, text: str) -> Encoded | None:
        """The cached embedding for this chunk text, if any."""
        return self._rows.get((chunk_id, text_sha(text)))

    def put(self, chunk_id: str, text: str, enc: Encoded) -> None:
        """Remember an embedding (call :meth:`save` to persist)."""
        self._rows[(chunk_id, text_sha(text))] = enc

    def save(self, keep: set[tuple[str, str]] | None = None) -> None:
        """Write the cache; with ``keep``, drop entries not in it (stale chunk versions)."""
        rows = [
            {
                "chunk_id": cid,
                "text_sha": sha,
                "dense": list(e.dense),
                "sparse_indices": list(e.sparse.indices),
                "sparse_values": list(e.sparse.values),
            }
            for (cid, sha), e in sorted(self._rows.items())
            if keep is None or (cid, sha) in keep
        ]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(rows, schema=_CACHE_SCHEMA), self.path)


def embed_with_cache(
    embedder: Embedder,
    items: Sequence[tuple[str, str]],
    cache: EmbeddingCache,
    prune: bool = True,
) -> tuple[list[Encoded], int]:
    """Embed ``(chunk_id, embed_text)`` pairs, reusing the cache.

    With ``prune`` (the index build), entries for other chunk versions are dropped; the bake-off
    keeps them, because it alternates between chunk sets. Returns (vectors, number newly embedded).
    """
    missing = [(cid, t) for cid, t in items if cache.get(cid, t) is None]
    if missing:
        fresh = embedder.encode_docs([t for _, t in missing])
        for (cid, t), enc in zip(missing, fresh, strict=True):
            cache.put(cid, t, enc)
    keep = {(cid, text_sha(t)) for cid, t in items}
    cache.save(keep if prune else None)
    out: list[Encoded] = []
    for cid, t in items:
        enc = cache.get(cid, t)
        assert enc is not None  # noqa: S101 - filled above
        out.append(enc)
    return out, len(missing)
