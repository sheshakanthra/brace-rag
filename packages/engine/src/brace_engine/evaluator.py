"""Deterministic three-valued rule evaluation (docs/04-ELIGIBILITY-ENGINE.md §4).

Pure: no I/O, no clock, no randomness. ``as_of`` is passed in. Nothing here raises on user data: an
invalid or missing fact is simply absent, and an absent fact makes its condition UNKNOWN.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import Any, Literal

from brace_engine.facts import (
    Bilingual,
    Fact,
    FactsRegistry,
    FactValue,
    FactValueError,
    Period,
    parse_value,
)
from brace_engine.logic import Tri, all3, any3, not3, tri
from brace_engine.render import UNVERIFIED, reason_text
from brace_engine.rules import (
    AllNode,
    AnyNode,
    Cite,
    Cond,
    CondNode,
    Node,
    NotNode,
    Op,
    SchemeRule,
    children,
)
from brace_engine.ruleset import RuleSet

Verdict = Literal["ELIGIBLE", "NOT_ELIGIBLE", "UNKNOWN"]
ReasonCode = Literal["RULE_UNVERIFIED", "FAILED_CONDITIONS", "MISSING_FACTS", "RULE_UNCLEAR"]

_OPS: dict[Op, Callable[[Any, Any], bool]] = {
    "eq": lambda have, want: have == want,
    "ne": lambda have, want: have != want,
    "in": lambda have, want: have in want,
    "not_in": lambda have, want: have not in want,
    "lt": lambda have, want: have < want,
    "lte": lambda have, want: have <= want,
    "gt": lambda have, want: have > want,
    "gte": lambda have, want: have >= want,
    "between": lambda have, want: want[0] <= have <= want[1],
    "is_true": lambda have, _: have is True,
    "is_false": lambda have, _: have is False,
    "contains_any": lambda have, want: not have.isdisjoint(want),
    "contains_all": lambda have, want: have.issuperset(want),
}


@dataclass(frozen=True, slots=True)
class Leaf:
    """One evaluated ``cond`` or ``unclear`` node. ``negated``: it sits under a ``not`` or under
    ``exclusions``, so TRUE counts against the applicant."""

    path: str
    result: Tri
    negated: bool
    cite: Cite | None
    cond: Cond | None = None
    about: Bilingual | None = None
    user_value: FactValue | None = None

    @property
    def satisfied(self) -> bool:
        """True when this leaf speaks for the applicant."""
        return self.result is (Tri.F if self.negated else Tri.T)

    def as_dict(self) -> dict[str, object]:
        """JSON-ready form (docs/04 §5)."""
        out: dict[str, object] = {"path": self.path, "result": self.result.value}
        if self.cond is not None:
            out |= self.cond.model_dump(mode="json", exclude_none=True)
            out["user_value"] = json_value(self.user_value)
        if self.about is not None:
            out["unclear"] = self.about.model_dump()
        out["cite"] = None if self.cite is None else self.cite.model_dump()
        return out


@dataclass(frozen=True, slots=True)
class SchemeResult:
    """The engine's answer for one scheme. ``reasons`` run parallel to ``decisive``, except for an
    unverified rule, which has one reason and no decisive leaves."""

    scheme_id: str
    verdict: Verdict
    reason_code: ReasonCode | None
    missing_facts: tuple[str, ...]
    failed_conditions: tuple[Leaf, ...]
    decisive: tuple[Leaf, ...]
    reasons: tuple[Bilingual, ...]
    trace: tuple[Leaf, ...]
    rule_version: int
    rules_version: str

    def as_dict(self) -> dict[str, object]:
        """JSON-ready form (docs/04 §5)."""
        return {
            "scheme_id": self.scheme_id,
            "verdict": self.verdict,
            "reason_code": self.reason_code,
            "missing_facts": list(self.missing_facts),
            "failed_conditions": [leaf.as_dict() for leaf in self.failed_conditions],
            "decisive": [leaf.as_dict() for leaf in self.decisive],
            "reasons": {
                "en": [r.en for r in self.reasons],
                "ta": [r.ta for r in self.reasons],
            },
            "trace": [leaf.as_dict() for leaf in self.trace],
            "rule_version": self.rule_version,
            "rules_version": self.rules_version,
        }


@dataclass(frozen=True, slots=True)
class _Outcome:
    value: Tri
    decisive: tuple[Leaf, ...]
    missing: tuple[str, ...]
    trace: tuple[Leaf, ...]


@dataclass(frozen=True, slots=True)
class _Context:
    registry: FactsRegistry
    facts: Mapping[str, object]
    as_of: date
    age_date: date


def json_value(value: FactValue | None) -> object:
    """A fact value as plain JSON data."""
    if isinstance(value, frozenset):
        return sorted(value)
    if isinstance(value, Fraction):
        return value.numerator if value.denominator == 1 else float(value)
    return value.isoformat() if isinstance(value, date) else value


def age_on(born: date, when: date) -> int:
    """Completed years between ``born`` and ``when``."""
    return when.year - born.year - ((when.month, when.day) < (born.month, born.day))


def possible_ages(age_now: int, as_of: date, when: date) -> tuple[int, ...]:
    """Ages that someone aged ``age_now`` on ``as_of`` can have on ``when``.

    One value when both dates fall on the same calendar day, otherwise two, because the birthday is
    unknown (ADR-026).
    """
    base = age_now + when.year - as_of.year
    now_day, then_day = (as_of.month, as_of.day), (when.month, when.day)
    if then_day == now_day:
        return (base,)
    return (base - 1, base) if then_day < now_day else (base, base + 1)


def _known(ctx: _Context, fact_id: str) -> FactValue | None:
    """The typed value, or None when the fact is absent or invalid."""
    raw = ctx.facts.get(fact_id)
    if raw is None:
        return None
    try:
        return parse_value(ctx.registry.facts[fact_id], raw)
    except FactValueError:
        return None


def _values(ctx: _Context, fact_id: str) -> tuple[FactValue, ...]:
    """Every value the fact may have: none (absent), one, or two (an age on another date)."""
    source = ctx.registry.facts[fact_id].derive_from
    if source is not None:
        born = _known(ctx, source)
        if isinstance(born, date) and born <= ctx.as_of:
            return (age_on(born, ctx.age_date),)
    stated = _known(ctx, fact_id)
    if source is not None and isinstance(stated, int):
        return possible_ages(stated, ctx.as_of, ctx.age_date)
    return () if stated is None else (stated,)


def _in_period(value: FactValue, have: Period | None, want: Period | None) -> FactValue:
    """Convert a money amount between annual and monthly, exactly."""
    if have == want or not isinstance(value, int):
        return value
    return Fraction(value, 12) if want == "monthly" else value * 12


def _operand(fact: Fact, cond: Cond) -> object:
    """The rule's typed value. Rule files are validated at load, so this cannot fail."""
    if cond.value is None:
        return None
    if isinstance(cond.value, tuple) and fact.type != "enum_set":
        return tuple(parse_value(fact, v) for v in cond.value)
    return parse_value(fact, cond.value)


def _eval_cond(node: CondNode, path: str, negated: bool, ctx: _Context) -> _Outcome:
    cond = node.cond
    fact = ctx.registry.facts[cond.fact]
    values = _values(ctx, cond.fact)
    want = _operand(fact, cond)
    results = {_OPS[cond.op](_in_period(v, fact.period, cond.period), want) for v in values}
    if len(results) == 1:
        leaf = Leaf(path, tri(results.pop()), negated, node.cite, cond=cond, user_value=values[0])
        return _Outcome(leaf.result, (leaf,), (), (leaf,))
    # Absent: ask for the fact. Two ages that disagree: only the date of birth settles it.
    missing = fact.derive_from if values and fact.derive_from else cond.fact
    leaf = Leaf(path, Tri.U, negated, node.cite, cond=cond)
    return _Outcome(Tri.U, (), (missing,), (leaf,))


def _merge(parts: list[_Outcome], value: Tri, deciding: tuple[Tri, ...]) -> _Outcome:
    """Combine children: decisive leaves from children whose value is in ``deciding``; missing
    facts only while the node itself is undecided."""
    missing = [m for p in parts for m in p.missing] if value is Tri.U else []
    return _Outcome(
        value,
        tuple(leaf for p in parts if p.value in deciding for leaf in p.decisive),
        tuple(dict.fromkeys(missing)),
        tuple(leaf for p in parts for leaf in p.trace),
    )


_ALL_DECIDING = {Tri.T: (Tri.T,), Tri.F: (Tri.F,), Tri.U: (Tri.T, Tri.U)}
_ANY_DECIDING = {Tri.T: (Tri.T,), Tri.F: (Tri.F,), Tri.U: (Tri.U,)}


def _eval(node: Node, path: str, negated: bool, ctx: _Context) -> _Outcome:
    if isinstance(node, CondNode):
        return _eval_cond(node, path, negated, ctx)
    if isinstance(node, NotNode):
        return _negate(_eval(node.not_, f"{path}.not", not negated, ctx))
    if isinstance(node, AllNode | AnyNode):
        # No short-circuit: every child is evaluated so the trace is complete.
        parts = [_eval(child, path + suffix, negated, ctx) for suffix, child in children(node)]
        if isinstance(node, AllNode):
            value = all3(p.value for p in parts)
            return _merge(parts, value, _ALL_DECIDING[value])
        value = any3(p.value for p in parts)
        return _merge(parts, value, _ANY_DECIDING[value])
    leaf = Leaf(path, Tri.U, negated, node.unclear.cite, about=node.unclear.about)
    return _Outcome(Tri.U, (leaf,), (), (leaf,))


def _negate(inner: _Outcome) -> _Outcome:
    return _Outcome(not3(inner.value), inner.decisive, inner.missing, inner.trace)


def _scheme_outcome(rule: SchemeRule, ctx: _Context) -> _Outcome:
    """``eligibility AND NOT(exclusions)``."""
    parts = [_eval(rule.eligibility, "eligibility", False, ctx)]
    if rule.exclusions is not None:
        parts.append(_negate(_eval(rule.exclusions, "exclusions", True, ctx)))
    value = all3(p.value for p in parts)
    return _merge(parts, value, _ALL_DECIDING[value])


def _verdict(outcome: _Outcome) -> tuple[Verdict, ReasonCode | None]:
    if outcome.value is Tri.T:
        return "ELIGIBLE", None
    if outcome.value is Tri.F:
        return "NOT_ELIGIBLE", "FAILED_CONDITIONS"
    return "UNKNOWN", "MISSING_FACTS" if outcome.missing else "RULE_UNCLEAR"


def _reason(leaf: Leaf, registry: FactsRegistry) -> Bilingual:
    return reason_text(
        leaf.cond,
        leaf.about,
        registry,
        user_value=leaf.user_value,
        satisfied=leaf.satisfied,
        negated=leaf.negated,
    )


def evaluate_logic(
    rule: SchemeRule, ruleset: RuleSet, facts: Mapping[str, object], as_of: date
) -> SchemeResult:
    """Evaluate the rule's logic **ignoring its review status**.

    For scenario tests, the review tool and benchmarks only. Anything shown to a user goes through
    :func:`evaluate_rule` or :func:`evaluate_all`, which withhold verdicts from unverified rules.
    """
    age_date = as_of if rule.age_as_of == "application_date" else rule.age_as_of
    outcome = _scheme_outcome(rule, _Context(ruleset.facts, facts, as_of, age_date))
    verdict, code = _verdict(outcome)
    return SchemeResult(
        scheme_id=rule.scheme_id,
        verdict=verdict,
        reason_code=code,
        missing_facts=outcome.missing,
        failed_conditions=outcome.decisive if verdict == "NOT_ELIGIBLE" else (),
        decisive=outcome.decisive,
        reasons=tuple(_reason(leaf, ruleset.facts) for leaf in outcome.decisive),
        trace=outcome.trace,
        rule_version=rule.version,
        rules_version=ruleset.version,
    )


def evaluate_rule(
    rule: SchemeRule, ruleset: RuleSet, facts: Mapping[str, object], as_of: date
) -> SchemeResult:
    """The result a user may see: UNKNOWN / RULE_UNVERIFIED unless a human verified the rule."""
    if rule.status == "verified":
        return evaluate_logic(rule, ruleset, facts, as_of)
    return SchemeResult(
        scheme_id=rule.scheme_id,
        verdict="UNKNOWN",
        reason_code="RULE_UNVERIFIED",
        missing_facts=(),
        failed_conditions=(),
        decisive=(),
        reasons=(UNVERIFIED,),
        trace=(),
        rule_version=rule.version,
        rules_version=ruleset.version,
    )


def evaluate_all(
    ruleset: RuleSet, facts: Mapping[str, object], *, as_of: date
) -> tuple[SchemeResult, ...]:
    """Evaluate every rule, in scheme-id order."""
    return tuple(evaluate_rule(rule, ruleset, facts, as_of) for rule in ruleset.rules)
