"""Retrieval bake-off (PHASE-03 task 03.9): compare configurations with the production code path.

Each configuration builds an in-memory Qdrant collection (``QdrantClient(":memory:")``) and runs the
real :class:`~brace_rag.retrieve.hybrid.Retriever`. Queries come from the golden **dev** split
when it has verified items, and from the registry probe (a labeled proxy, see ``probe.py``).
Selection rule: best Recall@5 on dev (probe hit@5 while dev N = 0), latency breaks ties.
"""

import statistics
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient

from brace_evals.probe import ProbeQuery, run_probe
from brace_evals.retrieval import RankedChunk
from brace_rag.config import RetrievalThresholds
from brace_rag.index.embed import Embedder, EmbeddingCache, Encoded, embed_with_cache
from brace_rag.index.qdrant_store import create_collection, upsert_chunks
from brace_rag.ingest.models import Chunk
from brace_rag.retrieve.hybrid import Candidate, Retriever
from brace_rag.retrieve.rerank import Reranker


@dataclass(frozen=True, slots=True)
class BakeoffConfig:
    """One configuration. ``embed``/``reranker`` are keys into the caller's model factories."""

    name: str
    embed: str = "bge-m3"
    sparse: bool = True
    reranker: str = "bge-reranker-v2-m3"
    variants: bool = True
    chunk_target: int = 450
    fused_k: int | None = None  # rerank pool; None: config/thresholds.yaml


@dataclass(slots=True)
class BakeoffResult:
    """Metrics and mean per-query latency of one configuration."""

    config: BakeoffConfig
    probe: dict[str, dict[str, float]]
    latency_ms: dict[str, float]
    chunks: int
    index_seconds: float
    notes: list[str] = field(default_factory=list)


class PairEmbedder:
    """Dense vectors from one model, sparse vectors from another (e.g. e5 dense + bge-m3 sparse)."""

    def __init__(self, dense: Embedder, sparse: Embedder) -> None:
        self._d = dense
        self._s = sparse

    @property
    def dense(self) -> Embedder:
        return self._d

    @property
    def sparse(self) -> Embedder:
        return self._s

    @property
    def model_id(self) -> str:
        return f"{self._d.model_id}+sparse:{self._s.model_id}"

    @property
    def dim(self) -> int:
        return self._d.dim

    @property
    def has_sparse(self) -> bool:
        return True

    def encode_docs(self, texts: Sequence[str]) -> list[Encoded]:
        dense = self._d.encode_docs(texts)
        sparse = self._s.encode_docs(texts)
        return [Encoded(d.dense, s.sparse) for d, s in zip(dense, sparse, strict=True)]

    def encode_query(self, text: str) -> Encoded:
        return Encoded(self._d.encode_query(text).dense, self._s.encode_query(text).sparse)


class MemoReranker:
    """Caches (query, passage) scores: configurations share most rerank pairs."""

    def __init__(self, inner: Reranker) -> None:
        self._inner = inner
        self._memo: dict[tuple[str, str], float] = {}
        self.model_id = inner.model_id

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        todo = [p for p in dict.fromkeys(passages) if (query, p) not in self._memo]
        if todo:
            for p, s in zip(todo, self._inner.score(query, todo), strict=True):
                self._memo[(query, p)] = s
        return [self._memo[(query, p)] for p in passages]


def to_ranked(c: Candidate) -> RankedChunk:
    """Candidate -> the metric view."""
    p = c.payload
    return RankedChunk(
        c.chunk_id, str(p["doc_id"]), int(p["page_start"]), int(p["page_end"]), str(p["text"])
    )


def embed_chunks(
    embedder: Embedder, items: Sequence[tuple[str, str]], cache_dir: Path
) -> list[Encoded]:
    """Document vectors through per-model caches (never pruned: configs share them). A
    :class:`PairEmbedder` reuses the dense model's and the sparse model's own caches."""
    if isinstance(embedder, PairEmbedder):
        dense = embed_chunks(embedder.dense, items, cache_dir)
        sparse = embed_chunks(embedder.sparse, items, cache_dir)
        return [Encoded(d.dense, s.sparse) for d, s in zip(dense, sparse, strict=True)]
    cache = EmbeddingCache(cache_dir, embedder.model_id)
    vectors, _ = embed_with_cache(embedder, items, cache, prune=False)
    return vectors


def run_config(
    cfg: BakeoffConfig,
    chunks: Sequence[Chunk],
    embedder: Embedder,
    reranker: Reranker | None,
    cache_dir: Path,
    thresholds: RetrievalThresholds,
    queries: Sequence[ProbeQuery],
    targets: Mapping[str, frozenset[tuple[str, int]]],
    doc_langs: Mapping[str, str],
) -> BakeoffResult:
    """Index ``chunks`` in memory with ``embedder`` and run the probe."""
    t0 = time.perf_counter()
    vectors = embed_chunks(embedder, [(c.chunk_id, c.embed_text) for c in chunks], cache_dir)
    client = QdrantClient(":memory:")
    sparse = cfg.sparse and embedder.has_sparse
    create_collection(client, "bake", embedder.dim, sparse)
    upsert_chunks(client, "bake", chunks, vectors, sparse, embedder.model_id)
    index_s = time.perf_counter() - t0
    if cfg.fused_k is not None:
        thresholds = thresholds.model_copy(update={"fused_k": cfg.fused_k})
    retriever = Retriever(
        client, embedder, thresholds, reranker=reranker, collection="bake", use_sparse=sparse
    )
    timings: dict[str, list[float]] = {"embed": [], "qdrant": [], "rerank": [], "total": []}

    def search(q: ProbeQuery) -> list[RankedChunk]:
        res = retriever.search(q.text, variants=[q.variant] if cfg.variants else [], k=10)
        for key in timings:
            timings[key].append(res.timings_ms[key])
        return [to_ranked(c) for c in res.final]

    probe = run_probe(queries, targets, doc_langs, search)
    client.close()
    return BakeoffResult(
        config=cfg,
        probe=probe,
        latency_ms={k: statistics.fmean(v) if v else 0.0 for k, v in timings.items()},
        chunks=len(chunks),
        index_seconds=index_s,
    )


def rank_results(results: Sequence[BakeoffResult], metric: str = "hit@5") -> list[BakeoffResult]:
    """Best ``metric`` (overall probe) first; mean total latency breaks ties."""
    return sorted(results, key=lambda r: (-r.probe["all"][metric], r.latency_ms["total"]))


def _rr(c: BakeoffConfig) -> str:
    if c.reranker == "none":
        return "none"
    return c.reranker if c.fused_k is None else f"{c.reranker} @{c.fused_k}"


def results_table(results: Sequence[BakeoffResult]) -> list[str]:
    """Markdown table rows (header included)."""
    head = (
        "| Config | embed | sparse | reranker | variants | chunk | N | hit@1 | hit@5 | mrr@10 "
        "| ta hit@5 | en hit@5 | tanglish hit@5 | ms/query (embed / qdrant / rerank / total) |"
    )
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for r in results:
        c, a = r.config, r.probe["all"]
        tg = r.probe.get("tanglish", {}).get("hit@5")
        lat = r.latency_ms
        lines.append(
            f"| {c.name} | {c.embed} | {'on' if c.sparse else 'off'} | {_rr(c)} | "
            f"{'on' if c.variants else 'off'} | {c.chunk_target} | {int(a['n'])} | "
            f"{a['hit@1']:.3f} | "
            f"{a['hit@5']:.3f} | {a['mrr@10']:.3f} | {r.probe.get('ta', {}).get('hit@5', 0):.3f} | "
            f"{r.probe.get('en', {}).get('hit@5', 0):.3f} | {'-' if tg is None else f'{tg:.3f}'} | "
            f"{lat['embed']:.0f} / {lat['qdrant']:.0f} / {lat['rerank']:.0f} / {lat['total']:.0f} |"
        )
    return lines


ModelFactory = Callable[[str], Any]
