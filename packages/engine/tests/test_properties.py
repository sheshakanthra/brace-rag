"""Hypothesis properties of the engine (docs/04-ELIGIBILITY-ENGINE.md §9)."""

import json
from datetime import date
from typing import Any

from engine_factories import AS_OF, cond, make_rule, make_ruleset, unclear
from hypothesis import given
from hypothesis import strategies as st

from brace_engine.evaluator import SchemeResult, age_on, evaluate_logic

Node = dict[str, Any]
Facts = dict[str, Any]

# Valid values per fact. ``age`` and ``born`` are drawn together (see ``facts``) so that they agree.
VALUES: dict[str, st.SearchStrategy[Any]] = {
    "flag_a": st.booleans(),
    "flag_b": st.booleans(),
    "count": st.integers(0, 100),
    "acres": st.one_of(st.integers(0, 20), st.floats(0, 20, allow_nan=False)),
    "income": st.integers(0, 500_000),
    "pension": st.integers(0, 50_000),
    "colour": st.sampled_from(["red", "green", "blue"]),
    "tags": st.lists(st.sampled_from(["x", "y", "z"]), unique=True),
}
COLOURS = st.lists(st.sampled_from(["red", "green", "blue"]), min_size=1, max_size=3, unique=True)
TAGS = st.lists(st.sampled_from(["x", "y", "z"]), min_size=1, max_size=3, unique=True)
COMPARE = st.sampled_from(["lt", "lte", "gt", "gte", "eq", "ne"])

leaves: st.SearchStrategy[Node] = st.one_of(
    st.builds(
        cond, st.sampled_from(["flag_a", "flag_b"]), st.sampled_from(["is_true", "is_false"])
    ),
    st.builds(cond, st.just("count"), COMPARE, st.integers(0, 100)),
    st.builds(cond, st.just("acres"), COMPARE, st.integers(0, 20)),
    st.builds(cond, st.just("age"), COMPARE, st.integers(0, 120)),
    st.builds(cond, st.just("income"), COMPARE, st.integers(0, 500_000), period=st.just("annual")),
    st.builds(cond, st.just("pension"), COMPARE, st.integers(0, 600_000), period=st.just("annual")),
    st.builds(cond, st.just("colour"), st.sampled_from(["in", "not_in"]), COLOURS),
    st.builds(cond, st.just("tags"), st.sampled_from(["contains_any", "contains_all"]), TAGS),
    st.just(unclear()),
)


def _grow(inner: st.SearchStrategy[Node]) -> st.SearchStrategy[Node]:
    kids = st.lists(inner, min_size=1, max_size=4)
    return st.one_of(
        kids.map(lambda k: {"all": k}),
        kids.map(lambda k: {"any": k}),
        inner.map(lambda n: {"not": n}),
    )


nodes: st.SearchStrategy[Node] = st.recursive(leaves, _grow, max_leaves=12)
age_dates = st.sampled_from(["application_date", date(2026, 1, 1), date(2019, 2, 1)])


@st.composite
def full_facts(draw: st.DrawFn, as_of: date = AS_OF) -> Facts:
    """Every fact answered, with a consistent age and date of birth."""
    out: Facts = {k: draw(v) for k, v in VALUES.items()}
    born = draw(st.dates(date(1910, 1, 1), as_of))
    out |= {"born": born, "age": age_on(born, as_of)}
    return out


@st.composite
def nested_facts(draw: st.DrawFn) -> tuple[Facts, Facts]:
    """(some answers, the same answers plus more)."""
    full = draw(full_facts())
    more = draw(st.sets(st.sampled_from(sorted(full))))
    some = draw(st.sets(st.sampled_from(sorted(more)))) if more else set[str]()
    return {k: full[k] for k in sorted(some)}, {k: full[k] for k in sorted(more)}


def evaluate(
    node: Node, facts: Facts, age_as_of: Any = "application_date", **over: Any
) -> SchemeResult:
    rule = make_rule(node, age_as_of=age_as_of, **over)
    return evaluate_logic(rule, make_ruleset(rule), facts, AS_OF)


def value(node: Node, facts: Facts) -> str:
    return evaluate(node, facts).verdict


OPPOSITE = {"ELIGIBLE": "NOT_ELIGIBLE", "NOT_ELIGIBLE": "ELIGIBLE", "UNKNOWN": "UNKNOWN"}
pairs = nested_facts()


# --------------------------------------------------------------------------- Kleene laws
@given(
    st.lists(nodes, min_size=1, max_size=4).flatmap(
        lambda ns: st.tuples(st.just(ns), st.permutations(ns))
    ),
    pairs,
)
def test_commutativity(ns: tuple[list[Node], list[Node]], facts: tuple[Facts, Facts]) -> None:
    a, b = ns
    assert value({"all": a}, facts[0]) == value({"all": b}, facts[0])
    assert value({"any": a}, facts[0]) == value({"any": b}, facts[0])


@given(nodes, nodes, nodes, pairs)
def test_associativity(a: Node, b: Node, c: Node, facts: tuple[Facts, Facts]) -> None:
    for op in ("all", "any"):
        left = value({op: [{op: [a, b]}, c]}, facts[0])
        assert left == value({op: [a, {op: [b, c]}]}, facts[0]) == value({op: [a, b, c]}, facts[0])


@given(nodes, nodes, pairs)
def test_de_morgan(a: Node, b: Node, facts: tuple[Facts, Facts]) -> None:
    f = facts[0]
    assert value({"not": {"all": [a, b]}}, f) == value({"any": [{"not": a}, {"not": b}]}, f)
    assert value({"not": {"any": [a, b]}}, f) == value({"all": [{"not": a}, {"not": b}]}, f)


@given(nodes, pairs)
def test_identity_annihilator_negation(n: Node, facts: tuple[Facts, Facts]) -> None:
    f = facts[0] | {"flag_c": True}
    true, false = cond("flag_c", "is_true"), cond("flag_c", "is_false")
    assert value({"all": [n, true]}, f) == value(n, f) == value({"any": [n, false]}, f)
    assert value({"all": [n, false]}, f) == "NOT_ELIGIBLE"
    assert value({"any": [n, true]}, f) == "ELIGIBLE"
    assert value({"not": {"not": n}}, f) == value(n, f)
    assert value({"not": n}, f) == OPPOSITE[value(n, f)]


@given(nodes, nodes, pairs)
def test_exclusions_are_and_not(a: Node, b: Node, facts: tuple[Facts, Facts]) -> None:
    f = facts[0]
    assert evaluate(a, f, exclusions=b).verdict == value({"all": [a, {"not": b}]}, f)


# --------------------------------------------------------------------------- guarantees
@given(nodes, nodes, age_dates, pairs)
def test_information_monotonicity(
    n: Node, excl: Node, age_as_of: Any, facts: tuple[Facts, Facts]
) -> None:
    """More answers never change a verdict that was already reached."""
    some, more = facts
    before = evaluate(n, some, age_as_of, exclusions=excl)
    after = evaluate(n, more, age_as_of, exclusions=excl)
    if before.verdict != "UNKNOWN":
        assert after.verdict == before.verdict


@given(nodes, age_dates, pairs, st.randoms(use_true_random=False))
def test_determinism(n: Node, age_as_of: Any, facts: tuple[Facts, Facts], rnd: Any) -> None:
    """Byte-identical results, whatever order the answers arrive in."""
    shuffled = list(facts[1].items())
    rnd.shuffle(shuffled)
    a = json.dumps(evaluate(n, facts[1], age_as_of).as_dict(), ensure_ascii=False)
    b = json.dumps(evaluate(n, dict(shuffled), age_as_of).as_dict(), ensure_ascii=False)
    assert a == b


garbage = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(),
    st.floats(),
    st.text(max_size=8),
    st.lists(st.one_of(st.text(max_size=3), st.integers()), max_size=3),
    st.dates(),
    st.datetimes(),
    st.dictionaries(st.text(max_size=3), st.integers(), max_size=2),
)


@given(
    nodes,
    age_dates,
    st.dictionaries(st.sampled_from([*VALUES, "age", "born", "ghost"]), garbage, max_size=8),
)
def test_no_exceptions_on_any_input(n: Node, age_as_of: Any, facts: Facts) -> None:
    r = evaluate(n, facts, age_as_of)
    assert r.verdict in OPPOSITE
    json.dumps(r.as_dict())


@given(nodes, age_dates, nested_facts(), full_facts())
def test_missing_facts_are_sound(
    n: Node, age_as_of: Any, facts: tuple[Facts, Facts], full: Facts
) -> None:
    """Answering everything we ask for gives a verdict, unless an ``unclear`` node decides. A second
    round is only ever for the date of birth (a stated age at a fixed-date boundary)."""
    known = dict(facts[0])
    # Keep age and birth date consistent with what the person already said.
    if "born" in known or "age" in known:
        source = facts[0]
        born = source.get("born")
        if born is not None:
            full = full | {"born": born, "age": age_on(born, AS_OF)}
        else:
            age = source["age"]
            full = full | {"age": age, "born": date(AS_OF.year - age - 1, 12, 2)}
    r = evaluate(n, known, age_as_of)
    rounds = 0
    while r.missing_facts:
        assert r.reason_code == "MISSING_FACTS"
        assert set(r.missing_facts).isdisjoint(known)
        if rounds:
            assert r.missing_facts == ("born",)
        known |= {k: full[k] for k in r.missing_facts}
        r = evaluate(n, known, age_as_of)
        rounds += 1
        assert rounds <= 2
    assert r.reason_code in (None, "FAILED_CONDITIONS", "RULE_UNCLEAR")
    if r.reason_code == "RULE_UNCLEAR":
        assert any(leaf.about is not None for leaf in r.decisive)


@given(nodes, pairs)
def test_decisive_leaves_explain_the_verdict(n: Node, facts: tuple[Facts, Facts]) -> None:
    r = evaluate(n, facts[0])
    assert len(r.reasons) == len(r.decisive)
    assert set(r.decisive) <= set(r.trace)
    if r.verdict != "UNKNOWN":
        assert r.decisive
        assert all(leaf.about is None for leaf in r.decisive)
        assert r.missing_facts == ()
