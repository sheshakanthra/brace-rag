"""Next-best question (docs/04-ELIGIBILITY-ENGINE.md §6). Pure and deterministic."""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from fractions import Fraction

from brace_engine.evaluator import SchemeResult
from brace_engine.facts import FactsRegistry, Sensitivity

SENSITIVITY_RANK: dict[Sensitivity, int] = {"low": 0, "medium": 1, "high": 2}


@dataclass(frozen=True, slots=True)
class Question:
    """A fact worth asking for next, and the schemes it would help decide."""

    fact_id: str
    score: Fraction
    scheme_ids: tuple[str, ...]


def next_questions(
    results: Iterable[SchemeResult],
    registry: FactsRegistry,
    *,
    asked: Collection[str] = (),
    declined: Collection[str] = (),
    max_n: int = 3,
) -> tuple[Question, ...]:
    """The best facts to ask for.

    Each undecided scheme gives ``1 / (facts it still misses)`` to every fact it misses, so a fact
    that settles a scheme alone ranks highest. Ties: less sensitive first, then registry order.
    """
    score: dict[str, Fraction] = {}
    schemes: dict[str, list[str]] = {}
    for r in results:
        if r.reason_code != "MISSING_FACTS":
            continue
        for fact_id in r.missing_facts:
            score[fact_id] = score.get(fact_id, Fraction(0)) + Fraction(1, len(r.missing_facts))
            schemes.setdefault(fact_id, []).append(r.scheme_id)
    order = {fact_id: i for i, fact_id in enumerate(registry.facts)}
    open_facts = [f for f in score if f not in asked and f not in declined]
    open_facts.sort(
        key=lambda f: (-score[f], SENSITIVITY_RANK[registry.facts[f].sensitivity], order[f])
    )
    return tuple(Question(f, score[f], tuple(schemes[f])) for f in open_facts[: max(0, max_n)])
