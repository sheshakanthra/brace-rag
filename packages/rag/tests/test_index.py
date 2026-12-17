"""Embeddings cache, Qdrant store (embedded mode), blue/green alias and the index artifact."""

import os
from collections.abc import Sequence
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from qdrant_client import QdrantClient
from retrieval_fakes import corpus, make_chunk

from brace_rag.config import RetrievalThresholds
from brace_rag.index.artifact import (
    ArtifactIntegrityError,
    export_collection,
    load_artifact,
    read_meta,
    sync_artifact,
)
from brace_rag.index.build import BuildResult, build_index
from brace_rag.index.embed import (
    EmbeddingCache,
    Encoded,
    FakeEmbedder,
    SparseVec,
    embed_with_cache,
    model_slug,
)
from brace_rag.index.qdrant_store import (
    ALIAS,
    StoreConfigError,
    alias_target,
    collection_name,
    corpus_version,
    describe,
    open_client,
    point_id,
    set_alias,
    version_from_name,
)
from brace_rag.ingest.models import Chunk
from brace_rag.retrieve.hybrid import Retriever

CFG = RetrievalThresholds(
    prefetch_dense=20,
    prefetch_sparse=20,
    fused_k=10,
    final_k=5,
    max_chunks_per_doc=3,
    section_boost=0.05,
    scheme_filter_min_confidence=0.9,
)
QUERIES = ["alpha grant seeds", "beta pension age", "fishermen boats", "documents proof", "office"]


# --------------------------------------------------------------------------- embed
def test_sparse_from_weights_sorts_casts_and_drops_zeros() -> None:
    sv = SparseVec.from_weights({"30": 0.5, "4": 0.25, "9": 0.0})
    assert sv.indices == (4, 30)
    assert sv.values == (0.25, 0.5)
    assert sv.dot(SparseVec((4, 7), (2.0, 1.0))) == pytest.approx(0.5)


def test_fake_embedder_is_deterministic_and_normalized() -> None:
    e = FakeEmbedder()
    a, b = e.encode_query("alpha grant"), e.encode_docs(["alpha grant"])[0]
    assert a == b
    assert sum(x * x for x in a.dense) == pytest.approx(1.0)
    assert e.encode_query("").dense[0] == pytest.approx(1.0)


def test_model_slug() -> None:
    assert model_slug("BAAI/bge-m3") == "bge-m3"
    assert model_slug("Qwen/Qwen3-Embedding-0.6B") == "qwen3-embedding-0-6b"


class CountingEmbedder(FakeEmbedder):
    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def encode_docs(self, texts: Sequence[str]) -> list[Encoded]:
        self.calls += len(texts)
        return super().encode_docs(texts)


def test_embedding_cache_reuses_and_drops_stale(tmp_path: Path) -> None:
    emb = CountingEmbedder()
    items = [("a" * 16, "one"), ("b" * 16, "two")]
    cache = EmbeddingCache(tmp_path, emb.model_id)
    _, new = embed_with_cache(emb, items, cache)
    assert new == 2
    reloaded = EmbeddingCache(tmp_path, emb.model_id)
    assert len(reloaded) == 2
    vecs, new = embed_with_cache(emb, [("a" * 16, "one"), ("b" * 16, "two changed")], reloaded)
    assert new == 1
    assert emb.calls == 3
    want = emb.encode_query("one")  # the cache stores float32
    assert vecs[0].dense == pytest.approx(want.dense, abs=1e-6)
    assert vecs[0].sparse.indices == want.sparse.indices
    assert len(EmbeddingCache(tmp_path, emb.model_id)) == 2  # stale "two" dropped


# --------------------------------------------------------------------------- store
def test_names_and_ids_are_deterministic() -> None:
    chunks = corpus()
    v = corpus_version(chunks)
    assert v == corpus_version(list(reversed(chunks)))
    assert v != corpus_version(chunks[:-1])
    name = collection_name(v, "BAAI/bge-m3")
    assert name == f"chunks_{v}_bge-m3"
    assert version_from_name(name) == v
    assert version_from_name("other") == ""
    assert point_id("0123456789abcdef") == "01234567-89ab-cdef-0000-000000000000"


def test_open_client_needs_url_or_path() -> None:
    with pytest.raises(StoreConfigError), open_client():
        pass


def _build(client: QdrantClient, tmp_path: Path, chunks: list[Chunk] | None = None) -> BuildResult:
    return build_index(
        client, chunks or corpus(), FakeEmbedder(), EmbeddingCache(tmp_path / "cache", "fake")
    )


def test_build_sets_alias_and_is_idempotent(tmp_path: Path) -> None:
    with open_client(path=tmp_path / "q") as client:
        first = _build(client, tmp_path)
        assert first.count == 9
        assert first.embedded == 9
        assert alias_target(client) == first.collection
        again = _build(client, tmp_path)
        assert again.collection == first.collection
        assert again.cached == 9
        assert again.alias_previous == first.collection
        count, model, sparse = describe(client, first.collection)
        assert (count, model, sparse) == (9, "fake/hash-embedder", True)


def test_layout_change_recreates_collection(tmp_path: Path) -> None:
    with open_client(path=tmp_path / "q") as client:
        name = _build(client, tmp_path).collection
        res = build_index(
            client, corpus(), FakeEmbedder(), EmbeddingCache(tmp_path / "c", "f"), use_sparse=False
        )
        assert res.collection == name
        assert describe(client, name)[2] is False


def test_blue_green_alias_swap_keeps_old_collection(tmp_path: Path) -> None:
    with open_client(path=tmp_path / "q") as client:
        blue = _build(client, tmp_path).collection
        green = _build(client, tmp_path, [*corpus(), make_chunk("new text", "doc-d-en")])
        assert green.alias_previous == blue
        assert alias_target(client) == green.collection
        assert client.collection_exists(blue)
        assert set_alias(client, blue) == green.collection
        assert alias_target(client, ALIAS) == blue
        with pytest.raises(KeyError):
            set_alias(client, "missing")


def _top5(client: QdrantClient, collection: str) -> list[list[str]]:
    r = Retriever(client, FakeEmbedder(), CFG, collection=collection)
    return [[c.chunk_id for c in r.search(q).final] for q in QUERIES]


def test_artifact_round_trip_gives_same_top5(tmp_path: Path) -> None:
    with open_client(path=tmp_path / "q1") as client:
        name = _build(client, tmp_path).collection
        before = _top5(client, ALIAS)
        res = export_collection(client, name, tmp_path / "index")
    assert res.count == 9
    assert res.parquet_bytes > 0
    meta = read_meta(tmp_path / "index")
    assert meta.collection == name
    assert meta.model_id == "fake/hash-embedder"
    assert meta.dense_dtype == "float16"
    schema = pq.read_schema(tmp_path / "index" / "chunks.parquet")
    assert str(schema.field("dense").type.value_type) == "halffloat"
    with open_client(path=tmp_path / "q2") as fresh:
        _, loaded = load_artifact(fresh, tmp_path / "index")
        set_alias(fresh, loaded)
        assert _top5(fresh, ALIAS) == before


def test_sync_artifact_loads_once_and_swaps_on_a_new_artifact(tmp_path: Path) -> None:
    """The server's start-up path (docs/10 §6): load a new artifact, swap the alias, keep the old
    collection; a restart with the same artifact does nothing."""
    with open_client(path=tmp_path / "q1") as client:
        old = _build(client, tmp_path).collection
        export_collection(client, old, tmp_path / "old")
        extra = make_chunk("Delta grant for weavers", page=99)
        new = _build(client, tmp_path, [*corpus(), extra]).collection
        export_collection(client, new, tmp_path / "new")
    assert old != new
    with open_client(path=tmp_path / "server") as server:
        assert sync_artifact(server, tmp_path / "old") == old
        assert alias_target(server, ALIAS) == old
        assert sync_artifact(server, tmp_path / "old") is None  # a restart: nothing to do
        assert sync_artifact(server, tmp_path / "new") == new
        assert alias_target(server, ALIAS) == new
        assert server.collection_exists(old)  # kept for a rollback


def test_artifact_integrity_is_checked(tmp_path: Path) -> None:
    with open_client(path=tmp_path / "q") as client:
        name = _build(client, tmp_path).collection
        export_collection(client, name, tmp_path / "index")
        parquet = tmp_path / "index" / "chunks.parquet"
        parquet.write_bytes(parquet.read_bytes() + b"x")
        with pytest.raises(ArtifactIntegrityError):
            load_artifact(client, tmp_path / "index")


@pytest.mark.skipif(not os.environ.get("BRACE_TEST_QDRANT_URL"), reason="no Qdrant server")
def test_server_mode_same_code_path(tmp_path: Path) -> None:
    """Dual mode: the same build + search against a Qdrant server (set BRACE_TEST_QDRANT_URL)."""
    url = os.environ["BRACE_TEST_QDRANT_URL"]
    with open_client(url=url) as client:
        res = build_index(
            client, corpus(), FakeEmbedder(), EmbeddingCache(tmp_path, "fake"), swap_alias=False
        )
        server = _top5(client, res.collection)
        client.delete_collection(res.collection)
    with open_client(path=tmp_path / "q") as client:
        local = _top5(client, _build(client, tmp_path).collection)
    assert server == local


def test_embed_cache_without_prune_keeps_other_chunk_sets(tmp_path: Path) -> None:
    emb = FakeEmbedder()
    cache = EmbeddingCache(tmp_path, emb.model_id)
    embed_with_cache(emb, [("a", "first text")], cache, prune=False)
    embed_with_cache(emb, [("b", "second text")], cache, prune=False)
    again = EmbeddingCache(tmp_path, emb.model_id)
    _, n_new = embed_with_cache(emb, [("a", "first text"), ("b", "second text")], again)
    assert n_new == 0


def test_cache_files_differ_for_composite_model_ids(tmp_path: Path) -> None:
    from brace_rag.index.embed import cache_slug

    assert cache_slug("BAAI/bge-m3") == "bge-m3"
    pair = "intfloat/multilingual-e5-large-instruct+sparse:BAAI/bge-m3"
    assert cache_slug(pair) == "multilingual-e5-large-instruct__bge-m3"
    a = EmbeddingCache(tmp_path, "BAAI/bge-m3").path
    b = EmbeddingCache(tmp_path, pair).path
    assert a != b
