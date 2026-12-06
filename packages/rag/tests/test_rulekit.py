"""Rule files on disk: loading, quotes, scenarios, dumping and reports (invented rules only)."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from corpus_factories import doc_dict, manifest_dict, scheme_dict

from brace_engine.facts import FactsRegistry, parse_facts
from brace_engine.rules import SchemeRule
from brace_engine.ruleset import build_ruleset, parse_rule
from brace_engine.scenarios import ScenarioFile
from brace_rag.corpus.manifest import Manifest
from brace_rag.corpus.registry import SchemeRegistry
from brace_rag.issues import Issue
from brace_rag.quotes import missing_digits, quote_score
from brace_rag.rule_reports import can_be_eligible, draft_summary, rendered_rules
from brace_rag.rulekit import (
    RulebookError,
    check_rule_quotes,
    check_rules,
    dump_rule,
    load_rulebook,
)

PAGE = "Eligibility: age 60 years and above. Income not exceeding Rs.1.20 lakh. Five acres or less."
QUOTE = {"doc_id": "doc-a-en", "page": 1, "quote": "age 60 years and above"}


def _fact(type_: str, label: str, **over: Any) -> dict[str, Any]:
    text = {"en": label, "ta": f"{label}-ta"}
    return {"type": type_, "sensitivity": "low", "label": text, "ask": text, "why": text, **over}


FACTS_DATA = {
    "version": 1,
    "facts": {
        "age": _fact("integer", "Age", min=0, max=120),
        "income": _fact("money_inr", "Income", min=0, period="annual"),
        "acres": _fact("decimal", "Land", min=0),
        "poor": _fact("boolean", "Poor"),
    },
}
FACTS: FactsRegistry = parse_facts(FACTS_DATA)


def pages(doc_id: str, page: int) -> str | None:
    return PAGE if (doc_id, page) == ("doc-a-en", 1) else None


def cond(fact: str, op: str, value: Any = None, quote: str = QUOTE["quote"], **cite: Any) -> Any:
    body = {"fact": fact, "op": op} | ({} if value is None else {"value": value})
    if fact == "income":
        body["period"] = "annual"
    return {"cond": body, "cite": QUOTE | {"quote": quote} | cite}


UNCLEAR = {"unclear": {"about": {"en": "who is poor", "ta": "யார் ஏழை"}, "cite": QUOTE}}


def rule(eligibility: Any, **over: Any) -> SchemeRule:
    base = {"scheme_id": "scheme-a", "version": 1, "status": "draft", "eligibility": eligibility}
    return parse_rule(base | over)


GOOD = rule({"all": [cond("age", "gte", 60), UNCLEAR]})
CASES = [
    {"name": "59", "facts": {"age": 59}, "expect": "NOT_ELIGIBLE"},
    {"name": "60", "facts": {"age": 60}, "expect": "UNKNOWN", "expect_reason": "RULE_UNCLEAR"},
    {"name": "none", "facts": {}, "expect": "UNKNOWN", "expect_reason": "MISSING_FACTS"},
]
TESTS = {
    "scheme_id": "scheme-a",
    "as_of": "2026-12-01",
    "cases": [c | {"origin": "generated", "needs_review": True} for c in CASES],
}
REGISTRY = SchemeRegistry.model_validate({"version": 1, "schemes": [scheme_dict()]})
MANIFEST = Manifest.model_validate(manifest_dict(doc_dict(pages=9)))


def put(root: Path, rel: str, data: object) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else yaml.safe_dump(data, allow_unicode=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def rules_dir(tmp_path: Path) -> Path:
    put(tmp_path, "facts.yaml", FACTS_DATA)
    put(tmp_path, "registry.yaml", {"version": 1, "schemes": [scheme_dict()]})
    put(tmp_path, "schemes/scheme-a.yaml", dump_rule(GOOD))
    put(tmp_path, "tests/scheme-a.yaml", TESTS)
    return tmp_path


def errors(rules_dir: Path) -> list[str]:
    _, issues = check_rules(rules_dir, FACTS, REGISTRY, MANIFEST, pages)
    return [str(i) for i in issues if i.level == "error"]


# --------------------------------------------------------------------------- quotes
def test_quote_helpers() -> None:
    assert quote_score("AGE 60  years\nand above", PAGE) == 100
    assert quote_score("free bicycles for everyone", PAGE) < 80
    assert missing_digits("age 60 years", PAGE) == []
    assert missing_digits("age 61 years", PAGE) == ["61"]


def problems(node: Any) -> list[Issue]:
    return check_rule_quotes(rule(node), MANIFEST.by_id(), pages)


@pytest.mark.parametrize(
    ("node", "needle"),
    [
        (cond("age", "gte", 60, quote="free bicycles for everyone"), "quote not on doc-a-en p1"),
        (
            cond("age", "gte", 65, quote="Eligibility: age 65 years and above. Income not"),
            "numbers ['65'] in the quote",
        ),
        (cond("age", "gte", 60, doc_id="ghost"), "is not in the manifest"),
        (cond("age", "gte", 60, page=10), "page 10 > 9 pages"),
    ],
)
def test_bad_quotes_are_errors(node: Any, needle: str) -> None:
    (issue,) = [i for i in problems(node) if i.level == "error"]
    assert needle in issue.message
    assert issue.where == "eligibility"


def test_quote_warnings() -> None:
    assert problems(cond("age", "gte", 60)) == []
    assert problems(cond("income", "lte", 120000, quote="Income not exceeding Rs.1.20 lakh")) == []
    assert problems(cond("acres", "lte", 5, quote="Five acres or less")) == []
    (odd,) = problems(cond("age", "gte", 55))
    assert (odd.level, odd.message) == ("warning", "value [55.0] is not stated in the quote")
    (absent,) = problems(cond("age", "gte", 60, page=2))
    assert absent.level == "warning"
    assert "quote not checked" in absent.message
    (bare,) = problems({"unclear": {"about": {"en": "x", "ta": "y"}}})
    assert (bare.level, bare.message) == ("warning", "unclear node without a cite")
    assert check_rule_quotes(GOOD, None, pages) == []


# --------------------------------------------------------------------------- check_rules
def test_valid_rules(rules_dir: Path) -> None:
    ruleset, issues = check_rules(rules_dir, FACTS, REGISTRY, MANIFEST, pages)
    assert ruleset is not None
    assert [str(i) for i in issues] == [
        "WARNING rules/tests/scheme-a.yaml: 3 of 3 case(s) need review"
    ]


def test_missing_rule_file(rules_dir: Path) -> None:
    (rules_dir / "schemes/scheme-a.yaml").unlink()
    assert "active scheme has no rule file" in errors(rules_dir)[0]


@pytest.mark.parametrize(
    ("text", "needle"),
    [
        ("a: [", "invalid YAML"),
        ("scheme_id: scheme-a", "version: Field required"),
        (dump_rule(rule(cond("ghost", "is_true"))), "unknown fact 'ghost'"),
        (dump_rule(rule(cond("age", "gte", 999))), "must be at most 120"),
        (
            dump_rule(GOOD).replace("scheme_id: scheme-a", "scheme_id: b"),
            "does not match the file name",
        ),
    ],
)
def test_broken_rule_files(rules_dir: Path, text: str, needle: str) -> None:
    put(rules_dir, "schemes/scheme-a.yaml", text)
    ruleset, issues = check_rules(rules_dir, FACTS, REGISTRY, MANIFEST, pages)
    assert ruleset is None
    assert needle in str(issues[0])


def test_rule_for_an_unknown_scheme(rules_dir: Path) -> None:
    put(rules_dir, "schemes/b.yaml", dump_rule(rule(UNCLEAR, scheme_id="b")))
    put(rules_dir, "tests/b.yaml", TESTS | {"scheme_id": "b"})
    assert "ERROR   rules/schemes/b.yaml: scheme is not in rules/registry.yaml" in errors(rules_dir)
    with pytest.raises(RulebookError, match="not in the registry"):
        load_rulebook(rules_dir)


@pytest.mark.parametrize(
    ("tests", "needle"),
    [
        (None, "every rule needs scenario tests"),
        (TESTS | {"cases": []}, "at least 1"),
        (TESTS | {"cases": TESTS["cases"][:2]}, "2 case(s), need >= 3"),
        (TESTS | {"scheme_id": "other"}, "does not match the file"),
        (
            TESTS | {"cases": [TESTS["cases"][0] | {"expect": "ELIGIBLE"}] * 3},
            "expected ELIGIBLE, got NOT_ELIGIBLE",
        ),
    ],
)
def test_bad_scenarios(rules_dir: Path, tests: Any, needle: str) -> None:
    if tests is None:
        (rules_dir / "tests/scheme-a.yaml").unlink()
    else:
        put(rules_dir, "tests/scheme-a.yaml", tests)
    assert needle in errors(rules_dir)[0]


# --------------------------------------------------------------------------- load and dump
def test_load_rulebook(rules_dir: Path) -> None:
    book = load_rulebook(rules_dir)
    assert book.ruleset.rules == (GOOD,)
    assert book.registry.ids() == {"scheme-a"}


@pytest.mark.parametrize("victim", ["facts.yaml", "registry.yaml", "schemes/scheme-a.yaml"])
def test_load_rulebook_refuses_broken_files(rules_dir: Path, victim: str) -> None:
    put(rules_dir, victim, {"nonsense": 1})
    with pytest.raises(RulebookError):
        load_rulebook(rules_dir)


def test_dump_round_trips_and_stays_readable() -> None:
    item = {"en": "₹1,000: a month", "ta": "மாதம் ₹1,000", "cite": QUOTE}
    full = rule(
        {"any": [cond("age", "gte", 60), {"not": UNCLEAR}]},
        exclusions=cond("poor", "is_false"),
        display={"benefit": item, "documents": [item]},
        open_questions=["Why?"],
    )
    text = dump_rule(full, "# A header.\n")
    assert parse_rule(yaml.safe_load(text)) == full
    assert "    - cond: {fact: age, op: gte, value: 60}\n" in text
    assert "# A header.\n" in text
    assert "verified" not in text
    assert "மாதம்" in text
    assert "exclusions" not in dump_rule(GOOD)


# --------------------------------------------------------------------------- reports
@pytest.mark.parametrize(
    ("eligibility", "exclusions", "expected"),
    [
        (cond("poor", "is_true"), None, True),
        (UNCLEAR, None, False),
        ({"all": [cond("poor", "is_true"), UNCLEAR]}, None, False),
        ({"any": [cond("poor", "is_true"), UNCLEAR]}, None, True),
        ({"not": {"all": [cond("poor", "is_true"), UNCLEAR]}}, None, True),
        ({"not": {"any": [cond("poor", "is_true"), UNCLEAR]}}, None, False),
        (cond("poor", "is_true"), UNCLEAR, False),
        (cond("poor", "is_true"), {"any": [UNCLEAR, cond("age", "gte", 60)]}, False),
        (cond("poor", "is_true"), cond("age", "gte", 60), True),
    ],
)
def test_can_be_eligible(eligibility: Any, exclusions: Any, expected: bool) -> None:
    assert can_be_eligible(rule(eligibility, exclusions=exclusions)) is expected


def test_reports() -> None:
    item = {"en": "Money", "ta": "பணம்", "cite": QUOTE}
    r = rule(
        {"all": [cond("age", "gte", 60), UNCLEAR]},
        exclusions=cond("poor", "is_false"),
        display={"benefit": item},
        open_questions=["Who is poor?"],
    )
    ruleset = build_ruleset(FACTS, [r])
    summary = draft_summary(ruleset, REGISTRY, {"scheme-a": ScenarioFile.model_validate(TESTS)})
    assert "| `scheme-a` | draft | 2 | 1 | no | 0 / 3 |" in summary
    assert "**0 of 1 rules can reach ELIGIBLE.**" in summary
    assert "- Who is poor?" in summary
    text = rendered_rules(ruleset, REGISTRY)
    assert "  - Age is 60 or more `doc-a-en p1`" in text
    assert "  - ஆவணத்தில் தெளிவாக இல்லை: யார் ஏழை" in text
    assert "Who is excluded" in text
    assert "- benefit: பணம்" in text
    assert '- `doc-a-en p1`: "age 60 years and above"' in text
