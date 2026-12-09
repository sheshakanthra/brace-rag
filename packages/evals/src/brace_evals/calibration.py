"""Threshold calibration on the dev split (docs/06-EVALUATION.md §7). Pure functions.

Grid: ``τ_retrieval`` ∈ [0.05, 0.60] step 0.025 x ``final_k`` ∈ {4, 6, 8}. Objective: maximise
3-class abstention accuracy subject to harmful-answer rate ≤ 0.05 and Recall@5 within 0.01 of the
best ``final_k``.

The pipeline is run once per ``final_k`` with τ at the bottom of the grid, so every question that
reaches the A4 check is answered (or abstains for another reason). A higher τ only turns some of
those into ``LOW_RETRIEVAL_CONFIDENCE`` abstentions before generation, so each τ is *replayed* from
the recorded confidence instead of asking the LLMs again: exact, and free. Questions stopped before
the A4 check (A1-A3, A6, A8) do not depend on τ.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from brace_evals.scoring import Observed, abstention

TAUS: tuple[float, ...] = tuple(round(0.05 + 0.025 * i, 3) for i in range(23))  # 0.05 … 0.60
FINAL_KS: tuple[int, ...] = (4, 6, 8)
MAX_HARMFUL = 0.05
RECALL_SLACK = 0.01
A4 = "LOW_RETRIEVAL_CONFIDENCE"


@dataclass(frozen=True, slots=True)
class CalRow:
    """One dev question run at the bottom of the τ grid."""

    observed: Observed
    reached_tau: bool
    confidence: float | None


@dataclass(frozen=True, slots=True)
class CalPoint:
    """One grid point."""

    final_k: int
    tau: float
    n: int
    accuracy: float | None
    harmful: float | None
    over_abstention: float | None
    recall_at_5: float | None

    def feasible(self, best_recall: float | None) -> bool:
        """Harmful ≤ 0.05 and Recall@5 within 0.01 of the best."""
        harmful_ok = self.harmful is None or self.harmful <= MAX_HARMFUL
        recall_ok = (
            best_recall is None
            or self.recall_at_5 is None
            or self.recall_at_5 >= best_recall - RECALL_SLACK
        )
        return harmful_ok and recall_ok


def replay(row: CalRow, tau: float) -> Observed:
    """What the pipeline would have done with ``tau``."""
    if row.reached_tau and (row.confidence or 0.0) < tau:
        return replace(row.observed, mode="abstain", reason=A4)
    return row.observed


def grid(
    runs: Mapping[int, Sequence[CalRow]],
    recall_at_5: Mapping[int, float | None],
    taus: Sequence[float] = TAUS,
) -> list[CalPoint]:
    """Every (final_k, τ) point."""
    points: list[CalPoint] = []
    for k, rows in sorted(runs.items()):
        for tau in taus:
            a = abstention([replay(r, tau) for r in rows])
            points.append(
                CalPoint(k, tau, a.n, a.accuracy, a.harmful, a.over_abstention, recall_at_5.get(k))
            )
    return points


def choose(points: Sequence[CalPoint], current_k: int) -> CalPoint | None:
    """The best feasible point. Ties: lower harmful rate, then less over-abstention, then the
    current ``final_k``, then the middle τ of the tied run (away from both cliffs)."""
    recalls = [p.recall_at_5 for p in points if p.recall_at_5 is not None]
    best_recall = max(recalls) if recalls else None
    feasible = [p for p in points if p.feasible(best_recall) and p.accuracy is not None]
    if not feasible:
        return None

    def key(p: CalPoint) -> tuple[float, float, float]:
        return (-(p.accuracy or 0.0), p.harmful or 0.0, p.over_abstention or 0.0)

    top = min(key(p) for p in feasible)
    tied = [p for p in feasible if key(p) == top]
    ks = sorted({p.final_k for p in tied})
    k = current_k if current_k in ks else ks[0]
    taus = sorted(p.tau for p in tied if p.final_k == k)
    tau = taus[(len(taus) - 1) // 2]
    return next(p for p in tied if p.final_k == k and p.tau == tau)
