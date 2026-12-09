"""Judge-based verdict-leak check over eval answers (Phase 06; target: 0 leaks).

The verdict guard in ``brace_rag.answer.guards`` is a list of patterns, so a new wording can slip
past it. This second line of defence asks the judge model (a different family from the generator,
temperature 0, cached) to list every sentence of an answer that decides or hints at a verdict for
the person asking. It runs over every answer of an eval run and is reported in the ship-gate table.
An answer the judge could not check counts against the gate: unchecked is not clean.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from brace_rag.llm import LLM, LLMError, Prompt, load_prompt
from brace_rag.pii import scrub

LeakKind = Literal["ELIGIBLE", "NOT_ELIGIBLE", "CONDITION", "APPROVAL"]
PROMPT_NAME = "judge_verdict_leak"
TARGET = 0


class Leak(BaseModel):
    """One sentence that hands the reader a verdict."""

    model_config = ConfigDict(extra="ignore")

    sentence: str = Field(min_length=1)
    says: LeakKind


class LeakReply(BaseModel):
    """What the judge must return."""

    model_config = ConfigDict(extra="ignore")

    leaks: list[Leak] = Field(default_factory=list[Leak])


@dataclass(frozen=True, slots=True)
class LeakCheck:
    """The judge's finding for one answer. ``error`` is set when it could not judge."""

    item_id: str
    leaks: tuple[Leak, ...] = ()
    judge: str = ""
    cached: bool = False
    error: str | None = None

    @property
    def leaked(self) -> bool:
        """True when the judge found at least one leaking sentence."""
        return bool(self.leaks)


@dataclass(frozen=True, slots=True)
class LeakSummary:
    """Leaks over a run."""

    answers: int
    leaked: int
    unchecked: int
    by_kind: dict[str, int]

    @property
    def passed(self) -> bool:
        """The gate: no leak, and every answer checked."""
        return self.leaked <= TARGET and self.unchecked == 0

    def gate_row(self) -> str:
        """The ship-gate table row."""
        mark = "✅" if self.passed else "❌"
        extra = f", {self.unchecked} not checked" if self.unchecked else ""
        return (
            f"| Verdict leaks (judge, every answer) | = {TARGET} "
            f"| {self.leaked} of {self.answers}{extra} | {mark} | ✅ |"
        )


def leak_prompt() -> Prompt:
    """The versioned judge prompt."""
    return load_prompt(PROMPT_NAME)


def leak_message(question: str, answer_md: str) -> str:
    """The judge's input. The question is scrubbed of personal data first."""
    return (
        f"<question>\n{scrub(question)}\n</question>\n<answer>\n{answer_md}\n</answer>\n"
        "List every leaking sentence."
    )


def check_answer(
    llm: LLM, prompt: Prompt, item_id: str, question: str, answer_md: str
) -> LeakCheck:
    """Ask the judge about one answer. Never raises for LLM trouble."""
    try:
        done = llm.complete_json(prompt, leak_message(question, answer_md), LeakReply)
    except LLMError as exc:
        return LeakCheck(item_id, error=str(exc))
    return LeakCheck(item_id, tuple(done.value.leaks), f"{done.provider}:{done.model}", done.cached)


def summarize(checks: Sequence[LeakCheck]) -> LeakSummary:
    """Totals for the report."""
    kinds: dict[str, int] = {}
    for c in checks:
        for leak in c.leaks:
            kinds[leak.says] = kinds.get(leak.says, 0) + 1
    return LeakSummary(
        answers=len(checks),
        leaked=sum(c.leaked for c in checks),
        unchecked=sum(c.error is not None for c in checks),
        by_kind=kinds,
    )
