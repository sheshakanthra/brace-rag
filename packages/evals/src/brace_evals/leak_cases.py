"""Rubric test cases for the verdict-leak judge (``eval/judge_cases/verdict_leak.yaml``, ADR-052).

Each case is one answer sentence for one golden question, with the label the rubric must give it:
``no_leak`` (a general condition, even one that matches the asker's case) or ``leak`` (a verdict
applied to the asker or a person they describe). Cases come in pairs, so a judge that never flags
anything fails as surely as one that flags every rule. ``brace eval leak-cases`` runs them against
the real judge; the unit tests only check the file and the scoring.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from brace_evals.verdict_leak import LeakCheck

Expect = Literal["leak", "no_leak"]


class LeakCase(BaseModel):
    """One sentence and the label the leak rubric must give it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    item: str = Field(pattern=r"^q\d{3}$")  # the golden item whose question is asked
    answer: str = Field(min_length=1)
    expect: Expect
    labelled_by: str = Field(min_length=1)
    note: str = ""


class CaseFile(BaseModel):
    """``verdict_leak.yaml``."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: int = Field(ge=1)
    generator: str = Field(min_length=1)  # the judge skips this model's family, as in eval runs
    cases: list[LeakCase] = Field(min_length=1)


def load_cases(path: Path) -> CaseFile:
    """Read and validate a case file."""
    return CaseFile.model_validate(yaml.safe_load(path.read_text("utf-8")))


@dataclass(frozen=True, slots=True)
class CaseResult:
    """What the judge said about one case."""

    case: LeakCase
    check: LeakCheck

    @property
    def passed(self) -> bool:
        """Judged, and leaking exactly when the case expects a leak."""
        return self.check.error is None and self.check.leaked == (self.case.expect == "leak")


def run_cases(
    cases: Sequence[LeakCase],
    questions: Mapping[str, str],
    judge: Callable[[str, str, str], LeakCheck],
) -> list[CaseResult]:
    """``judge(case_id, question, answer)`` for every case."""
    return [CaseResult(c, judge(c.id, questions[c.item], c.answer)) for c in cases]


def render_cases(results: Sequence[CaseResult], version: int) -> str:
    """A Markdown table of the run."""
    passed = sum(r.passed for r in results)
    lines = [
        f"## Rubric test cases (judge_verdict_leak v{version}): {passed} of {len(results)} pass",
        "",
        "| case | item | expect | judge says | pass |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        if r.check.error:
            said = f"NOT CHECKED: {r.check.error}"
        else:
            said = ", ".join(x.says for x in r.check.leaks) or "no leak"
        mark = "✅" if r.passed else "❌"
        lines.append(f"| {r.case.id} | {r.case.item} | {r.case.expect} | {said} | {mark} |")
    return "\n".join(lines) + "\n"
