"""Golden-set validation (docs/06-EVALUATION.md §2)."""

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from brace_evals.golden import (
    Known,
    detect_script,
    validate_golden,
)
from brace_rag.quotes import normalize_for_match, processed_page_text

KNOWN = Known(
    scheme_ids=frozenset({"scheme-a", "scheme-b"}),
    doc_pages={"doc-a-en": 10, "doc-b-ta": None},
    doc_langs={"doc-a-en": "en", "doc-b-ta": "ta"},
    fact_keys=frozenset({"age_years", "marital_status"}),
)
PAGE = "Destitute Widow.\nAge:18 years and above, Fixed assets: Not exceeding Rs.1,00,000"


def page_text(doc_id: str, page: int) -> str | None:
    return PAGE if (doc_id, page) == ("doc-a-en", 3) else None


def item(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "q001",
        "question": "What is the age limit for the widow pension?",
        "lang": "en",
        "script": "latin",
        "category": "scheme_info",
        "scheme_ids": ["scheme-a"],
        "expected_behavior": "answer",
        "gold_evidence": [
            {"doc_id": "doc-a-en", "page": 3, "quote": "Age:18 years and above, Fixed assets"}
        ],
        "author": "SK",
        "created_on": "2026-12-05",
    }
    base.update(over)
    return base


def run(tmp_path: Path, *items: dict[str, Any]) -> list[str]:
    path = tmp_path / "golden.yaml"
    path.write_text(yaml.safe_dump(list(items), allow_unicode=True), encoding="utf-8")
    _, issues = validate_golden(path, KNOWN, page_text, label="eval/golden/golden.yaml")
    assert all(i.where.startswith("eval/golden/golden.yaml") for i in issues)
    return [str(i) for i in issues]


def has(issues: list[str], level: str, needle: str) -> bool:
    return any(i.startswith(level.upper()) and needle in i for i in issues)


def test_valid_item_has_no_issues(tmp_path: Path) -> None:
    assert run(tmp_path, item()) == []


def test_quote_matching_ignores_whitespace_and_case(tmp_path: Path) -> None:
    ev = [{"doc_id": "doc-a-en", "page": 3, "quote": "destitute widow. age:18 YEARS and above"}]
    assert run(tmp_path, item(gold_evidence=ev)) == []


@pytest.mark.parametrize(
    ("over", "level", "needle"),
    [
        ({"scheme_ids": ["ghost"]}, "error", "unknown scheme_id 'ghost'"),
        ({"profile": {"shoe_size": 9}}, "error", "profile key 'shoe_size'"),
        ({"gold_evidence": []}, "error", "answer items need gold_evidence"),
        (
            {"gold_evidence": [{"doc_id": "nope", "page": 1, "quote": "x"}]},
            "error",
            "'nope' is not in data/manifest.yaml",
        ),
        (
            {"gold_evidence": [{"doc_id": "doc-a-en", "page": 11, "quote": "x"}]},
            "error",
            "page 11 > 10 pages",
        ),
        (
            {"gold_evidence": [{"doc_id": "doc-a-en", "page": 3, "quote": "Rs.5,000 per month"}]},
            "error",
            "quote not found on doc-a-en p3",
        ),
        (
            {"gold_evidence": [{"doc_id": "doc-b-ta", "page": 2, "quote": "ஓய்வூதியம்"}]},
            "warning",
            "quote not checked",
        ),
        ({"expected_verdicts": {"scheme-b": "ELIGIBLE"}}, "error", "not in scheme_ids"),
        ({"expected_verdicts": {"scheme-a": "ELIGIBLE"}}, "warning", "Phase 04"),
        ({"category": "out_of_scope"}, "warning", "usually expects abstain"),
        ({"script": "tamil"}, "warning", "looks 'latin'"),
        (
            {
                "expected_behavior": "clarify",
                "category": "eligibility_incomplete",
                "gold_evidence": [],
            },
            "warning",
            "recommended for clarify",
        ),
    ],
)
def test_findings(tmp_path: Path, over: dict[str, Any], level: str, needle: str) -> None:
    assert has(run(tmp_path, item(**over)), level, needle)


def test_duplicate_ids(tmp_path: Path) -> None:
    assert has(run(tmp_path, item(), item()), "error", "duplicate id")


@pytest.mark.parametrize(
    "over", [{"id": "Q-1"}, {"lang": "hi"}, {"verified": "yes"}, {"surprise": 1}]
)
def test_schema_errors(tmp_path: Path, over: dict[str, Any]) -> None:
    issues = run(tmp_path, item(**over))
    assert issues
    assert all(i.startswith("ERROR") for i in issues)


def test_unreadable_file(tmp_path: Path) -> None:
    items, issues = validate_golden(tmp_path / "missing.yaml", KNOWN, page_text)
    assert items == []
    assert "not found" in issues[0].message


@pytest.mark.parametrize(
    ("text", "script"),
    [("முதியோர் ஓய்வூதியம்", "tamil"), ("pension venum", "latin"), ("PM kisan பணம்", "mixed")],
)
def test_detect_script(text: str, script: str) -> None:
    assert detect_script(text) == script


def test_normalize_for_match_uses_nfc() -> None:
    decomposed = "கொ"  # க + ெ + ா
    assert normalize_for_match(f"  A\n{decomposed} ") == normalize_for_match("a கொ")


def test_processed_page_text(tmp_path: Path) -> None:
    lines = [{"page": 1, "text": "one"}, {"page": 2, "text": "இரண்டு"}]
    (tmp_path / "doc-a-en.pages.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8"
    )
    lookup = processed_page_text(tmp_path)
    assert lookup("doc-a-en", 2) == "இரண்டு"
    assert lookup("doc-a-en", 9) is None
    assert lookup("other", 1) is None
