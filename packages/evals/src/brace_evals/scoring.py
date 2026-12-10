"""Answer-level metrics of one eval run (docs/06-EVALUATION.md §5.3-§5.5, §8). Pure functions.

Each golden item becomes an :class:`Observed` row: what the pipeline did with it. Rows of items
listed in ``eval/golden/errata.yaml`` (golden errors) and rows that ended ``SERVICE_DEGRADED`` are
never in the headline numbers: the first are scored separately against their corrected
expectation, the second are invalid (docs/06 §6) and listed so they can be re-run.
"""

import json
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from brace_evals.errata import Erratum
from brace_evals.golden import GoldenItem
from brace_evals.retrieval import RankedChunk, chunk_matches

MODES: tuple[str, ...] = ("answer", "clarify", "abstain")
DEGRADED = "SERVICE_DEGRADED"


@dataclass(frozen=True, slots=True)
class Observed:
    """One golden item and what the system did with it (chat mode: the user taps nothing)."""

    item: GoldenItem
    mode: str
    reason: str | None
    verdicts: Mapping[str, str] = field(default_factory=dict)  # scheme_id -> engine verdict shown
    facts_used: Mapping[str, object] = field(default_factory=dict)  # auto-accepted facts
    cited: Sequence[RankedChunk] = ()
    timings_ms: Mapping[str, float] = field(default_factory=dict)

    @property
    def degraded(self) -> bool:
        """The LLM chain was down: the row is invalid (docs/06 §6)."""
        return self.reason == DEGRADED


@dataclass(frozen=True, slots=True)
class Partition:
    """Headline rows, golden errors, and invalid rows."""

    scored: list[Observed]
    golden_errors: list[Observed]
    degraded: list[Observed]


def partition(rows: Iterable[Observed], errata: Mapping[str, Erratum]) -> Partition:
    """Split rows: golden errors first (whatever happened), then degraded, then the rest."""
    scored: list[Observed] = []
    errors: list[Observed] = []
    degraded: list[Observed] = []
    for r in rows:
        if r.item.id in errata:
            errors.append(r)
        elif r.degraded:
            degraded.append(r)
        else:
            scored.append(r)
    return Partition(scored, errors, degraded)


def _rate(num: int, den: int) -> float | None:
    return num / den if den else None


# --------------------------------------------------------------------------- abstention (§5.3)
@dataclass(frozen=True, slots=True)
class Abstention:
    """docs/06 §5.3 over a set of rows."""

    n: int
    accuracy: float | None  # 3-class
    binary: float | None  # answer vs not
    harmful: float | None  # P(answer | expected ∈ {clarify, abstain})
    harmful_n: int  # denominator
    over_abstention: float | None  # P(not answer | expected = answer)
    over_n: int
    confusion: dict[str, dict[str, int]]  # expected -> actual -> count
    reason_agreement: float | None  # where expected_reason is set
    reason_n: int


def abstention(rows: Sequence[Observed]) -> Abstention:
    """Abstention accuracy, harmful-answer and over-abstention rates, confusion matrix."""
    confusion: dict[str, dict[str, int]] = {e: dict.fromkeys(MODES, 0) for e in MODES}
    for r in rows:
        confusion[r.item.expected_behavior][r.mode] += 1
    not_answer = [r for r in rows if r.item.expected_behavior != "answer"]
    answer = [r for r in rows if r.item.expected_behavior == "answer"]
    with_reason = [r for r in rows if r.item.expected_reason is not None]
    return Abstention(
        n=len(rows),
        accuracy=_rate(sum(r.mode == r.item.expected_behavior for r in rows), len(rows)),
        binary=_rate(
            sum((r.mode == "answer") == (r.item.expected_behavior == "answer") for r in rows),
            len(rows),
        ),
        harmful=_rate(sum(r.mode == "answer" for r in not_answer), len(not_answer)),
        harmful_n=len(not_answer),
        over_abstention=_rate(sum(r.mode != "answer" for r in answer), len(answer)),
        over_n=len(answer),
        confusion=confusion,
        reason_agreement=_rate(
            sum(r.reason == r.item.expected_reason for r in with_reason), len(with_reason)
        ),
        reason_n=len(with_reason),
    )


def slices(
    rows: Sequence[Observed], key: Callable[[Observed], str]
) -> dict[str, tuple[int, float | None]]:
    """3-class abstention accuracy per slice, with N."""
    groups: dict[str, list[Observed]] = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    return {name: (len(g), abstention(g).accuracy) for name, g in sorted(groups.items())}


# --------------------------------------------------------------------------- eligibility (§5.4)
@dataclass(frozen=True, slots=True)
class VerdictCheck:
    """Wizard mode: the profile straight into the engine, one scheme."""

    item_id: str
    scheme_id: str
    expected: str
    actual: str
    reason_code: str | None

    @property
    def ok(self) -> bool:
        """The engine agrees with the golden item."""
        return self.expected == self.actual


def verdict_accuracy(checks: Sequence[VerdictCheck]) -> float | None:
    """Share of (item, scheme) pairs where the engine's verdict is the expected one."""
    return _rate(sum(c.ok for c in checks), len(checks))


def same_value(a: object, b: object) -> bool:
    """Two fact values are the same (lists compare as sets, numbers by value)."""
    return _same(a, b)


def _same(a: object, b: object) -> bool:
    def canon(v: object) -> str:
        if isinstance(v, list):
            v = sorted(str(x) for x in v)
        return json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)

    return canon(a) == canon(b)


@dataclass(frozen=True, slots=True)
class FactExtraction:
    """Chat mode: auto-accepted facts against the item's ``profile`` (micro, plus per fact)."""

    precision: float | None
    recall: float | None
    predicted: int
    expected: int
    correct: int
    per_fact: dict[str, dict[str, int]]  # fact -> {expected, predicted, correct}


def fact_extraction(rows: Sequence[Observed]) -> FactExtraction:
    """Over rows whose item states a profile."""
    per: dict[str, Counter[str]] = {}
    for r in rows:
        if not r.item.profile:
            continue
        for fact, value in r.item.profile.items():
            c = per.setdefault(fact, Counter())
            c["expected"] += 1
            if fact in r.facts_used and _same(r.facts_used[fact], value):
                c["correct"] += 1
        for fact in r.facts_used:
            per.setdefault(fact, Counter())["predicted"] += 1
    predicted = sum(c["predicted"] for c in per.values())
    expected = sum(c["expected"] for c in per.values())
    correct = sum(c["correct"] for c in per.values())
    return FactExtraction(
        precision=_rate(correct, predicted),
        recall=_rate(correct, expected),
        predicted=predicted,
        expected=expected,
        correct=correct,
        per_fact={
            f: {k: c[k] for k in ("expected", "predicted", "correct")}
            for f, c in sorted(per.items())
        },
    )


# --------------------------------------------------------------------------- citations (§5.5)
def citation_precision(rows: Sequence[Observed]) -> tuple[float | None, int]:
    """Cited chunks that match a gold span / all cited chunks, on answered items with evidence."""
    matched = total = 0
    for r in rows:
        if r.mode != "answer" or r.item.expected_behavior != "answer" or not r.item.gold_evidence:
            continue
        for chunk in r.cited:
            total += 1
            matched += any(chunk_matches(chunk, ev) for ev in r.item.gold_evidence)
    return _rate(matched, total), total


# --------------------------------------------------------------------------- golden errors
@dataclass(frozen=True, slots=True)
class GoldenErrorRow:
    """A golden error scored against its corrected expectation."""

    item_id: str
    golden_says: str
    corrected: str
    actual: str
    matches_corrected: bool
    why: str


def golden_error_rows(
    rows: Sequence[Observed], errata: Mapping[str, Erratum]
) -> list[GoldenErrorRow]:
    """What the system did on each golden error."""
    out: list[GoldenErrorRow] = []
    for r in rows:
        e = errata[r.item.id]
        corrected = f"{e.correct_behavior} {e.correct_reason or ''}".strip()
        verdicts = ", ".join(f"{s} {v}" for s, v in sorted(r.verdicts.items()))
        actual = f"{r.mode} {r.reason or ''}".strip() + (f" ({verdicts})" if verdicts else "")
        out.append(
            GoldenErrorRow(
                item_id=r.item.id,
                golden_says=e.golden_says,
                corrected=corrected,
                actual=actual,
                matches_corrected=r.mode == e.correct_behavior
                and (e.correct_reason is None or r.reason == e.correct_reason),
                why=e.why,
            )
        )
    return out


# --------------------------------------------------------------------------- ship gate (§8)
@dataclass(frozen=True, slots=True)
class GateRow:
    """One row of the ship-gate table."""

    metric: str
    target: str
    value: float | None
    passed: bool | None  # None: not measured
    required: bool
    shown: str = ""

    def markdown(self) -> str:
        """``| metric | target | result | pass | required |``."""
        result = self.shown or ("not measured" if self.value is None else f"{self.value:.3f}")
        mark = {True: "✅", False: "❌", None: "-"}[self.passed]
        required = "✅" if self.required else "recommended"
        return f"| {self.metric} | {self.target} | {result} | {mark} | {required} |"


def at_least(metric: str, target: float, value: float | None, n: str = "") -> GateRow:
    """A ``≥ target`` row."""
    shown = "" if value is None else f"{value:.3f}{n}"
    return GateRow(
        metric, f"≥ {target:.2f}", value, None if value is None else value >= target, True, shown
    )


def at_most(
    metric: str, target: float, value: float | None, n: str = "", required: bool = True
) -> GateRow:
    """A ``≤ target`` row."""
    shown = "" if value is None else f"{value:.3f}{n}"
    return GateRow(
        metric,
        f"≤ {target:.2f}",
        value,
        None if value is None else value <= target,
        required,
        shown,
    )


def gate_passed(rows: Sequence[GateRow]) -> bool | None:
    """True when every required row passed; None when one is not measured."""
    required = [r for r in rows if r.required]
    if any(r.passed is None for r in required):
        return None
    return all(r.passed for r in required)


def to_jsonable(value: Any) -> Any:
    """Dataclasses → dicts, recursively (for report.json)."""
    from dataclasses import asdict, is_dataclass

    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    return value
