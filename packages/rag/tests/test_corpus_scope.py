"""Scheme-scoped ingest ranges (ADR-021) and manifest page ranges."""

import pytest
from corpus_factories import doc_dict, manifest_dict, scheme_dict
from pydantic import ValidationError

from brace_rag.corpus.manifest import Document, Manifest, compress_ranges, expand_ranges
from brace_rag.corpus.registry import SchemeRegistry
from brace_rag.corpus.scope import apply_scope, scope_ranges


def test_expand_and_compress_round_trip() -> None:
    assert expand_ranges(["22-24", "30", "23"]) == [22, 23, 24, 30]
    assert compress_ranges([30, 22, 23, 24, 24]) == ["22-24", "30"]
    assert compress_ranges([]) == []


@pytest.mark.parametrize("bad", ["0", "5-3", "a-b", "3-", "1,2"])
def test_bad_ranges_are_rejected(bad: str) -> None:
    with pytest.raises(ValidationError):
        Document.model_validate(doc_dict(ingest_pages=[bad]))


def test_ranges_must_fit_the_document() -> None:
    with pytest.raises(ValidationError, match="beyond"):
        Document.model_validate(doc_dict(pages=10, ingest_pages=["9-11"]))


def test_pages_to_ingest() -> None:
    assert Document.model_validate(doc_dict(pages=3)).pages_to_ingest() == [1, 2, 3]
    scoped = Document.model_validate(doc_dict(pages=40, ingest_pages=["2-3", "30"]))
    assert scoped.pages_to_ingest() == [2, 3, 30]


def test_scope_ranges_merge_clip_and_report_uncited_docs() -> None:
    manifest = Manifest.model_validate(
        manifest_dict(doc_dict("doc-a-en", pages=40), doc_dict("doc-b-en", pages=10))
    )
    registry = SchemeRegistry.model_validate(
        {
            "version": 1,
            "schemes": [
                scheme_dict(
                    eligibility_pages=[
                        {"doc_id": "doc-a-en", "page": 2},
                        {"doc_id": "doc-a-en", "page": 6},
                        {"doc_id": "doc-a-en", "page": 39},
                    ],
                    status_evidence=[{"doc_id": "doc-a-en", "page": 20}],
                )
            ],
        }
    )
    a, b = scope_ranges(registry, manifest, context=3)
    assert a.ranges == ["1-9", "17-23", "36-40"]  # 2+-3 and 6+-3 merge; 39+3 clipped at 40
    assert a.pages == 9 + 7 + 5
    assert a.cited == [2, 6, 20, 39]
    assert b.ranges == []
    assert b.pages == 0
    scoped = apply_scope(manifest, [a, b])
    assert scoped.documents[0].ingest_pages == ["1-9", "17-23", "36-40"]
    assert scoped.documents[1].ingest_pages == []
    assert manifest.documents[0].ingest_pages is None  # the input is not mutated
