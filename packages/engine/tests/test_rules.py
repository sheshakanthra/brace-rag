"""Rule DSL models, static checks, versions, planner, renderer, fact values and scenarios."""

from datetime import date
from fractions import Fraction
from typing import Any

import pytest
from engine_factories import (
    AS_OF,
    CITE,
    STAMP,
    cond,
    fact,
    make_rule,
    make_ruleset,
    registry,
    rule_data,
    unclear,
)
from pydantic import ValidationError

from brace_engine import build_ruleset, next_questions, parse_rule, render_rule, validate_facts
from brace_engine.evaluator import SchemeResult, evaluate_all
from brace_engine.facts import FactValueError, parse_facts, parse_value
from brace_engine.render import condition_text, format_number, format_value, group_digits
from brace_engine.rules import (
    AllNode,
    AnyNode,
    Cond,
    CondNode,
    NotNode,
    UnclearNode,
    children,
)
from brace_engine.ruleset import RuleSchemaError, check_cond
from brace_engine.scenarios import ScenarioFile, run_scenarios

REG = registry()


# --------------------------------------------------------------------------- DSL
def test_rule_round_trips_through_json() -> None:
    rule = make_rule(
        {"all": [cond("flag_a", "is_true"), {"not": {"any": [unclear(), cond("age", "gte", 1)]}}]},
        exclusions=cond("flag_b", "is_true"),
        age_as_of=date(2026, 1, 1),
    )
    again = parse_rule(rule.model_dump(mode="json", by_alias=True))
    assert again == rule
    assert [p for p, _ in rule.leaves()] == [
        "eligibility.all[0]",
        "eligibility.all[1].not.any[0]",
        "eligibility.all[1].not.any[1]",
        "exclusions",
    ]


def test_nodes_accept_model_instances() -> None:
    leaf = CondNode.model_validate(cond("flag_a", "is_true"))
    maybe = UnclearNode.model_validate(unclear())
    tree = AllNode(all=(AnyNode(any=(leaf, maybe)), NotNode.model_validate({"not": leaf})))
    assert len(children(tree)) == 2
    assert children(leaf) == ()


@pytest.mark.parametrize(
    "bad",
    [
        {"all": []},
        {"any": []},
        {"all": [cond("flag_a", "is_true")], "any": [cond("flag_a", "is_true")]},
        {"cond": {"fact": "flag_a", "op": "is_true"}},  # no cite
        {"cond": {"fact": "flag_a", "op": "provided"}, "cite": CITE},
        {"cond": {"fact": "flag_a", "op": "is_true"}, "cite": {**CITE, "quote": ""}},
        {"cond": {"fact": "flag_a", "op": "is_true"}, "cite": {**CITE, "page": 0}},
        {"unclear": {"about": {"en": "only English"}}},
        {"maybe": []},
        "flag_a",
    ],
)
def test_malformed_nodes_are_rejected_at_load(bad: Any) -> None:
    with pytest.raises(RuleSchemaError):
        parse_rule(rule_data(bad))


def test_verified_needs_a_name_and_a_date() -> None:
    with pytest.raises(RuleSchemaError, match="verified_by and verified_on"):
        parse_rule(rule_data(cond("flag_a", "is_true"), status="verified"))
    assert parse_rule(rule_data(cond("flag_a", "is_true"), **STAMP)).status == "verified"


@pytest.mark.parametrize(
    ("node", "needle"),
    [
        (cond("ghost", "is_true"), "unknown fact"),
        (cond("flag_a", "gte", 1), "does not apply to a boolean"),
        (cond("tags", "eq", "x"), "does not apply to a enum_set"),
        (cond("colour", "contains_any", ["red"]), "does not apply to a enum"),
        (cond("flag_a", "is_true", True), "takes no value"),
        (cond("count", "gte"), "needs a value"),
        (cond("count", "gte", [1]), "needs a single value"),
        (cond("count", "in", 1), "needs a list"),
        (cond("count", "in", []), "list is empty"),
        (cond("count", "gte", 101), "must be at most 100"),
        (cond("count", "gte", -1), "must be at least 0"),
        (cond("count", "gte", 1.5), "whole number"),
        (cond("colour", "eq", "pink"), "not one of the listed values"),
        (cond("tags", "contains_any", ["x", "pink"]), "not one of the listed values"),
        (cond("count", "between", [40, 20]), "low <= high"),
        (cond("count", "between", [1, 2, 3]), "low <= high"),
        (cond("income", "lte", 5), "must declare `period`"),
        (cond("income", "lte", 5, period="point_in_time"), "cannot compare"),
        (cond("assets", "lte", 5, period="annual"), "cannot compare"),
        (cond("count", "lte", 5, period="annual"), "only allowed on money"),
        (cond("flag_a", "eq", 1), "expected true or false"),
    ],
)
def test_static_checks(node: dict[str, Any], needle: str) -> None:
    with pytest.raises(RuleSchemaError, match=needle) as exc:
        make_ruleset(make_rule({"all": [node]}))
    assert "example-scheme: eligibility.all[0]" in exc.value.problems[0]


def test_duplicate_scheme_ids_are_rejected() -> None:
    rule = make_rule(cond("flag_a", "is_true"))
    with pytest.raises(RuleSchemaError, match="duplicate rule"):
        make_ruleset(rule, rule)


def test_monthly_and_annual_money_may_mix() -> None:
    assert check_cond(Cond(fact="income", op="lte", value=1, period="monthly"), REG) == []


def test_version_depends_on_content_only() -> None:
    a = make_rule(cond("flag_a", "is_true"))
    b = make_rule(cond("flag_b", "is_true"), scheme_id="b-scheme")
    one = make_ruleset(a, b)
    assert one.version == make_ruleset(b, a).version
    assert one.version != make_ruleset(a).version
    assert one.get("b-scheme") == b
    assert one.get("ghost") is None
    changed = parse_facts({"version": 2, "facts": {"flag_a": fact("boolean")}})
    assert build_ruleset(changed, [a]).version != make_ruleset(a).version


def test_display_items_and_cites() -> None:
    item = {"en": "E", "ta": "T", "cite": CITE}
    rule = make_rule(
        {"all": [cond("flag_a", "is_true"), unclear()]},
        display={"benefit": item, "documents": [item], "how_to_apply": item},
    )
    assert [p for p, _ in rule.cites()] == [
        "eligibility.all[0]",
        "eligibility.all[1]",
        "display.benefit",
        "display.documents[0]",
        "display.how_to_apply",
    ]
    assert make_rule(unclear()).display.items() == ()


# --------------------------------------------------------------------------- fact values
@pytest.mark.parametrize(
    ("fact_id", "raw", "value"),
    [
        ("flag_a", False, False),
        ("count", 7, 7),
        ("acres", 2.1, Fraction("2.1")),
        ("acres", 3, Fraction(3)),
        ("acres", Fraction(1, 3), Fraction(1, 3)),
        ("income", 10, 10),
        ("colour", "red", "red"),
        ("tags", ["x", "x"], frozenset({"x"})),
        ("tags", {"y"}, frozenset({"y"})),
        ("born", "1990-05-06", date(1990, 5, 6)),
    ],
)
def test_parse_value(fact_id: str, raw: Any, value: Any) -> None:
    got = parse_value(REG.facts[fact_id], raw)
    assert got == value
    assert type(got) is type(value)


@pytest.mark.parametrize(
    ("fact_id", "raw", "code"),
    [
        ("flag_a", 1, "wrong_type"),
        ("count", True, "wrong_type"),
        ("count", 2.0, "wrong_type"),
        ("count", "2", "wrong_type"),
        ("count", 101, "out_of_domain"),
        ("income", 10**16, "out_of_domain"),
        ("acres", float("inf"), "wrong_type"),
        ("acres", True, "wrong_type"),
        ("acres", "2", "wrong_type"),
        ("acres", -1, "out_of_domain"),
        ("colour", 3, "wrong_type"),
        ("colour", "pink", "out_of_domain"),
        ("tags", "x", "wrong_type"),
        ("tags", ["pink"], "out_of_domain"),
        ("tags", [3], "wrong_type"),
        ("born", "06-05-1990", "wrong_type"),
        ("born", 19900506, "wrong_type"),
    ],
)
def test_parse_value_errors(fact_id: str, raw: Any, code: str) -> None:
    with pytest.raises(FactValueError) as exc:
        parse_value(REG.facts[fact_id], raw)
    assert exc.value.code == code


def test_validate_facts_reports_everything_without_echoing_values() -> None:
    values, issues = validate_facts(
        REG, {"count": 5, "flag_a": None, "colour": "my-secret", "ghost": "my-secret"}
    )
    assert values == {"count": 5}
    assert [(i.fact_id, i.code) for i in issues] == [
        ("colour", "out_of_domain"),
        ("ghost", "unknown_fact"),
    ]
    assert "my-secret" not in repr([i.message for i in issues])


# --------------------------------------------------------------------------- planner
def result(scheme_id: str, *missing: str, code: Any = "MISSING_FACTS") -> SchemeResult:
    return SchemeResult(scheme_id, "UNKNOWN", code, missing, (), (), (), (), 1, "v")


def test_planner_prefers_facts_that_finish_a_scheme() -> None:
    qs = next_questions(
        [result("s1", "flag_b"), result("s2", "flag_a", "count"), result("s3", "flag_a", "colour")],
        REG,
    )
    assert [(q.fact_id, q.score) for q in qs] == [
        ("flag_a", Fraction(1)),  # ties with flag_b on score; less sensitive goes first
        ("flag_b", Fraction(1)),
        ("count", Fraction(1, 2)),  # ties with colour; registry order
    ]
    assert qs[0].scheme_ids == ("s2", "s3")


def test_planner_skips_asked_declined_and_other_outcomes() -> None:
    results = [
        result("s1", "flag_a", "flag_b", "count"),
        result("s2", "colour", code="RULE_UNCLEAR"),
    ]
    qs = next_questions(results, REG, asked={"flag_a"}, declined={"flag_b"})
    assert [q.fact_id for q in qs] == ["count"]
    assert qs[0].score == Fraction(1, 3)  # a declined fact still counts as missing
    assert next_questions(results, REG, max_n=0) == ()
    assert next_questions([], REG) == ()


def test_planner_end_to_end() -> None:
    rule = make_rule({"all": [cond("flag_a", "is_true"), cond("count", "gte", 3)]}, **STAMP)
    rs = make_ruleset(rule)
    facts: dict[str, Any] = {"count": 3}
    (q,) = next_questions(evaluate_all(rs, facts, as_of=AS_OF), rs.facts)
    assert q.fact_id == "flag_a"


# --------------------------------------------------------------------------- renderer
@pytest.mark.parametrize(
    ("n", "text"),
    [
        (0, "0"),
        (999, "999"),
        (1000, "1,000"),
        (100000, "1,00,000"),
        (12345678, "1,23,45,678"),
        (-1500, "-1,500"),
    ],
)
def test_indian_grouping(n: int, text: str) -> None:
    assert group_digits(n) == text


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (Fraction(5), "5"),
        (Fraction(5, 2), "2.5"),
        (Fraction(1, 3), "0.33"),
        (Fraction(-5, 2), "-2.5"),
        (Fraction(-1, 1000), "0"),
        (Fraction("1999.995"), "2,000"),
    ],
)
def test_decimals(value: Fraction, text: str) -> None:
    assert format_number(value) == text


@pytest.mark.parametrize(
    ("fact_id", "value", "en", "ta"),
    [
        ("flag_a", True, "yes", "ஆம்"),
        ("income", 250000, "₹2,50,000 a year", "ஆண்டுக்கு ₹2,50,000"),
        ("pension", 10000, "₹10,000 a month", "மாதம் ₹10,000"),
        ("assets", 100000, "₹1,00,000", "₹1,00,000"),
        ("age", 60, "60 years", "60 ஆண்டுகள்"),
        ("count", 1500, "1,500", "1,500"),
        ("born", date(1990, 5, 6), "06-05-1990", "06-05-1990"),
        ("colour", "red", "Red", "red-ta"),
        ("tags", frozenset({"z", "x"}), "X, Z", "x-ta, z-ta"),
        ("tags", frozenset[str](), "none", "எதுவும் இல்லை"),
    ],
)
def test_format_value(fact_id: str, value: Any, en: str, ta: str) -> None:
    got = format_value(REG.facts[fact_id], value)
    assert (got.en, got.ta) == (en, ta)


@pytest.mark.parametrize(
    ("node", "en"),
    [
        (cond("colour", "eq", "red"), "Colour: Red"),
        (cond("colour", "ne", "red"), "Colour: not Red"),
        (cond("colour", "in", ["red", "blue"]), "Colour is one of: Red, Blue"),
        (cond("colour", "not_in", ["red"]), "Colour is none of: Red"),
        (cond("count", "lt", 5), "Count is less than 5"),
        (cond("count", "lte", 5), "Count is 5 or less"),
        (cond("count", "gt", 5), "Count is more than 5"),
        (cond("age", "gte", 60), "Age is 60 years or more"),
        (cond("age", "between", [20, 40]), "Age is from 20 years to 40 years"),
        (cond("flag_a", "is_true"), "Flag A: yes"),
        (cond("flag_a", "is_false"), "Flag A: no"),
        (cond("flag_a", "eq", False), "Flag A: no"),
        (cond("tags", "contains_any", ["x", "y"]), "Tags includes any of: X, Y"),
        (cond("tags", "contains_all", ["x"]), "Tags includes all of: X"),
        (cond("income", "lt", 250000, period="annual"), "Income is less than ₹2,50,000 a year"),
        (cond("income", "lte", 9000, period="monthly"), "Income is ₹9,000 a month or less"),
        (cond("start", "lte", date(2019, 2, 1)), "Start date is 01-02-2019 or less"),
    ],
)
def test_condition_text(node: dict[str, Any], en: str) -> None:
    text = condition_text(CondNode.model_validate(node).cond, REG)
    assert text.en == en
    assert text.ta
    assert "{" not in text.ta


def test_render_rule_tree() -> None:
    rule = make_rule(
        {
            "all": [
                cond("age", "gte", 60),
                {"any": [unclear("poor"), {"not": cond("flag_a", "is_true")}]},
            ]
        },
        exclusions={"any": [cond("flag_b", "is_true")]},
    )
    out = render_rule(rule, REG)
    assert out.eligibility.kind == "all"
    age, either = out.eligibility.children
    assert (age.kind, age.path, age.text.en) == (
        "cond",
        "eligibility.all[0]",
        "Age is 60 years or more",
    )
    assert age.cite is not None
    assert [k.kind for k in either.children] == ["unclear", "not"]
    assert either.children[0].text.en == "Not clearly defined in the source: poor"
    assert out.exclusions is not None
    assert out.exclusions.children[0].path == "exclusions.any[0]"
    assert render_rule(make_rule(unclear()), REG).exclusions is None


# --------------------------------------------------------------------------- scenarios
def scenarios(*cases: dict[str, Any], scheme_id: str = "example-scheme") -> ScenarioFile:
    full = [{"origin": "generated", "name": f"case {i}"} | c for i, c in enumerate(cases)]
    return ScenarioFile.model_validate({"scheme_id": scheme_id, "as_of": AS_OF, "cases": full})


def test_scenarios_pass_and_fail() -> None:
    rs = make_ruleset(make_rule({"all": [cond("count", "gte", 60), unclear()]}))
    unclear_code = {"expect": "UNKNOWN", "expect_reason": "RULE_UNCLEAR"}
    missing = {"expect": "UNKNOWN", "expect_reason": "MISSING_FACTS"}
    good = scenarios(
        {"facts": {"count": 59}, "expect": "NOT_ELIGIBLE"},
        {"facts": {"count": 60}, **unclear_code},
        {"facts": {}, **missing, "expect_missing": ["count"]},
    )
    assert run_scenarios(good, rs) == []
    bad = scenarios(
        {"facts": {"count": 60}, "expect": "ELIGIBLE"},
        {"facts": {"count": 60}, **missing},
        {"facts": {}, **missing, "expect_missing": ["colour"]},
        {"facts": {"ghost": 1}, "expect": "ELIGIBLE"},
    )
    assert run_scenarios(bad, rs) == [
        "case 0: expected ELIGIBLE, got UNKNOWN (RULE_UNCLEAR)",
        "case 1: expected MISSING_FACTS, got RULE_UNCLEAR",
        "case 2: expected missing ['colour'], got ['count']",
        "case 3: fact ghost: unknown fact",
    ]
    assert run_scenarios(scenarios({"facts": {}, **missing}, scheme_id="nope"), rs) == [
        "no rule file for nope"
    ]


def test_unknown_scenarios_must_say_why() -> None:
    with pytest.raises(ValidationError, match="need expect_reason"):
        scenarios({"facts": {}, "expect": "UNKNOWN"})
