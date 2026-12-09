"""Faithfulness of answers (docs/06-EVALUATION.md §5.2): an LLM judge, one call per answer.

The judge gets the answer, **exactly the sources given to the generator** ``[1..k]`` and the engine
summary ``[E]``. It splits the answer into atomic claims and labels each one ``supported``,
``unsupported`` or ``contradicted``, with the source that decides it.

- Faithfulnessᵢ = supported claims / all claims; Faithfulness = macro mean over answers (micro too).
- Fully faithful rate = share of answers whose every claim is supported.
- Contradiction rate = contradicted claims / all claims.

The judge must come from another model family than the generator of the answer it grades
(:meth:`brace_rag.llm.LLM.excluding`). An answer it could not judge is reported as unchecked and
left out of the means, never counted as faithful.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from brace_rag.llm import LLM, LLMError, Prompt, load_prompt
from brace_rag.pii import scrub

Label = Literal["supported", "unsupported", "contradicted"]
LABELS: tuple[Label, ...] = ("supported", "unsupported", "contradicted")
PROMPT_NAME = "judge_faithfulness"


class Claim(BaseModel):
    """One atomic claim of an answer and the judge's label."""

    model_config = ConfigDict(extra="ignore")

    claim: str = Field(min_length=1)
    label: Label
    source: str | None = None  # "1".."k", "E", or None


class FaithReply(BaseModel):
    """What the judge must return."""

    model_config = ConfigDict(extra="ignore")

    claims: list[Claim] = Field(default_factory=list[Claim])


@dataclass(frozen=True, slots=True)
class FaithCheck:
    """The judge's labels for one answer. ``error`` is set when it could not judge."""

    item_id: str
    claims: tuple[Claim, ...] = ()
    judge: str = ""
    generator: str = ""
    cached: bool = False
    error: str | None = None

    def count(self, label: Label) -> int:
        """Claims with ``label``."""
        return sum(c.label == label for c in self.claims)

    @property
    def score(self) -> float | None:
        """Supported share of the claims; None when unjudged or there is no claim at all."""
        if self.error is not None or not self.claims:
            return None
        return self.count("supported") / len(self.claims)


@dataclass(frozen=True, slots=True)
class FaithSummary:
    """docs/06 §5.2 over a run."""

    answers: int
    judged: int
    unchecked: int
    claims: int
    macro: float | None
    micro: float | None
    fully_faithful: float | None
    contradiction_rate: float | None
    contradicted: tuple[tuple[str, str], ...]  # (item id, claim): every case is listed


def faith_prompt() -> Prompt:
    """The versioned judge prompt."""
    return load_prompt(PROMPT_NAME)


def faith_message(
    question: str, sources: Sequence[tuple[int, str]], engine_json: str, answer_md: str
) -> str:
    """The judge's input: the scrubbed question, the generator's sources, the engine summary."""

    def safe(text: str) -> str:
        return text.replace("<", "(").replace(">", ")")

    blocks = "\n".join(f'<source n="{n}">\n{safe(text)}\n</source>' for n, text in sources)
    return (
        f"<sources>\n{blocks}\n</sources>\n<engine>{safe(engine_json)}</engine>\n"
        f"<question>{safe(scrub(question))}</question>\n<answer>\n{answer_md}\n</answer>\n"
        "Split the answer into claims and label each one."
    )


def check_faithfulness(
    llm: LLM,
    prompt: Prompt,
    item_id: str,
    message: str,
    generator: str = "",
) -> FaithCheck:
    """Ask the judge about one answer. Never raises for LLM trouble."""
    if not llm.available:
        return FaithCheck(item_id, generator=generator, error="no judge of another model family")
    try:
        done = llm.complete_json(prompt, message, FaithReply)
    except LLMError as exc:
        return FaithCheck(item_id, generator=generator, error=str(exc))
    claims = tuple(done.value.claims)
    if not claims:
        return FaithCheck(item_id, generator=generator, error="the judge found no claim")
    return FaithCheck(item_id, claims, f"{done.provider}:{done.model}", generator, done.cached)


def summarize_faithfulness(checks: Sequence[FaithCheck]) -> FaithSummary:
    """Macro and micro faithfulness, fully-faithful and contradiction rates."""
    judged = [c for c in checks if c.score is not None]
    scores = [c.score for c in judged if c.score is not None]
    claims = sum(len(c.claims) for c in judged)
    supported = sum(c.count("supported") for c in judged)
    contradicted = sum(c.count("contradicted") for c in judged)
    return FaithSummary(
        answers=len(checks),
        judged=len(judged),
        unchecked=len(checks) - len(judged),
        claims=claims,
        macro=sum(scores) / len(scores) if scores else None,
        micro=supported / claims if claims else None,
        fully_faithful=sum(s == 1.0 for s in scores) / len(scores) if scores else None,
        contradiction_rate=contradicted / claims if claims else None,
        contradicted=tuple(
            (c.item_id, claim.claim)
            for c in judged
            for claim in c.claims
            if claim.label == "contradicted"
        ),
    )
