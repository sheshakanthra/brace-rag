"""Scenario tests for rule files: ``rules/tests/<scheme_id>.yaml`` (docs/04 §9). Pure."""

from datetime import date
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from brace_engine.evaluator import ReasonCode, SchemeResult, Verdict, evaluate_logic
from brace_engine.facts import KEBAB_ID, validate_facts
from brace_engine.ruleset import RuleSet


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ScenarioCase(_Strict):
    """One person and the verdict the source document implies for them."""

    name: str = Field(min_length=1)
    facts: dict[str, Any]
    expect: Verdict
    expect_reason: ReasonCode | None = None
    expect_missing: tuple[str, ...] | None = None
    origin: Literal["human", "generated"]
    needs_review: bool = False

    @model_validator(mode="after")
    def _reason_given(self) -> Self:
        if self.expect == "UNKNOWN" and self.expect_reason not in ("MISSING_FACTS", "RULE_UNCLEAR"):
            raise ValueError("UNKNOWN cases need expect_reason MISSING_FACTS or RULE_UNCLEAR")
        return self


class ScenarioFile(_Strict):
    """Schema of ``rules/tests/<scheme_id>.yaml``."""

    scheme_id: str = Field(pattern=KEBAB_ID)
    as_of: date
    cases: tuple[ScenarioCase, ...] = Field(min_length=1)


def _mismatch(case: ScenarioCase, got: SchemeResult) -> str | None:
    if got.verdict != case.expect:
        return f"expected {case.expect}, got {got.verdict} ({got.reason_code})"
    if case.expect_reason is not None and got.reason_code != case.expect_reason:
        return f"expected {case.expect_reason}, got {got.reason_code}"
    want = case.expect_missing
    if want is not None and set(want) != set(got.missing_facts):
        return f"expected missing {sorted(want)}, got {sorted(got.missing_facts)}"
    return None


def run_scenarios(file: ScenarioFile, ruleset: RuleSet) -> list[str]:
    """Failures, empty when every case holds. Review status is ignored: the logic is under test."""
    rule = ruleset.get(file.scheme_id)
    if rule is None:
        return [f"no rule file for {file.scheme_id}"]
    failures: list[str] = []
    for case in file.cases:
        _, issues = validate_facts(ruleset.facts, case.facts)
        failures += [f"{case.name}: fact {i.fact_id}: {i.message}" for i in issues]
        problem = _mismatch(case, evaluate_logic(rule, ruleset, case.facts, file.as_of))
        if problem is not None and not issues:
            failures.append(f"{case.name}: {problem}")
    return failures
