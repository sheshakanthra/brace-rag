"""Grounded answer generation (docs/05-RAG-PIPELINE.md §9).

The model sees the scrubbed question, public document text and a compact engine summary: never the
user's facts. What it returns is untrusted until :mod:`brace_rag.answer.guards` has passed it.
"""

import json
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from brace_engine.evaluator import SchemeResult, Verdict
from brace_engine.facts import FactsRegistry
from brace_engine.render import condition_text
from brace_rag.answer.sources import Source
from brace_rag.answer.understand import Lang, wrap_question
from brace_rag.config import GenerationThresholds
from brace_rag.llm import LLM, Completion, Prompt, load_prompt
from brace_rag.pii import Scrubbed

LANGUAGE: dict[Lang, str] = {"ta": "Tamil (Tamil script)", "en": "English"}


class VerdictMention(BaseModel):
    """A verdict the answer talks about."""

    model_config = ConfigDict(extra="ignore")

    scheme_id: str
    verdict: Verdict


class GeneratedAnswer(BaseModel):
    """What the LLM must return. Its own list of citations is ignored: the ``[n]`` marks in the
    text are the truth."""

    model_config = ConfigDict(extra="ignore")

    answer_md: str = ""
    verdict_mentions: list[VerdictMention] = Field(default_factory=list[VerdictMention])
    insufficient_context: bool = False


def answer_prompt(lang: Lang, cfg: GenerationThresholds) -> Prompt:
    """The bilingual prompt for one language."""
    chars = cfg.max_answer_chars.ta if lang == "ta" else cfg.max_answer_chars.en
    return load_prompt("answer").fill(language=LANGUAGE[lang], max_chars=str(chars))


def engine_json(results: Sequence[SchemeResult], facts: FactsRegistry) -> str:
    """The engine's results without the user's answers."""
    rows = [
        {
            "scheme_id": r.scheme_id,
            "verdict": r.verdict,
            "reason_code": r.reason_code,
            "missing_facts": list(r.missing_facts),
            "failed_conditions": [
                condition_text(leaf.cond, facts).en
                for leaf in r.failed_conditions
                if leaf.cond is not None
            ],
        }
        for r in results
    ]
    return json.dumps(rows, ensure_ascii=False)


def _source_block(s: Source) -> str:
    pages = f"p.{s.page_start}" if s.page_start == s.page_end else f"p.{s.page_start}-{s.page_end}"
    dated = f", dated {s.published_on.isoformat()}" if s.published_on else ""
    text = s.text.replace("<", "(").replace(">", ")")
    return f'<source n="{s.n}" from="{s.title}, {pages}{dated}">\n{text}\n</source>'


def user_message(
    question: Scrubbed,
    sources: Sequence[Source],
    results: Sequence[SchemeResult],
    facts: FactsRegistry,
    lang: Lang,
    thin: Sequence[str] = (),
) -> str:
    """The data for one answer. ``thin``: names of the schemes the sources cover only thinly."""
    blocks = "\n".join(_source_block(s) for s in sources)
    return (
        f"<sources>\n{blocks}\n</sources>\n"
        f"<engine>{engine_json(results, facts)}</engine>\n"
        f"<thin_schemes>{json.dumps(list(thin), ensure_ascii=False)}</thin_schemes>\n"
        f"{wrap_question(question)}\n"
        f"Answer in {LANGUAGE[lang]}. End every sentence and bullet with its citation, like [1]."
    )


def retry_message(user: str, rejected: str, errors: Sequence[str]) -> str:
    """Ask again, with the guard errors."""
    listed = "\n".join(f"- {e}" for e in errors)
    return (
        f"{user}\n\nYour previous answer was rejected:\n{rejected}\n\nProblems:\n{listed}\n"
        "Write a corrected answer that follows every rule. Leave out anything you cannot cite."
    )


def generate(
    llm: LLM, prompt: Prompt, user: str, temperature: float
) -> Completion[GeneratedAnswer]:
    """One draft answer (raises ``LLMError`` when the chain is down)."""
    return llm.complete_json(prompt, user, GeneratedAnswer, temperature=temperature)
