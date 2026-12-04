"""Retrieval metrics (docs/06 §5.1): matching, per-item metrics, eligibility, slices, gate.

Golden items here are invented test objects built in code, not golden-set content.
"""

from datetime import date
from typing import Any

import pytest

from brace_evals.golden import Evidence, GoldenItem
from brace_evals.retrieval import (
    RankedChunk,
    baseline_from,
    chunk_matches,
    eligible,
    evaluate,
    gate,
    item_metrics,
    norm,
    to_json,
    to_markdown,
)
from brace_evals.stats import SplitConfig

EV = Evidence(doc_id="doc-en", page=5, quote="Applicants must be 60 years of age.")
EV2 = Evidence(doc_id="doc-ta", page=9, quote="வயது ௬௦ ஆக இருக்க வேண்டும்")
SPLIT = SplitConfig(seed=13, dev_ratio=0.4)
DOC_LANGS = {"doc-en": "en", "doc-ta": "ta"}


def rc(doc: str, page: int, text: str, cid: str = "c") -> RankedChunk:
    return RankedChunk(cid.ljust(16, "0"), doc, page, page, text)


HIT = rc("doc-en", 5, "Intro. Applicants must be 60 years of age! More text.", "hit")
HIT_TA = rc("doc-ta", 10, "தகுதி: வயது 60 ஆக இருக்க வேண்டும்.", "hitta")
MISS = rc("doc-en", 20, "Something unrelated about fisheries.", "miss")


def item(**kw: Any) -> GoldenItem:
    base: dict[str, Any] = {
        "id": "t001",
        "question": "q",
        "lang": "en",
        "script": "latin",
        "category": "scheme_info",
        "expected_behavior": "answer",
        "gold_evidence": [EV],
        "author": "T",
        "created_on": date(2026, 12, 3),
        "verified": True,
    }
    return GoldenItem.model_validate({**base, **kw})


def test_norm_maps_tamil_digits_and_punctuation() -> None:
    assert norm("வயது ௬௦,  ஆக!") == "வயது 60 ஆக"
    assert norm("Rs.1,00,000") == "rs 1 00 000"


def test_chunk_match_needs_doc_page_window_and_quote() -> None:
    assert chunk_matches(HIT, EV)
    assert chunk_matches(rc("doc-en", 6, HIT.text), EV)  # ±1 page
    assert not chunk_matches(rc("doc-en", 7, HIT.text), EV)
    assert not chunk_matches(rc("doc-x", 5, HIT.text), EV)
    assert not chunk_matches(MISS, EV)
    assert chunk_matches(HIT_TA, EV2)


def test_item_metrics_ranks() -> None:
    m = item_metrics([MISS, HIT, MISS], [EV])
    assert m["recall@1"] == 0.0
    assert m["recall@3"] == 1.0
    assert m["hit@1"] == 0.0
    assert m["hit@5"] == 1.0
    assert m["mrr@10"] == pytest.approx(0.5)
    assert m["ndcg@10"] == pytest.approx(1 / 1.5849625, rel=1e-6)


def test_item_metrics_two_spans_partial_recall() -> None:
    m = item_metrics([HIT, MISS], [EV, EV2])
    assert m["recall@10"] == 0.5
    assert m["hit@10"] == 1.0
    perfect = item_metrics([HIT, HIT_TA], [EV, EV2])
    assert perfect["ndcg@10"] == pytest.approx(1.0)
    dup = item_metrics([HIT, HIT], [EV, EV2])  # the same span twice counts once
    assert dup["ndcg@10"] < 1.0


def test_no_match_scores_zero() -> None:
    m = item_metrics([MISS], [EV])
    assert m["mrr@10"] == 0.0
    assert m["ndcg@10"] == 0.0


def test_eligibility_reasons() -> None:
    assert eligible(item()) is None
    assert eligible(item(example=True)) == "example"
    assert eligible(item(verified=False)) == "unverified"
    assert eligible(item(category="out_of_scope", expected_behavior="abstain")) == "not_answer"
    assert eligible(item(gold_evidence=[])) == "no_evidence"


def _search(_q: str) -> tuple[list[RankedChunk], list[RankedChunk], float | None]:
    return [MISS, HIT], [HIT, MISS], 0.8


def test_evaluate_counts_exclusions_and_slices() -> None:
    items = [
        item(id="t001"),
        item(id="t002", lang="ta", script="tamil"),  # ta question, en evidence: cross-lingual
        item(id="t003", example=True),
        item(id="t004", verified=False),
    ]
    rep = evaluate(items, "all", SPLIT, DOC_LANGS, _search)
    assert rep.n == 2
    assert rep.excluded == {"example": 1, "unverified": 1}
    assert rep.overall["post"]["recall@1"] == 1.0
    assert rep.overall["pre"]["recall@1"] == 0.0
    assert rep.slices["lang"]["ta"]["n"] == 1
    assert rep.slices["cross_lingual"]["cross-lingual"]["n"] == 1
    assert rep.slices["cross_lingual"]["same-language"]["n"] == 1
    data = to_json(rep)
    assert data["items"][0]["top"][0]["doc_id"] == "doc-en"
    md = to_markdown(rep)
    assert "N = 2" in md
    assert "cross_lingual=cross-lingual" in md


def test_evaluate_respects_split() -> None:
    ids = [f"t{i:03d}" for i in range(40)]
    rep_dev = evaluate([item(id=i) for i in ids], "dev", SPLIT, DOC_LANGS, _search)
    rep_test = evaluate([item(id=i) for i in ids], "test", SPLIT, DOC_LANGS, _search)
    assert rep_dev.n + rep_test.n == 40
    assert rep_dev.excluded == {"other_split": rep_test.n}


def test_empty_split_reports_na() -> None:
    rep = evaluate([item(example=True)], "dev", SPLIT, DOC_LANGS, _search)
    assert rep.n == 0
    assert rep.overall["post"]["recall@5"] is None
    md = to_markdown(rep)
    assert "every metric is **n/a**" in md
    assert "| overall | 0 |" in md


def test_gate_flags_drops_over_threshold() -> None:
    rep = evaluate([item()], "all", SPLIT, DOC_LANGS, _search)
    base = baseline_from(rep)
    assert base["metrics"] == {"recall@5": 1.0, "hit@5": 1.0}
    assert gate(rep, base) == []
    worse = evaluate([item()], "all", SPLIT, DOC_LANGS, lambda _q: ([MISS], [MISS], None))
    fails = gate(worse, base)
    assert len(fails) == 2
    assert gate(worse, {"n": 0, "metrics": {"recall@5": None}}) == []
