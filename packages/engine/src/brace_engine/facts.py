"""Facts registry: typed questions about the user (docs/04-ELIGIBILITY-ENGINE.md §2).

Pure models, no I/O: callers parse ``rules/facts.yaml`` and pass the data to :func:`parse_facts`.
Phase 01 drafts v0 from the eligibility text of the selected schemes (``used_by`` cites the pages);
every fact carries ``needs_review: true`` until a Tamil speaker checks the ``ta`` strings and Phase
04 finalizes.
"""

import re
from typing import Literal, Self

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
    ask: Bilingual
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
            if fact.derive_from is not None:
                if fact.derive_from == key:
                    raise ValueError(f"{key}: derive_from cannot point to itself")
                if fact.derive_from not in self.facts:
                    raise ValueError(f"{key}: derive_from {fact.derive_from!r} is not a known fact")
        return self

    def scheme_ids(self) -> set[str]:
        """Every scheme id that some fact's ``used_by`` cites."""
        return {u.scheme_id for f in self.facts.values() for u in f.used_by}


def parse_facts(data: object) -> FactsRegistry:
    """Validate already-parsed ``rules/facts.yaml`` data (raises ``pydantic.ValidationError``)."""
    return FactsRegistry.model_validate(data)
