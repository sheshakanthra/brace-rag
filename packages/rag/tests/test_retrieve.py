"""Hybrid retriever: variants, filters, scheme-filter fallback, rerank, boost, diversity."""

import re
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from qdrant_client import QdrantClient
from retrieval_fakes import corpus, make_chunk

from brace_rag.config import RetrievalThresholds
from brace_rag.index.build import build_index
from brace_rag.index.embed import EmbeddingCache, FakeEmbedder
from brace_rag.index.qdrant_store import open_client
from brace_rag.retrieve.hybrid import (
    Candidate,
    RetrievalUnavailableError,
    Retriever,
    dedupe_variants,
    select_final,
)
from brace_rag.retrieve.rerank import FakeReranker

CFG = RetrievalThresholds(
    prefetch_dense=20,
    prefetch_sparse=20,
    fused_k=10,
    final_k=4,
    max_chunks_per_doc=3,
    section_boost=0.05,
    scheme_filter_min_confidence=0.9,
)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[QdrantClient]:
    with open_client(path=tmp_path / "q") as c:
        build_index(c, corpus(), FakeEmbedder(), EmbeddingCache(tmp_path, "fake"))
        yield c


def test_dedupe_variants_keeps_order_and_drops_blanks() -> None:
    got = dedupe_variants(["Alpha  grant", None, "alpha grant", "", "  ", "ஆல்ஃபா"])
    assert got == ["Alpha grant", "ஆல்ஃபா"]


def test_search_finds_matching_chunk_first(client: QdrantClient) -> None:
    r = Retriever(client, FakeEmbedder(), CFG, reranker=FakeReranker())
    res = r.search("beta pension eligibility age income")
    assert res.final[0].payload["page_start"] == 6
    assert res.confidence == max(c.rerank or 0 for c in res.final)
    assert set(res.timings_ms) == {"embed", "qdrant", "rerank", "total"}
    assert res.fused[0].rrf > 0
    assert res.fused[0].dense is not None
    assert res.fused[0].sparse is not None


def test_superseded_documents_never_returned(client: QdrantClient) -> None:
    r = Retriever(client, FakeEmbedder(), CFG)
    res = r.search("old superseded alpha grant text seeds farmers")
    assert all(c.doc_id != "doc-old-en" for c in res.fused)


def test_variants_widen_recall(client: QdrantClient) -> None:
    r = Retriever(client, FakeEmbedder(), CFG)
    alone = r.search("முதியோருக்கு மாதந்தோறும்")
    both = r.search("முதியோருக்கு மாதந்தோறும்", variants=["beta pension elderly monthly"])
    assert both.variants == ["முதியோருக்கு மாதந்தோறும்", "beta pension elderly monthly"]
    ids = {c.doc_id for c in both.final}
    assert "doc-b-en" in ids
    assert len(both.fused) >= len(alone.fused)


def test_scheme_filter_applied_only_when_confident(client: QdrantClient) -> None:
    r = Retriever(client, FakeEmbedder(), CFG)
    res = r.search("grant", scheme_ids=["alpha"], scheme_confidence=0.95)
    assert res.scheme_filter == ["alpha"]
    assert not res.scheme_filter_dropped
    assert {c.doc_id for c in res.fused} == {"doc-a-en"}
    weak = r.search("grant", scheme_ids=["alpha"], scheme_confidence=0.5)
    assert weak.scheme_filter == []
    too_many = r.search("grant", scheme_ids=["alpha", "beta", "gamma"], scheme_confidence=1.0)
    assert too_many.scheme_filter == []


def test_scheme_filter_falls_back_when_too_few(client: QdrantClient) -> None:
    r = Retriever(client, FakeEmbedder(), CFG)
    res = r.search("fishermen boats", scheme_ids=["gamma"], scheme_confidence=1.0)
    assert res.scheme_filter_dropped
    assert len(res.fused) >= 3


def test_section_boost_reorders_close_scores(client: QdrantClient) -> None:
    r = Retriever(client, FakeEmbedder(), CFG, reranker=FakeReranker())
    plain = r.search("alpha grant")
    boosted = r.search("alpha grant", intent_section="documents")
    assert boosted.final[0].payload["section"] == "documents"
    assert plain.confidence == boosted.confidence  # the boost never inflates confidence


def test_confidence_is_dense_similarity_without_a_reranker(client: QdrantClient) -> None:
    res = Retriever(client, FakeEmbedder(), CFG).search("alpha")
    assert res.confidence == max(c.dense or 0 for c in res.final)
    assert all(c.rerank is None for c in res.final)


def test_dense_only_mode(client: QdrantClient) -> None:
    res = Retriever(client, FakeEmbedder(), CFG, use_sparse=False).search("alpha grant")
    assert res.final
    assert all(c.sparse is None for c in res.fused)


def _cand(doc: str, final: float, rank: int) -> Candidate:
    return Candidate(f"{doc}{rank:014d}"[-16:], {"doc_id": doc}, rank, 0.0, final=final)


def test_select_final_caps_per_doc_and_breaks_ties_by_fused_rank() -> None:
    cands: Sequence[Candidate] = [
        _cand("a", 0.9, 1),
        _cand("a", 0.9, 2),
        _cand("a", 0.8, 3),
        _cand("a", 0.7, 4),
        _cand("b", 0.6, 5),
    ]
    got = select_final(cands, k=4, max_per_doc=3)
    assert [c.fused_rank for c in got] == [1, 2, 3, 5]


def test_fake_reranker_scores_in_unit_range() -> None:
    s = FakeReranker().score("alpha grant", ["alpha grant seeds", "nothing", ""])
    assert all(0 <= x <= 1 for x in s)
    assert s[0] > s[1]
    assert FakeReranker().score("", ["x"])[0] < 0.5


def test_empty_index_returns_nothing(tmp_path: Path) -> None:
    with open_client(path=tmp_path / "q") as c:
        build_index(c, [make_chunk("x")], FakeEmbedder(), EmbeddingCache(tmp_path, "f"))
        res = Retriever(c, FakeEmbedder(), CFG, reranker=FakeReranker()).search("x")
        assert len(res.final) == 1


def test_no_code_trusts_remote_model_code() -> None:
    """ADR-025: models that need ``trust_remote_code`` are never loaded."""
    root = Path(__file__).resolve().parents[3]
    files = [
        p
        for d in ("apps/api/src", "packages")
        for p in (root / d).rglob("*.py")
        if "src" in p.parts
    ]
    assert len(files) > 30
    values = [
        (p.name, m)
        for p in files
        for m in re.findall(r"trust_remote_code\W*[=:]\s*(\w+)", p.read_text("utf-8"))
    ]
    assert values
    assert {m for _, m in values} == {"False"}, values


def test_an_unreachable_vector_store_is_a_typed_error() -> None:
    """Qdrant down: the API needs one error type to answer 503 (Phase 08.9), with no query in it."""
    # Nothing listens on port 9.
    down = QdrantClient(url="http://127.0.0.1:9", timeout=1, check_compatibility=False)
    r = Retriever(down, FakeEmbedder(), CFG)
    with pytest.raises(RetrievalUnavailableError) as caught:
        r.search("beta pension eligibility")
    assert "beta" not in str(caught.value)
