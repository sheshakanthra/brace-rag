"""A small invented facts registry and rule builders. Nothing here describes a real scheme."""

from datetime import date
from typing import Any

from brace_engine.evaluator import SchemeResult, evaluate_logic
from brace_engine.facts import FactsRegistry, parse_facts
from brace_engine.rules import SchemeRule
from brace_engine.ruleset import RuleSet, build_ruleset, parse_rule

AS_OF = date(2026, 12, 1)
CITE: dict[str, Any] = {"doc_id": "example-doc", "page": 2, "quote": "an invented sentence"}


def fact(type_: str, label: str = "Fact", **over: Any) -> dict[str, Any]:
    """One fact definition."""
    base: dict[str, Any] = {
        "type": type_,
        "label": {"en": label, "ta": f"{label}-ta"},
        "ask": {"en": f"{label}?", "ta": f"{label}-ta?"},
        "why": {"en": "Needed", "ta": "தேவை"},
        "sensitivity": "low",
    }
    return base | over


def labels(*values: str) -> dict[str, Any]:
    """``values`` and ``labels`` for an enum fact."""
    return {
        "values": list(values),
        "labels": {v: {"en": v.title(), "ta": f"{v}-ta"} for v in values},
    }


FACTS: dict[str, Any] = {
    "flag_a": fact("boolean", "Flag A"),
    "flag_b": fact("boolean", "Flag B", sensitivity="high"),
    "flag_c": fact("boolean", "Flag C", sensitivity="medium"),
    "count": fact("integer", "Count", min=0, max=100),
    "acres": fact("decimal", "Land", min=0, unit="acres"),
    "income": fact("money_inr", "Income", min=0, period="annual"),
    "pension": fact("money_inr", "Pension", min=0, period="monthly"),
    "assets": fact("money_inr", "Assets", min=0, period="point_in_time"),
    "colour": fact("enum", "Colour", **labels("red", "green", "blue")),
    "tags": fact("enum_set", "Tags", **labels("x", "y", "z")),
    "born": fact("date", "Date of birth"),
    "age": fact("integer", "Age", min=0, max=120, unit="years", derive_from="born"),
    "start": fact("date", "Start date"),
}


def registry() -> FactsRegistry:
    """The invented facts registry."""
    return parse_facts({"version": 1, "facts": FACTS})


def cond(fact_id: str, op: str, value: Any = None, **over: Any) -> dict[str, Any]:
    """A cited condition node."""
    body = {"fact": fact_id, "op": op} | ({} if value is None else {"value": value}) | over
    return {"cond": body, "cite": CITE}


def unclear(about: str = "an undefined word") -> dict[str, Any]:
    """An ``unclear`` node."""
    return {"unclear": {"about": {"en": about, "ta": f"{about}-ta"}, "cite": CITE}}


def rule_data(eligibility: dict[str, Any], **over: Any) -> dict[str, Any]:
    """Rule file data: a draft unless ``over`` says otherwise."""
    base: dict[str, Any] = {
        "scheme_id": "example-scheme",
        "version": 3,
        "status": "draft",
        "eligibility": eligibility,
    }
    return base | over


# Test-only stamp on invented rules, so the verdict gate can be exercised in both directions.
STAMP: dict[str, Any] = {
    "status": "verified",
    "verified_by": "test fixture",
    "verified_on": date(2026, 1, 1),
}


def make_rule(eligibility: dict[str, Any], **over: Any) -> SchemeRule:
    """A parsed rule."""
    return parse_rule(rule_data(eligibility, **over))


def make_ruleset(*rules: SchemeRule) -> RuleSet:
    """Rules over the invented registry."""
    return build_ruleset(registry(), rules)


def run(
    eligibility: dict[str, Any], facts: dict[str, Any], as_of: date = AS_OF, **over: Any
) -> SchemeResult:
    """Evaluate one rule's logic."""
    rule = make_rule(eligibility, **over)
    return evaluate_logic(rule, make_ruleset(rule), facts, as_of)
