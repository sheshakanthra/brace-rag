"""A validated, immutable set of rules plus its facts registry. Pure: callers read the files."""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from brace_engine.facts import Fact, FactsRegistry, FactValueError, parse_value
from brace_engine.rules import Cond, CondNode, Op, SchemeRule

_ORDERED = frozenset({"integer", "decimal", "money_inr", "date"})
OP_TYPES: dict[Op, frozenset[str]] = {
    "eq": _ORDERED | {"boolean", "enum"},
    "ne": _ORDERED | {"boolean", "enum"},
    "in": frozenset({"enum", "integer"}),
    "not_in": frozenset({"enum", "integer"}),
    "lt": _ORDERED,
    "lte": _ORDERED,
    "gt": _ORDERED,
    "gte": _ORDERED,
    "between": _ORDERED,
    "is_true": frozenset({"boolean"}),
    "is_false": frozenset({"boolean"}),
    "contains_any": frozenset({"enum_set"}),
    "contains_all": frozenset({"enum_set"}),
}
NO_VALUE_OPS: frozenset[Op] = frozenset({"is_true", "is_false"})
LIST_OPS: frozenset[Op] = frozenset({"in", "not_in", "contains_any", "contains_all", "between"})


class RuleSchemaError(ValueError):
    """A rule file is invalid. Raised at load time only, never while evaluating."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True, slots=True)
class RuleSet:
    """Rules sorted by scheme id. ``version`` is a content hash of facts and rules."""

    facts: FactsRegistry
    rules: tuple[SchemeRule, ...]
    version: str

    def get(self, scheme_id: str) -> SchemeRule | None:
        """The rule for ``scheme_id``, if there is one."""
        return next((r for r in self.rules if r.scheme_id == scheme_id), None)


def _check_domain(fact: Fact, value: object) -> list[str]:
    try:
        parse_value(fact, [value] if fact.type == "enum_set" else value)
    except FactValueError as exc:
        return [f"value {value!r}: {exc.message}"]
    return []


def _check_period(cond: Cond, fact: Fact) -> list[str]:
    if fact.type != "money_inr":
        return ["`period` is only allowed on money facts"] if cond.period else []
    if cond.period is None:
        return ["money conditions must declare `period`"]
    if (cond.period == "point_in_time") != (fact.period == "point_in_time"):
        return [f"cannot compare a {fact.period} fact with a {cond.period} value"]
    return []


def _check_value(cond: Cond, fact: Fact) -> list[str]:
    if cond.op in NO_VALUE_OPS:
        return [f"op {cond.op!r} takes no value"] if cond.value is not None else []
    if cond.value is None:
        return [f"op {cond.op!r} needs a value"]
    if (cond.op in LIST_OPS) != isinstance(cond.value, tuple):
        return [f"op {cond.op!r} needs {'a list' if cond.op in LIST_OPS else 'a single value'}"]
    values = cond.value if isinstance(cond.value, tuple) else (cond.value,)
    problems = [p for v in values for p in _check_domain(fact, v)]
    if not values:
        problems.append("the list is empty")
    if cond.op == "between" and not problems:
        bounds: list[Any] = [parse_value(fact, v) for v in values]
        if len(bounds) != 2 or bounds[0] > bounds[1]:
            problems.append("between needs [low, high] with low <= high")
    return problems


def check_cond(cond: Cond, facts: FactsRegistry) -> list[str]:
    """Static problems in one condition: unknown fact, op/type mismatch, value outside the
    domain, missing or incompatible money period."""
    fact = facts.facts.get(cond.fact)
    if fact is None:
        return [f"unknown fact {cond.fact!r}"]
    if fact.type not in OP_TYPES[cond.op]:
        return [f"op {cond.op!r} does not apply to a {fact.type} fact"]
    return _check_period(cond, fact) + _check_value(cond, fact)


def check_rule(rule: SchemeRule, facts: FactsRegistry) -> list[str]:
    """Every static problem in a rule, each prefixed with the node path."""
    return [
        f"{path}: {problem}"
        for path, leaf in rule.leaves()
        if isinstance(leaf, CondNode)
        for problem in check_cond(leaf.cond, facts)
    ]


def rules_version(facts: FactsRegistry, rules: Iterable[SchemeRule]) -> str:
    """12-hex content hash: same facts and rules, same version, whatever the file order."""
    data = {
        "facts": facts.model_dump(mode="json"),
        "rules": [
            r.model_dump(mode="json", by_alias=True)
            for r in sorted(rules, key=lambda r: r.scheme_id)
        ],
    }
    blob = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def parse_rule(data: object) -> SchemeRule:
    """Validate one already-parsed rule file (raises :class:`RuleSchemaError`)."""
    try:
        return SchemeRule.model_validate(data)
    except ValidationError as exc:
        raise RuleSchemaError(
            [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()]
        ) from exc


def build_ruleset(facts: FactsRegistry, rules: Iterable[SchemeRule]) -> RuleSet:
    """Check every rule against the facts registry (raises :class:`RuleSchemaError`)."""
    ordered = tuple(sorted(rules, key=lambda r: r.scheme_id))
    ids = [r.scheme_id for r in ordered]
    problems = [f"duplicate rule for {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for rule in ordered:
        problems += [f"{rule.scheme_id}: {p}" for p in check_rule(rule, facts)]
    if problems:
        raise RuleSchemaError(problems)
    return RuleSet(facts, ordered, rules_version(facts, ordered))
