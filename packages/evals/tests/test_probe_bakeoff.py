"""Registry probe, bake-off runner (fakes, in-memory Qdrant) and provenance stamps."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from brace_evals.bakeoff import (
    BakeoffConfig,
    MemoReranker,
    PairEmbedder,
    rank_results,
    results_table,
    run_config,
)
from brace_evals.probe import (
    ProbeQuery,
    is_relevant,
    probe_metrics,
    probe_queries,
    probe_targets,
    run_probe,
)
from brace_evals.provenance import file_sha, git_head
from brace_evals.retrieval import RankedChunk
from brace_rag.config import RetrievalThresholds
from brace_rag.corpus.registry import SchemeRegistry
from brace_rag.index.embed import FakeEmbedder
from brace_rag.ingest.models import Chunk
from brace_rag.retrieve.rerank import FakeReranker

REGISTRY = SchemeRegistry.model_validate(
    {
        "version": 1,
        "schemes": [
            {
                "scheme_id": "alpha",
                "names": {"en": "Alpha Seed Grant", "ta": "ஆல்ஃபா விதை மானியம்"},
                "aliases": {"en": [], "ta": [], "tanglish": ["alpha vidhai maaniyam"]},
                "level": "state",
                "department": {"en": "Dept", "ta": None},
                "categories": ["pension"],
                "beneficiary_tags": ["elderly"],
                "doc_ids": ["doc-en", "doc-ta"],
                "scheme_status": "active",
                "eligibility_pages": [
                    {"doc_id": "doc-en", "page": 2},
                    {"doc_id": "doc-ta", "page": 3},
                ],
            },
            {
                "scheme_id": "beta",
                "names": {"en": "Beta Boat Loan", "ta": None},
                "level": "state",
                "department": {"en": "Dept", "ta": None},
                "categories": ["pension"],
                "beneficiary_tags": ["elderly"],
                "doc_ids": ["doc-en"],
                "scheme_status": "active",
                "status_evidence": [{"doc_id": "doc-en", "page": 7}],
            },
        ],
    }
)
DOC_LANGS = {"doc-en": "en", "doc-ta": "ta"}
CFG = RetrievalThresholds(
    prefetch_dense=20,
    prefetch_sparse=20,
    fused_k=10,
    final_k=5,
    max_chunks_per_doc=3,
    section_boost=0.05,
    scheme_filter_min_confidence=0.9,
)


def chunk(doc: str, page: int, text: str, lang: str = "en") -> Chunk:
    return Chunk(
        chunk_id=f"{page:016x}",
        doc_id=doc,
        scheme_ids=[],
        section="general",
        lang=lang,
        page_start=page,
        page_end=page,
        heading_path=[],
        text=text,
        embed_text=text,
        numbers=[],
        tokens=1,
        extraction_methods=["text"],
        min_quality=1.0,
    )


CHUNKS = [
    chunk("doc-en", 1, "general introduction"),
    chunk("doc-en", 2, "Alpha Seed Grant gives seeds to farmers"),
    chunk("doc-ta", 3, "ஆல்ஃபா விதை மானியம் விவசாயிகளுக்கு", "ta"),
    chunk("doc-en", 7, "Beta Boat Loan for fishermen"),
]


def test_probe_queries_and_targets() -> None:
    qs = probe_queries(REGISTRY)
    assert [q.id for q in qs] == ["alpha:en", "alpha:ta", "alpha:tanglish", "beta:en"]
    assert qs[1].variant == "Alpha Seed Grant"
    t = probe_targets(REGISTRY)
    assert t["alpha"] == frozenset({("doc-en", 2), ("doc-ta", 3)})
    assert t["beta"] == frozenset({("doc-en", 7)})


def rc(doc: str, a: int, b: int | None = None) -> RankedChunk:
    return RankedChunk("x" * 16, doc, a, b or a, "")


def test_probe_relevance_and_metrics() -> None:
    t = frozenset({("doc-en", 2), ("doc-ta", 3)})
    assert is_relevant(rc("doc-en", 1, 2), t)
    assert not is_relevant(rc("doc-en", 3), t)
    m = probe_metrics([rc("doc-en", 9), rc("doc-ta", 3)], t, DOC_LANGS)
    assert m["hit@1"] == 0.0
    assert m["hit@5"] == 1.0
    assert m["mrr@10"] == 0.5
    assert m["ta_hit@5"] == 1.0
    assert m["en_hit@5"] == 0.0


def test_run_probe_aggregates_per_form() -> None:
    def search(q: ProbeQuery) -> list[RankedChunk]:
        return [rc("doc-en", 2)] if q.scheme_id == "alpha" else []

    out = run_probe(probe_queries(REGISTRY), probe_targets(REGISTRY), DOC_LANGS, search)
    assert out["all"]["n"] == 4
    assert out["all"]["hit@1"] == 0.75
    assert out["en"]["n"] == 2
    assert out["tanglish"]["hit@1"] == 1.0


def test_pair_embedder_and_memo_reranker() -> None:
    pair = PairEmbedder(FakeEmbedder(dim=8), FakeEmbedder())
    enc = pair.encode_query("alpha")
    assert len(enc.dense) == 8
    assert enc.sparse.indices
    assert pair.has_sparse
    assert pair.dim == 8
    assert "+sparse:" in pair.model_id
    assert len(pair.encode_docs(["a", "b"])) == 2

    class Counting(FakeReranker):
        calls = 0

        def score(self, query: str, passages: Sequence[str]) -> list[float]:
            Counting.calls += len(passages)
            return super().score(query, passages)

    memo = MemoReranker(Counting())
    first = memo.score("q", ["a", "b", "a"])
    again = memo.score("q", ["b", "a"])
    assert Counting.calls == 2
    assert again == [first[1], first[0]]


def test_run_config_and_ranking(tmp_path: Path) -> None:
    qs, targets = probe_queries(REGISTRY), probe_targets(REGISTRY)
    results = []
    for cfg, rr in [
        (BakeoffConfig("with-rerank", embed="fake"), FakeReranker()),
        (BakeoffConfig("plain", embed="fake", reranker="none", variants=False), None),
    ]:
        emb = FakeEmbedder()
        res = run_config(
            cfg,
            CHUNKS,
            emb,
            rr,
            tmp_path,
            CFG,
            qs,
            targets,
            DOC_LANGS,
        )
        assert res.chunks == 4
        assert res.probe["all"]["n"] == 4
        assert set(res.latency_ms) == {"embed", "qdrant", "rerank", "total"}
        results.append(res)
    ranked = rank_results(results)
    assert ranked[0].probe["all"]["hit@5"] >= ranked[1].probe["all"]["hit@5"]
    table = results_table(ranked)
    assert table[0].startswith("| Config |")
    assert len(table) == 4
    assert table[1].count("|") == table[0].count("|") == table[2].count("|")  # well-formed table


# --------------------------------------------------------------------------- provenance
def test_git_head_reads_refs_without_git(tmp_path: Path) -> None:
    assert git_head(tmp_path) == "unknown"
    g = tmp_path / ".git"
    (g / "refs" / "heads").mkdir(parents=True)
    (g / "HEAD").write_text("ref: refs/heads/main\n")
    assert git_head(tmp_path) == "uncommitted"
    (g / "packed-refs").write_text("# pack\nabcdef1234567890 refs/heads/main\n")
    assert git_head(tmp_path) == "abcdef1"
    (g / "refs" / "heads" / "main").write_text("1234567abcdef\n")
    assert git_head(tmp_path) == "1234567"
    (g / "HEAD").write_text("fedcba9876543210\n")
    assert git_head(tmp_path) == "fedcba9"


@pytest.mark.parametrize("exists", [True, False])
def test_file_sha(tmp_path: Path, exists: bool) -> None:
    p = tmp_path / "f.txt"
    if exists:
        p.write_text("x")
        assert len(file_sha(p)) == 12
    else:
        assert file_sha(p) == "missing"


def test_pair_embedder_reuses_the_single_model_caches(tmp_path: Path) -> None:
    from brace_evals.bakeoff import embed_chunks

    dense, sparse = FakeEmbedder(dim=8), FakeEmbedder()
    items = [("a", "first text"), ("b", "second text")]
    embed_chunks(dense, items, tmp_path)
    embed_chunks(sparse, items, tmp_path)
    pair = PairEmbedder(dense, sparse)
    out = embed_chunks(pair, items, tmp_path)
    assert len(out[0].dense) == 8
    assert out[0].sparse is not None
    # No third cache file: the pair is served from the two model caches.
    assert len(list(tmp_path.glob("emb-*.parquet"))) == len({dense.model_id, sparse.model_id})
