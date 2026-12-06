"""Evaluator: operators, nesting, exclusions, ages, money, verdict mapping and the review gate."""

import json
from datetime import date
from fractions import Fraction
from typing import Any

import pytest
from engine_factories import (
    AS_OF,
    CITE,
    STAMP,
    cond,
    make_rule,
    make_ruleset,
    run,
    unclear,
)

from brace_engine.evaluator import (
    age_on,
    evaluate_all,
    evaluate_rule,
    json_value,
    possible_ages,
)
from brace_engine.logic import Tri, all3, any3, not3, tri

T, F, U = "ELIGIBLE", "NOT_ELIGIBLE", "UNKNOWN"


# --------------------------------------------------------------------------- logic
@pytest.mark.parametrize(
    ("a", "b", "both", "either"),
    [
        ("T", "T", "T", "T"),
        ("T", "U", "U", "T"),
        ("T", "F", "F", "T"),
        ("U", "U", "U", "U"),
        ("U", "F", "F", "U"),
        ("F", "F", "F", "F"),
    ],
)
def test_kleene_tables(a: str, b: str, both: str, either: str) -> None:
    for pair in ([Tri(a), Tri(b)], [Tri(b), Tri(a)]):
        assert all3(pair) is Tri(both)
        assert any3(pair) is Tri(either)


def test_not_and_empty_groups() -> None:
    assert [not3(Tri.T), not3(Tri.F), not3(Tri.U)] == [Tri.F, Tri.T, Tri.U]
    assert all3([]) is Tri.T
    assert any3([]) is Tri.F
    assert tri(True) is Tri.T
    assert tri(False) is Tri.F


def test_three_valued_results_refuse_to_be_booleans() -> None:
    with pytest.raises(TypeError, match="no truth value"):
        bool(Tri.U)


# --------------------------------------------------------------------------- operators
@pytest.mark.parametrize(
    ("node", "value", "verdict"),
    [
        (cond("flag_a", "eq", True), True, T),
        (cond("flag_a", "ne", True), True, F),
        (cond("flag_a", "is_true"), True, T),
        (cond("flag_a", "is_true"), False, F),
        (cond("flag_a", "is_false"), False, T),
        (cond("flag_a", "is_false"), True, F),
        (cond("count", "eq", 5), 5, T),
        (cond("count", "ne", 5), 5, F),
        (cond("count", "in", [1, 2]), 2, T),
        (cond("count", "not_in", [1, 2]), 2, F),
        (cond("count", "lt", 60), 59, T),
        (cond("count", "lt", 60), 60, F),
        (cond("count", "lte", 60), 60, T),
        (cond("count", "lte", 60), 61, F),
        (cond("count", "gt", 60), 61, T),
        (cond("count", "gt", 60), 60, F),
        (cond("count", "gte", 60), 60, T),
        (cond("count", "gte", 60), 59, F),
        (cond("count", "between", [20, 40]), 20, T),
        (cond("count", "between", [20, 40]), 40, T),
        (cond("count", "between", [20, 40]), 41, F),
        (cond("count", "between", [20, 40]), 19, F),
        (cond("acres", "lt", 5), 4.99, T),
        (cond("acres", "lt", 5), 5, F),
        (cond("acres", "eq", 0.1), 0.1, T),
        (cond("acres", "between", [0.5, 2.5]), 2.5, T),
        (cond("start", "lte", date(2019, 2, 1)), "2019-02-01", T),
        (cond("start", "gt", date(2019, 2, 1)), date(2019, 2, 1), F),
        (cond("start", "eq", date(2019, 2, 1)), "2019-02-01", T),
        (cond("colour", "eq", "red"), "red", T),
        (cond("colour", "ne", "red"), "red", F),
        (cond("colour", "in", ["red", "blue"]), "blue", T),
        (cond("colour", "not_in", ["red", "blue"]), "green", T),
        (cond("tags", "contains_any", ["x", "y"]), ["y", "z"], T),
        (cond("tags", "contains_any", ["x", "y"]), ["z"], F),
        (cond("tags", "contains_any", ["x"]), [], F),
        (cond("tags", "contains_all", ["x", "y"]), ["x", "y", "z"], T),
        (cond("tags", "contains_all", ["x", "y"]), ["x"], F),
    ],
)
def test_operators(node: dict[str, Any], value: Any, verdict: str) -> None:
    fact_id = node["cond"]["fact"]
    assert run(node, {fact_id: value}).verdict == verdict
    absent = run(node, {})
    assert (absent.verdict, absent.reason_code) == (U, "MISSING_FACTS")
    assert absent.missing_facts == (fact_id,)


@pytest.mark.parametrize(
    "bad",
    ["60", True, 1.5, -1, 101, 10**4000, float("nan"), None, [], {}],
)
def test_bad_user_values_count_as_absent_and_never_raise(bad: Any) -> None:
    r = run(cond("count", "gte", 60), {"count": bad, "not_a_fact": bad})
    assert (r.verdict, r.missing_facts) == (U, ("count",))


# --------------------------------------------------------------------------- structure
def test_all_false_lists_only_failing_leaves_and_asks_nothing() -> None:
    r = run(
        {"all": [cond("count", "gte", 60), cond("flag_a", "is_true"), cond("flag_b", "is_true")]},
        {"count": 64, "flag_a": False},
    )
    assert (r.verdict, r.reason_code, r.missing_facts) == (F, "FAILED_CONDITIONS", ())
    assert [x.path for x in r.failed_conditions] == ["eligibility.all[1]"]
    assert r.decisive == r.failed_conditions
    assert [x.result for x in r.trace] == [Tri.T, Tri.F, Tri.U]  # complete, no short-circuit


def test_any_true_lists_the_true_branch() -> None:
    r = run(
        {"any": [cond("flag_a", "is_true"), cond("flag_b", "is_true"), unclear()]},
        {"flag_b": True},
    )
    assert (r.verdict, r.reason_code, r.missing_facts) == (T, None, ())
    assert [x.path for x in r.decisive] == ["eligibility.any[1]"]


def test_any_false_lists_every_alternative() -> None:
    r = run(
        {"any": [cond("flag_a", "is_true"), cond("flag_b", "is_true")]},
        {"flag_a": False, "flag_b": False},
    )
    assert r.verdict == F
    assert len(r.failed_conditions) == 2


def test_missing_facts_come_only_from_undecided_subtrees() -> None:
    r = run(
        {
            "all": [
                {"any": [cond("flag_a", "is_true"), cond("income", "lte", 1, period="annual")]},
                {"all": [cond("colour", "eq", "red"), cond("count", "gte", 1)]},
                cond("colour", "ne", "blue"),
            ]
        },
        {"flag_a": True},
    )
    assert r.reason_code == "MISSING_FACTS"
    assert r.missing_facts == ("colour", "count")  # first-seen order, no duplicates, no income
    assert [x.path for x in r.decisive] == ["eligibility.all[0].any[0]"]


def test_unclear_blocks_certainty_only_when_it_decides() -> None:
    node = {"all": [cond("flag_a", "is_true"), unclear("destitute")]}
    yes = run(node, {"flag_a": True})
    assert (yes.verdict, yes.reason_code, yes.missing_facts) == (U, "RULE_UNCLEAR", ())
    assert yes.reasons[-1].en == "Not clearly defined in the source: destitute"
    assert run(node, {"flag_a": False}).verdict == F
    assert run(node, {}).reason_code == "MISSING_FACTS"
    assert run({"any": [cond("flag_a", "is_true"), unclear()]}, {"flag_a": False}).verdict == U


def test_not_flips_the_value_and_keeps_the_leaves() -> None:
    node = {"not": cond("flag_a", "is_true")}
    assert run(node, {"flag_a": False}).verdict == T
    r = run(node, {"flag_a": True})
    assert r.verdict == F
    assert r.failed_conditions[0].path == "eligibility.not"
    assert r.failed_conditions[0].negated
    assert r.reasons[0].en.startswith("Excluded by: Flag A: yes")
    assert run({"not": node}, {"flag_a": True}).verdict == T
    assert run({"not": unclear()}, {}).reason_code == "RULE_UNCLEAR"


def test_exclusions_beat_eligibility() -> None:
    excl = {"any": [cond("flag_b", "is_true"), cond("pension", "gte", 10000, period="monthly")]}
    base = cond("flag_a", "is_true")
    ok = run(base, {"flag_a": True, "flag_b": False, "pension": 9999}, exclusions=excl)
    assert ok.verdict == T
    assert ok.reasons[1].en == "Not excluded by: Flag B: yes (your answer: no)"
    out = run(base, {"flag_a": True, "pension": 10000}, exclusions=excl)
    assert (out.verdict, out.reason_code) == (F, "FAILED_CONDITIONS")
    assert [x.path for x in out.failed_conditions] == ["exclusions.any[1]"]
    assert run(base, {"flag_a": True}, exclusions=excl).missing_facts == ("flag_b", "pension")
    assert run(base, {"flag_a": False}, exclusions=excl).verdict == F
    assert run(base, {"flag_a": True}, exclusions=unclear()).reason_code == "RULE_UNCLEAR"


# --------------------------------------------------------------------------- money
@pytest.mark.parametrize(
    ("fact_id", "period", "limit", "value", "verdict"),
    [
        ("income", "annual", 100000, 100000, T),
        ("income", "annual", 100000, 100001, F),
        ("income", "monthly", 10000, 120000, T),
        ("income", "monthly", 10000, 120001, F),  # 10000.083 a month: exact, not rounded
        ("pension", "annual", 120000, 10000, T),
        ("pension", "annual", 120000, 10001, F),
        ("pension", "monthly", 10000, 10000, T),
        ("assets", "point_in_time", 100000, 100000, T),
    ],
)
def test_money_periods(fact_id: str, period: str, limit: int, value: int, verdict: str) -> None:
    node = cond(fact_id, "lte", limit, period=period)
    assert run(node, {fact_id: value}).verdict == verdict


# --------------------------------------------------------------------------- ages
def test_age_on_birthdays_and_leap_days() -> None:
    born = date(1966, 12, 1)
    assert age_on(born, date(2026, 11, 30)) == 59
    assert age_on(born, date(2026, 12, 1)) == 60
    leap = date(2004, 2, 29)
    assert age_on(leap, date(2026, 2, 28)) == 21
    assert age_on(leap, date(2026, 3, 1)) == 22


def test_possible_ages_cover_the_unknown_birthday() -> None:
    assert possible_ages(60, AS_OF, AS_OF) == (60,)
    assert possible_ages(60, AS_OF, date(2025, 12, 1)) == (59,)
    assert possible_ages(60, AS_OF, date(2026, 1, 1)) == (59, 60)
    assert possible_ages(60, AS_OF, date(2026, 12, 31)) == (60, 61)
    assert possible_ages(60, AS_OF, date(2019, 2, 1)) == (52, 53)


GTE60 = cond("age", "gte", 60)


def test_application_date_uses_the_stated_age() -> None:
    assert run(GTE60, {"age": 60}).verdict == T
    assert run(GTE60, {"age": 59}).verdict == F
    assert run(GTE60, {}).missing_facts == ("age",)


def test_date_of_birth_wins_over_a_stated_age() -> None:
    r = run(GTE60, {"born": "1966-12-01", "age": 40})
    assert r.verdict == T
    assert r.decisive[0].user_value == 60
    assert run(GTE60, {"born": "1966-12-02"}).verdict == F
    # A birth date in the future is a mistake: ignore it.
    assert run(GTE60, {"born": "2030-01-01"}).missing_facts == ("age",)
    assert run(GTE60, {"born": "2030-01-01", "age": 61}).verdict == T


def test_fixed_date_asks_for_birth_date_only_at_the_boundary() -> None:
    fixed = date(2026, 1, 1)
    edge = run(GTE60, {"age": 60}, age_as_of=fixed)  # 59 or 60 on 1 January
    assert (edge.verdict, edge.reason_code) == (U, "MISSING_FACTS")
    assert edge.missing_facts == ("born",)
    assert run(GTE60, {"age": 61}, age_as_of=fixed).verdict == T
    assert run(GTE60, {"age": 59}, age_as_of=fixed).verdict == F
    assert run(GTE60, {"age": 60, "born": "1966-06-01"}, age_as_of=fixed).verdict == F
    assert run(GTE60, {"age": 60, "born": "1966-01-01"}, age_as_of=fixed).verdict == T


# --------------------------------------------------------------------------- results
def test_unverified_rules_never_give_a_verdict() -> None:
    draft = make_rule(cond("flag_a", "is_true"))
    retired = make_rule(cond("flag_a", "is_true"), status="retired", scheme_id="retired-scheme")
    live = make_rule(cond("flag_a", "is_true"), scheme_id="another-scheme", **STAMP)
    rs = make_ruleset(draft, retired, live)
    results = evaluate_all(rs, {"flag_a": True}, as_of=AS_OF)
    assert [r.scheme_id for r in results] == ["another-scheme", "example-scheme", "retired-scheme"]
    assert [r.verdict for r in results] == [T, U, U]
    for r in results[1:]:
        assert r.reason_code == "RULE_UNVERIFIED"
        assert (r.missing_facts, r.decisive, r.failed_conditions, r.trace) == ((), (), (), ())
        assert len(r.reasons) == 1
    assert evaluate_rule(live, rs, {"flag_a": False}, AS_OF).verdict == F


def test_result_shape() -> None:
    r = run(
        {"all": [cond("age", "gte", 60), cond("acres", "lt", 5), unclear("poor")]},
        {"age": 64, "acres": 2.5},
    )
    data = r.as_dict()
    assert json.loads(json.dumps(data)) == data
    assert data["rule_version"] == 3
    assert len(str(data["rules_version"])) == 12
    assert data["decisive"] == [
        {
            "path": "eligibility.all[0]",
            "result": "T",
            "fact": "age",
            "op": "gte",
            "value": 60,
            "user_value": 64,
            "cite": CITE,
        },
        {
            "path": "eligibility.all[1]",
            "result": "T",
            "fact": "acres",
            "op": "lt",
            "value": 5,
            "user_value": 2.5,
            "cite": CITE,
        },
        {
            "path": "eligibility.all[2]",
            "result": "U",
            "unclear": {"en": "poor", "ta": "poor-ta"},
            "cite": CITE,
        },
    ]
    assert data["reasons"] == {
        "en": [
            "Meets: Age is 60 years or more (your answer: 64 years)",
            "Meets: Land is less than 5 acres (your answer: 2.5 acres)",
            "Not clearly defined in the source: poor",
        ],
        "ta": [
            "பொருந்துகிறது: Age-ta 60 ஆண்டுகள் அல்லது அதற்கு மேல் (உங்கள் பதில்: 64 ஆண்டுகள்)",
            "பொருந்துகிறது: Land-ta 5 ஏக்கர் என்பதைவிடக் குறைவு (உங்கள் பதில்: 2.5 ஏக்கர்)",
            "ஆவணத்தில் தெளிவாக இல்லை: poor-ta",
        ],
    }


def test_unclear_without_a_source_has_no_cite() -> None:
    node = {"unclear": {"about": {"en": "x", "ta": "y"}}}
    assert run(node, {}).decisive[0].as_dict()["cite"] is None


def test_json_values() -> None:
    assert json_value(frozenset({"b", "a"})) == ["a", "b"]
    assert json_value(Fraction(5)) == 5
    assert json_value(Fraction(1, 4)) == 0.25
    assert json_value(date(2026, 1, 2)) == "2026-01-02"
    assert json_value(True) is True
    assert json_value(None) is None
