"""Deterministic bilingual text for rules and reasons (docs/04-ELIGIBILITY-ENGINE.md §7).

Templates only, never an LLM. The Tamil templates need a native speaker's approval (Phase 04 human
task).
"""

from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import Literal

from brace_engine.facts import Bilingual, Fact, FactsRegistry, FactValue, Period, parse_value
from brace_engine.rules import (
    AllNode,
    AnyNode,
    Cite,
    Cond,
    CondNode,
    Node,
    Op,
    SchemeRule,
    UnclearNode,
    children,
)


def _t(en: str, ta: str) -> Bilingual:
    return Bilingual(en=en, ta=ta)


CONDITION: dict[Op, Bilingual] = {
    "eq": _t("{fact}: {value}", "{fact}: {value}"),
    "ne": _t("{fact}: not {value}", "{fact}: {value} அல்ல"),
    "in": _t("{fact} is one of: {value}", "{fact}: {value} இவற்றில் ஒன்று"),
    "not_in": _t("{fact} is none of: {value}", "{fact}: {value} இவற்றில் எதுவும் இல்லை"),
    "lt": _t("{fact} is less than {value}", "{fact} {value} என்பதைவிடக் குறைவு"),
    "lte": _t("{fact} is {value} or less", "{fact} {value} அல்லது அதற்குக் குறைவு"),
    "gt": _t("{fact} is more than {value}", "{fact} {value} என்பதைவிட அதிகம்"),
    "gte": _t("{fact} is {value} or more", "{fact} {value} அல்லது அதற்கு மேல்"),
    "between": _t("{fact} is from {lo} to {hi}", "{fact} {lo} முதல் {hi} வரை"),
    "is_true": _t("{fact}: yes", "{fact}: ஆம்"),
    "is_false": _t("{fact}: no", "{fact}: இல்லை"),
    "contains_any": _t("{fact} includes any of: {value}", "{fact}: {value} இவற்றில் ஏதேனும் ஒன்று"),
    "contains_all": _t("{fact} includes all of: {value}", "{fact}: {value} இவை அனைத்தும்"),
}
UNCLEAR = _t("Not clearly defined in the source: {about}", "ஆவணத்தில் தெளிவாக இல்லை: {about}")
MET = _t(
    "Meets: {cond} (your answer: {user})",
    "பொருந்துகிறது: {cond} (உங்கள் பதில்: {user})",
)
NOT_MET = _t(
    "Does not meet: {cond} (your answer: {user})",
    "பொருந்தவில்லை: {cond} (உங்கள் பதில்: {user})",
)
CLEARED = _t(
    "Not excluded by: {cond} (your answer: {user})",
    "இந்த விலக்கு உங்களுக்குப் பொருந்தாது: {cond} (உங்கள் பதில்: {user})",
)
EXCLUDED = _t(
    "Excluded by: {cond} (your answer: {user})",
    "இந்த விலக்கு உங்களுக்குப் பொருந்துகிறது: {cond} (உங்கள் பதில்: {user})",
)
UNVERIFIED = _t(
    "A reviewer has not checked this scheme's rule yet, so we cannot say whether you qualify.",
    "இத்திட்டத்தின் விதி இன்னும் சரிபார்க்கப்படவில்லை. எனவே நீங்கள் தகுதி பெறுவீர்களா என்று சொல்ல இயலாது.",
)
NONE = _t("none", "எதுவும் இல்லை")
YES_NO = {True: _t("yes", "ஆம்"), False: _t("no", "இல்லை")}
UNITS: dict[str, Bilingual] = {
    "years": _t(" years", " ஆண்டுகள்"),
    "percent": _t("%", "%"),
    "acres": _t(" acres", " ஏக்கர்"),
    "kWh": _t(" units", " யூனிட்"),
}
PERIODS: dict[Period, Bilingual] = {
    "annual": _t("{amount} a year", "ஆண்டுக்கு {amount}"),
    "monthly": _t("{amount} a month", "மாதம் {amount}"),
    "point_in_time": _t("{amount}", "{amount}"),
}
NodeKind = Literal["all", "any", "not", "cond", "unclear"]
GROUPS: dict[NodeKind, Bilingual] = {
    "all": _t("All of these:", "இவை அனைத்தும் பொருந்த வேண்டும்:"),
    "any": _t("At least one of these:", "இவற்றில் ஏதேனும் ஒன்று பொருந்த வேண்டும்:"),
    "not": _t("This must not apply:", "இது பொருந்தக் கூடாது:"),
}


def _fill(template: Bilingual, **values: Bilingual) -> Bilingual:
    return Bilingual(
        en=template.en.format(**{k: v.en for k, v in values.items()}),
        ta=template.ta.format(**{k: v.ta for k, v in values.items()}),
    )


def _same(text: str) -> Bilingual:
    return Bilingual(en=text, ta=text)


def _join(items: list[Bilingual]) -> Bilingual:
    if not items:
        return NONE
    return Bilingual(en=", ".join(i.en for i in items), ta=", ".join(i.ta for i in items))


def group_digits(n: int) -> str:
    """Indian digit grouping: 1234567 -> 12,34,567."""
    sign, digits = ("-" if n < 0 else ""), str(abs(n))
    head, parts = digits[:-3], [digits[-3:]]
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return sign + ",".join(parts)


def format_number(value: int | Fraction) -> str:
    """A number with Indian grouping and at most two decimals."""
    hundredths = round(abs(value) * 100)
    sign = "-" if value < 0 and hundredths else ""
    decimals = f"{hundredths % 100:02d}".rstrip("0")
    return sign + group_digits(hundredths // 100) + (f".{decimals}" if decimals else "")


def format_value(fact: Fact, value: FactValue, period: Period | None = None) -> Bilingual:
    """A fact value as readable text: labels for enums, ₹ and grouping for money, units."""
    if isinstance(value, bool):
        return YES_NO[value]
    if isinstance(value, date):
        return _same(f"{value.day:02d}-{value.month:02d}-{value.year}")
    if isinstance(value, str):
        return (fact.labels or {})[value]
    if isinstance(value, frozenset):
        return _join([(fact.labels or {})[v] for v in fact.values or () if v in value])
    number = format_number(value)
    if fact.type == "money_inr":
        return _fill(PERIODS[period or fact.period or "point_in_time"], amount=_same(f"₹{number}"))
    unit = UNITS.get(fact.unit or "")
    return _same(number) if unit is None else _t(number + unit.en, number + unit.ta)


def condition_text(cond: Cond, registry: FactsRegistry) -> Bilingual:
    """One condition as a readable phrase in both languages."""
    fact = registry.facts[cond.fact]
    template = CONDITION[cond.op]
    if cond.value is None:
        return _fill(template, fact=fact.label)
    raw = cond.value if isinstance(cond.value, tuple) else (cond.value,)
    if fact.type == "enum_set":
        values = [format_value(fact, str(v)) for v in raw]
    else:
        values = [format_value(fact, parse_value(fact, v), cond.period) for v in raw]
    if cond.op == "between":
        return _fill(template, fact=fact.label, lo=values[0], hi=values[1])
    return _fill(template, fact=fact.label, value=_join(values))


def reason_text(
    cond: Cond | None,
    about: Bilingual | None,
    registry: FactsRegistry,
    *,
    user_value: FactValue | None,
    satisfied: bool,
    negated: bool,
) -> Bilingual:
    """Why one decisive leaf counts for or against the applicant (or stays open)."""
    if cond is None or user_value is None:
        return _fill(UNCLEAR, about=about or NONE)
    good, bad = (CLEARED, EXCLUDED) if negated else (MET, NOT_MET)
    user = format_value(registry.facts[cond.fact], user_value)
    return _fill(good if satisfied else bad, cond=condition_text(cond, registry), user=user)


@dataclass(frozen=True, slots=True)
class RenderedNode:
    """A readable rule node. Groups have children; leaves have a citation."""

    kind: NodeKind
    path: str
    text: Bilingual
    cite: Cite | None = None
    children: tuple["RenderedNode", ...] = ()


@dataclass(frozen=True, slots=True)
class RenderedRule:
    """A readable rule."""

    eligibility: RenderedNode
    exclusions: RenderedNode | None


def _render(node: Node, path: str, registry: FactsRegistry) -> RenderedNode:
    if isinstance(node, CondNode):
        return RenderedNode("cond", path, condition_text(node.cond, registry), node.cite)
    if isinstance(node, UnclearNode):
        text = _fill(UNCLEAR, about=node.unclear.about)
        return RenderedNode("unclear", path, text, node.unclear.cite)
    kind: NodeKind = (
        "all" if isinstance(node, AllNode) else "any" if isinstance(node, AnyNode) else "not"
    )
    kids = tuple(_render(child, path + suffix, registry) for suffix, child in children(node))
    return RenderedNode(kind, path, GROUPS[kind], None, kids)


def render_rule(rule: SchemeRule, registry: FactsRegistry) -> RenderedRule:
    """The whole rule as readable bilingual text."""
    excl = rule.exclusions
    return RenderedRule(
        eligibility=_render(rule.eligibility, "eligibility", registry),
        exclusions=None if excl is None else _render(excl, "exclusions", registry),
    )
