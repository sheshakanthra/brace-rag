"""Facts registry: typed questions about the user (docs/04-ELIGIBILITY-ENGINE.md §2).

Pure models, no I/O: callers parse ``rules/facts.yaml`` and pass the data to :func:`parse_facts`.
Every fact carries ``needs_review: true`` until a Tamil speaker checks its ``ta`` strings.

:func:`parse_value` turns one raw answer into a typed value. :func:`validate_facts` checks a whole
answer set at the API boundary; the evaluator itself treats an invalid value as absent.
"""

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from fractions import Fraction
from typing import Literal, Self, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

FactType = Literal["boolean", "integer", "decimal", "money_inr", "date", "enum", "enum_set"]
Sensitivity = Literal["low", "medium", "high"]
# annual / monthly for income-like flows; point_in_time for a value held at one moment, such as
# fixed assets (ADR-017). Never compare across periods without an explicit conversion.
Period = Literal["annual", "monthly", "point_in_time"]

FACT_KEY = re.compile(r"^[a-z][a-z0-9_]*$")
KEBAB_ID = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
ENUM_TYPES: frozenset[str] = frozenset({"enum", "enum_set"})
NUMERIC_TYPES: frozenset[str] = frozenset({"integer", "decimal", "money_inr"})


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Bilingual(_Strict):
    """User-facing text in both languages (bilingual parity is mandatory)."""

    en: str = Field(min_length=1)
    ta: str = Field(min_length=1)


class FactUse(_Strict):
    """Where a scheme's eligibility text uses this fact (1-based PDF page)."""

    scheme_id: str = Field(pattern=KEBAB_ID)
    doc_id: str = Field(pattern=KEBAB_ID)
    page: int = Field(ge=1)


class Fact(_Strict):
    """One typed fact the wizard can ask about."""

    type: FactType
    label: Bilingual = Field(description="Short noun phrase used in rendered rules and reasons")
    ask: Bilingual
    why: Bilingual = Field(description="Why we ask, shown next to the question")
    sensitivity: Sensitivity
    min: float | None = None
    max: float | None = None
    unit: str | None = None
    period: Period | None = None
    values: tuple[str, ...] | None = None
    labels: dict[str, Bilingual] | None = None
    derive_from: str | None = None
    needs_review: bool = True
    used_by: tuple[FactUse, ...] = ()
    notes: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.type in ENUM_TYPES:
            if not self.values:
                raise ValueError(f"{self.type} facts need a non-empty `values` list")
            if len(set(self.values)) != len(self.values):
                raise ValueError("duplicate enum values")
            if self.labels is None or set(self.labels) != set(self.values):
                raise ValueError("`labels` must have exactly one bilingual label per value")
        elif self.values is not None or self.labels is not None:
            raise ValueError("`values` / `labels` are only allowed on enum and enum_set facts")
        if (self.min is not None or self.max is not None) and self.type not in NUMERIC_TYPES:
            raise ValueError("`min` / `max` are only allowed on numeric facts")
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError("`min` must not exceed `max`")
        if self.type == "money_inr" and self.period is None:
            raise ValueError(
                "money_inr facts must declare a `period` (annual, monthly or point_in_time)"
            )
        if self.period is not None and self.type != "money_inr":
            raise ValueError("`period` is only allowed on money_inr facts")
        return self


class FactsRegistry(_Strict):
    """Schema of ``rules/facts.yaml``."""

    version: int = Field(ge=1)
    facts: dict[str, Fact]

    @model_validator(mode="after")
    def _keys_and_links(self) -> Self:
        for key, fact in self.facts.items():
            if not FACT_KEY.match(key):
                raise ValueError(f"fact key {key!r} must be snake_case")
            if fact.derive_from is None:
                continue
            if fact.derive_from == key:
                raise ValueError(f"{key}: derive_from cannot point to itself")
            source = self.facts.get(fact.derive_from)
            if source is None:
                raise ValueError(f"{key}: derive_from {fact.derive_from!r} is not a known fact")
            if fact.type != "integer" or source.type != "date":
                raise ValueError(f"{key}: derive_from is for an age (integer) from a date")
        return self

    def scheme_ids(self) -> set[str]:
        """Every scheme id that some fact's ``used_by`` cites."""
        return {u.scheme_id for f in self.facts.values() for u in f.used_by}


def parse_facts(data: object) -> FactsRegistry:
    """Validate already-parsed ``rules/facts.yaml`` data (raises ``pydantic.ValidationError``)."""
    return FactsRegistry.model_validate(data)


# --------------------------------------------------------------------------- values
# Integers and money are int, decimals are Fraction (exact), enum_set is a frozenset.
FactValue = bool | int | Fraction | date | str | frozenset[str]
FactErrorCode = Literal["unknown_fact", "wrong_type", "out_of_domain"]

# Anything larger is a typing mistake; it also keeps Python's int-to-text limit out of reach.
MAX_ABS_NUMBER = 10**15


class FactValueError(ValueError):
    """A raw value does not fit its fact. Messages never contain the value (it is personal data)."""

    def __init__(self, code: FactErrorCode, message: str) -> None:
        super().__init__(message)
        self.code: FactErrorCode = code
        self.message = message


@dataclass(frozen=True, slots=True)
class FactIssue:
    """One problem in a submitted answer set."""

    fact_id: str
    code: FactErrorCode
    message: str


def _whole(raw: object) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise FactValueError("wrong_type", "expected a whole number")
    return raw


def _decimal(raw: object) -> Fraction:
    if isinstance(raw, bool) or not isinstance(raw, int | float | Fraction):
        raise FactValueError("wrong_type", "expected a number")
    if isinstance(raw, float) and not math.isfinite(raw):
        raise FactValueError("wrong_type", "expected a finite number")
    return Fraction(str(raw)) if isinstance(raw, float) else Fraction(raw)


def _in_range(fact: Fact, value: int | Fraction) -> int | Fraction:
    if abs(value) > MAX_ABS_NUMBER:
        raise FactValueError("out_of_domain", "the number is too large")
    if fact.min is not None and value < fact.min:
        raise FactValueError("out_of_domain", f"must be at least {fact.min:g}")
    if fact.max is not None and value > fact.max:
        raise FactValueError("out_of_domain", f"must be at most {fact.max:g}")
    return value


def _date(raw: object) -> date:
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw
    if isinstance(raw, str):
        try:
            return date.fromisoformat(raw)
        except ValueError:
            pass
    raise FactValueError("wrong_type", "expected a date (YYYY-MM-DD)")


def _enum(fact: Fact, raw: object) -> str:
    if not isinstance(raw, str):
        raise FactValueError("wrong_type", "expected one of the listed values")
    if raw not in (fact.values or ()):
        raise FactValueError("out_of_domain", "not one of the listed values")
    return raw


def parse_value(fact: Fact, raw: object) -> FactValue:
    """The typed value of ``raw`` for ``fact``. Raises :class:`FactValueError` if it does not fit.

    Strict on purpose: no ``"60"`` for 60, no ``1`` for true. Guessing at input is how a wrong
    verdict starts.
    """
    if fact.type == "boolean":
        if not isinstance(raw, bool):
            raise FactValueError("wrong_type", "expected true or false")
        return raw
    if fact.type == "date":
        return _date(raw)
    if fact.type == "enum":
        return _enum(fact, raw)
    if fact.type == "enum_set":
        if not isinstance(raw, list | tuple | set | frozenset):
            raise FactValueError("wrong_type", "expected a list of the listed values")
        return frozenset(_enum(fact, item) for item in cast("list[object]", raw))
    return _in_range(fact, _decimal(raw) if fact.type == "decimal" else _whole(raw))


def validate_facts(
    registry: FactsRegistry, raw: Mapping[str, object]
) -> tuple[dict[str, FactValue], list[FactIssue]]:
    """Typed facts plus every problem found. ``None`` means "not answered" and is dropped."""
    values: dict[str, FactValue] = {}
    issues: list[FactIssue] = []
    for key, value in raw.items():
        fact = registry.facts.get(key)
        if fact is None:
            issues.append(FactIssue(key, "unknown_fact", "unknown fact"))
        elif value is not None:
            try:
                values[key] = parse_value(fact, value)
            except FactValueError as exc:
                issues.append(FactIssue(key, exc.code, exc.message))
    return values, issues
