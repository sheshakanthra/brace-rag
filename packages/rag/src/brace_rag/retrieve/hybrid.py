"""Hybrid multi-variant retrieval (docs/05 §7).

One ``query_points`` call: for every query variant (original, ``query_en``, ``query_ta``,
deduplicated) a dense and a sparse prefetch, fused with RRF, then at most ``max_chunks_per_doc``
chunks per document. Production has no reranker (ADR-025).

With a reranker (offline experiments), candidates are also rescored on the original question, get a
section boost, and ``confidence`` is the best rerank score. Without one it is the best dense
(cosine) similarity of any query variant to any final chunk; Phase 06 calibrates the threshold.

Filters: ``doc_status = active`` always; ``scheme_ids`` when the resolver is confident about one or
two schemes, retried without it when that returns fewer than three points.
"""

import time
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client import models as qm
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from brace_rag.config import RetrievalThresholds
from brace_rag.index.embed import Embedder, Encoded, SparseVec
from brace_rag.index.qdrant_store import ALIAS, DENSE, SPARSE
from brace_rag.retrieve.rerank import Reranker

MIN_FILTERED_RESULTS = 3


class RetrievalUnavailableError(RuntimeError):
    """The vector store did not answer (down, unreachable, or the collection is missing). The API
    turns it into a 503 with Retry-After; the message never holds the query."""


def dedupe_variants(variants: Sequence[str | None]) -> list[str]:
    """Non-empty variants in order, without duplicates (NFC, casefold, whitespace-collapsed)."""
    seen: set[str] = set()
    out: list[str] = []
    for v in variants:
        if not v or not v.strip():
            continue
        key = " ".join(unicodedata.normalize("NFC", v).casefold().split())
        if key not in seen:
            seen.add(key)
            out.append(" ".join(unicodedata.normalize("NFC", v).split()))
    return out


@dataclass(frozen=True, slots=True)
class Candidate:
    """One retrieved chunk with its scores at every stage (for ``--explain`` and evals)."""

    chunk_id: str
    payload: dict[str, Any]
    fused_rank: int
    rrf: float
    dense: float | None = None
    sparse: float | None = None
    rerank: float | None = None
    final: float = 0.0

    @property
    def doc_id(self) -> str:
        return str(self.payload.get("doc_id", ""))

    @property
    def text(self) -> str:
        return str(self.payload.get("text", ""))


@dataclass(slots=True)
class RetrievalResult:
    """Fused (pre-rerank) and final (post-rerank, diversified) lists plus diagnostics."""

    variants: list[str]
    scheme_filter: list[str]
    scheme_filter_dropped: bool
    fused: list[Candidate]
    final: list[Candidate]
    confidence: float | None
    timings_ms: dict[str, float] = field(default_factory=dict)


def _active_filter(scheme_ids: Sequence[str]) -> qm.Filter:
    must: list[qm.Condition] = [
        qm.FieldCondition(key="doc_status", match=qm.MatchValue(value="active"))
    ]
    if scheme_ids:
        must.append(qm.FieldCondition(key="scheme_ids", match=qm.MatchAny(any=list(scheme_ids))))
    return qm.Filter(must=must)


def _cos(a: Sequence[float], b: Sequence[float]) -> float:
    return float(sum(x * y for x, y in zip(a, b, strict=True)))


def select_final(candidates: Sequence[Candidate], k: int, max_per_doc: int) -> list[Candidate]:
    """Best ``final`` scores first, at most ``max_per_doc`` per document, ``k`` in total.

    Ties break on the fused rank, so the order is deterministic.
    """
    ranked = sorted(candidates, key=lambda c: (-c.final, c.fused_rank))
    per_doc: dict[str, int] = {}
    out: list[Candidate] = []
    for c in ranked:
        if per_doc.get(c.doc_id, 0) >= max_per_doc:
            continue
        per_doc[c.doc_id] = per_doc.get(c.doc_id, 0) + 1
        out.append(c)
        if len(out) == k:
            break
    return out


class Retriever:
    """Hybrid retriever over one Qdrant collection (normally the ``chunks`` alias)."""

    def __init__(
        self,
        client: QdrantClient,
        embedder: Embedder,
        cfg: RetrievalThresholds,
        reranker: Reranker | None = None,
        collection: str = ALIAS,
        use_sparse: bool = True,
    ) -> None:
        self._client = client
        self._embedder = embedder
        self._reranker = reranker
        self._cfg = cfg
        self._collection = collection
        self._sparse = use_sparse and embedder.has_sparse

    def _prefetch(self, encoded: Sequence[Encoded], flt: qm.Filter) -> list[qm.Prefetch]:
        out: list[qm.Prefetch] = []
        for enc in encoded:
            out.append(
                qm.Prefetch(
                    query=list(enc.dense),
                    using=DENSE,
                    limit=self._cfg.prefetch_dense,
                    filter=flt,
                )
            )
            if self._sparse and enc.sparse.indices:
                out.append(
                    qm.Prefetch(
                        query=qm.SparseVector(
                            indices=list(enc.sparse.indices), values=list(enc.sparse.values)
                        ),
                        using=SPARSE,
                        limit=self._cfg.prefetch_sparse,
                        filter=flt,
                    )
                )
        return out

    def _fused(self, encoded: Sequence[Encoded], scheme_ids: Sequence[str]) -> list[Candidate]:
        try:
            points = self._client.query_points(
                self._collection,
                prefetch=self._prefetch(encoded, _active_filter(scheme_ids)),
                query=qm.FusionQuery(fusion=qm.Fusion.RRF),
                limit=self._cfg.fused_k,
                with_payload=True,
                with_vectors=True,
            ).points
        except (ResponseHandlingException, UnexpectedResponse) as exc:
            raise RetrievalUnavailableError(type(exc).__name__) from None
        out: list[Candidate] = []
        for rank, p in enumerate(points, start=1):
            vec: Any = p.vector or {}
            dense = max(_cos(e.dense, vec[DENSE]) for e in encoded) if DENSE in vec else None
            sparse: float | None = None
            if self._sparse and SPARSE in vec:
                sv = SparseVec(tuple(vec[SPARSE].indices), tuple(vec[SPARSE].values))
                sparse = max(e.sparse.dot(sv) for e in encoded)
            payload = dict(p.payload or {})
            out.append(
                Candidate(
                    chunk_id=str(payload.get("chunk_id", p.id)),
                    payload=payload,
                    fused_rank=rank,
                    rrf=float(p.score),
                    dense=dense,
                    sparse=sparse,
                    final=float(p.score),
                )
            )
        return out

    def search(
        self,
        query: str,
        variants: Sequence[str | None] = (),
        scheme_ids: Sequence[str] = (),
        scheme_confidence: float = 0.0,
        intent_section: str | None = None,
        k: int | None = None,
    ) -> RetrievalResult:
        """Retrieve for ``query`` plus extra ``variants`` (``query_en``/``query_ta``)."""
        t0 = time.perf_counter()
        texts = dedupe_variants([query, *variants])
        encoded = [self._embedder.encode_query(t) for t in texts]
        t_embed = time.perf_counter()

        use_filter = (
            scheme_confidence >= self._cfg.scheme_filter_min_confidence
            and 1 <= len(scheme_ids) <= 2
        )
        flt_ids = list(scheme_ids) if use_filter else []
        fused = self._fused(encoded, flt_ids)
        dropped = False
        if flt_ids and len(fused) < MIN_FILTERED_RESULTS:
            fused = self._fused(encoded, [])
            dropped = True
        t_qdrant = time.perf_counter()

        confidence: float | None = None
        scored = fused
        if self._reranker is not None and fused:
            scores = self._reranker.score(texts[0], [c.text for c in fused])
            boost = self._cfg.section_boost
            scored = [
                replace(
                    c,
                    rerank=s,
                    final=s
                    + (
                        boost
                        if intent_section and c.payload.get("section") == intent_section
                        else 0.0
                    ),
                )
                for c, s in zip(fused, scores, strict=True)
            ]
        t_rerank = time.perf_counter()

        final = select_final(scored, k or self._cfg.final_k, self._cfg.max_chunks_per_doc)
        if self._reranker is not None and final:
            confidence = max(c.rerank or 0.0 for c in final)
        elif final:
            confidence = max(c.dense or 0.0 for c in final)
        t_end = time.perf_counter()
        return RetrievalResult(
            variants=texts,
            scheme_filter=flt_ids,
            scheme_filter_dropped=dropped,
            fused=fused,
            final=final,
            confidence=confidence,
            timings_ms={
                "embed": (t_embed - t0) * 1000,
                "qdrant": (t_qdrant - t_embed) * 1000,
                "rerank": (t_rerank - t_qdrant) * 1000,
                "total": (t_end - t0) * 1000,
            },
        )
