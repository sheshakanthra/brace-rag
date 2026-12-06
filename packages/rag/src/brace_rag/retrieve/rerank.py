"""Cross-encoder rerankers (docs/05 §7), for offline experiments only: queries are not reranked
(ADR-025). Scores are in 0..1 (sigmoid-normalized)."""

import math
import re
from collections.abc import Sequence
from typing import Any, Protocol

DEFAULT_RERANKER = "BAAI/bge-reranker-v2-m3"


class Reranker(Protocol):
    """Scores (query, passage) pairs; higher is more relevant, range 0..1."""

    @property
    def model_id(self) -> str: ...

    def score(self, query: str, passages: Sequence[str]) -> list[float]: ...


class FakeReranker:
    """Deterministic token-overlap reranker for tests: share of query tokens found in the passage,
    squashed into 0..1."""

    model_id = "fake/overlap-reranker"

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        q = set(re.findall(r"\w+", query.casefold()))
        out: list[float] = []
        for p in passages:
            words = set(re.findall(r"\w+", p.casefold()))
            share = len(q & words) / len(q) if q else 0.0
            out.append(1 / (1 + math.exp(-8 * (share - 0.5))))
        return out


class BGEReranker:  # pragma: no cover - needs the model; covered by `slow` tests
    """``BAAI/bge-reranker-v2-m3`` via FlagEmbedding, ``normalize=True`` (sigmoid -> 0..1)."""

    def __init__(
        self, model_id: str = DEFAULT_RERANKER, batch_size: int = 8, max_length: int = 1024
    ) -> None:
        import torch
        from FlagEmbedding import FlagReranker

        from brace_rag.index.embed import local_model_path

        gpu = torch.cuda.is_available()
        self._model = FlagReranker(
            local_model_path(model_id), use_fp16=gpu, devices="cuda:0" if gpu else "cpu"
        )
        self.model_id = model_id
        self._batch = batch_size
        self._max_length = max_length

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        if not passages:
            return []
        scores: Any = self._model.compute_score(
            [(query, p) for p in passages],
            batch_size=self._batch,
            max_length=self._max_length,
            normalize=True,
        )
        if isinstance(scores, float):
            return [scores]
        return [float(s) for s in scores]


class CrossEncoderReranker:  # pragma: no cover - bake-off only; needs model downloads
    """A sentence-transformers ``CrossEncoder`` (offline experiments).

    Models that need ``trust_remote_code`` are never loaded (ADR-025).

    Raw logits are squashed with a sigmoid so the confidence scale matches :class:`BGEReranker`.
    """

    def __init__(self, model_id: str, max_length: int = 1024):
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(
            model_id, device="cpu", max_length=max_length, trust_remote_code=False
        )
        self.model_id = model_id

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        if not passages:
            return []
        logits = self._model.predict([(query, p) for p in passages], batch_size=8)
        return [1 / (1 + math.exp(-float(x))) for x in logits]
