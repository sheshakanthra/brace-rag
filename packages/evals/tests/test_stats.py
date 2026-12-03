"""Golden-set coverage stats and deterministic splits (docs/06-EVALUATION.md §3-4)."""

from datetime import date
from typing import Any

from brace_evals.golden import GoldenItem
from brace_evals.stats import SplitConfig, is_cross_lingual, render_stats, split_of

DOC_LANGS = {"doc-en": "en", "doc-ta": "ta", "doc-bi": "bi"}


def item(i: int, **over: Any) -> GoldenItem:
    base: dict[str, Any] = {
        "id": f"q{i:03d}",
        "question": "q",
        "lang": "en",
        "script": "latin",
        "category": "scheme_info",
        "scheme_ids": ["scheme-a"],
        "expected_behavior": "answer",
        "gold_evidence": [{"doc_id": "doc-en", "page": 1, "quote": "x"}],
        "author": "SK",
        "created_on": date(2026, 12, 5),
    }
    base.update(over)
    return GoldenItem.model_validate(base)


def test_split_is_deterministic_and_balanced() -> None:
    cfg = SplitConfig(seed=7, dev_ratio=0.5)
    ids = [f"q{i:03d}" for i in range(1000)]
    first = [split_of(i, cfg) for i in ids]
    assert first == [split_of(i, cfg) for i in ids]
    assert 400 < first.count("dev") < 600
    assert split_of("q001", SplitConfig(seed=7, dev_ratio=1.0)) == "dev"
    assert split_of("q001", SplitConfig(seed=7, dev_ratio=0.0)) == "test"


def test_cross_lingual() -> None:
    ta_on_en = item(1, lang="ta", script="tamil")
    assert is_cross_lingual(ta_on_en, DOC_LANGS)
    assert not is_cross_lingual(item(2), DOC_LANGS)  # en on en
    mixed = item(3, lang="mixed")
    assert not is_cross_lingual(mixed, DOC_LANGS)
    en_on_bi = item(4, gold_evidence=[{"doc_id": "doc-bi", "page": 1, "quote": "x"}])
    assert not is_cross_lingual(en_on_bi, DOC_LANGS)


def test_render_stats_counts_and_excludes_examples() -> None:
    items = [
        item(1, verified=True),
        item(2, lang="ta", script="tamil", scheme_ids=["scheme-a", "scheme-b"]),
        item(3, category="out_of_scope", expected_behavior="abstain", scheme_ids=[]),
        item(4, example=True),
    ]
    md = render_stats(
        items,
        ["scheme-a", "scheme-b", "scheme-c"],
        DOC_LANGS,
        "eval/golden/golden.yaml",
        date(2026, 12, 5),
        SplitConfig(seed=1, dev_ratio=0.5),
    )
    assert "Items: **3** (1 verified). Excluded: 1 `example: true` item(s)." in md
    assert "| `scheme-a` | 1 | 1 | 0 | 2 | ⬜ |" in md
    assert "| `scheme-c` | 0 | 0 | 0 | 0 | ⬜ |" in md
    assert "| cross-lingual (question ≠ evidence doc language) | 1 | ≥ 20 | ⬜ |" in md
    assert "dev" in md
    assert "test" in md
