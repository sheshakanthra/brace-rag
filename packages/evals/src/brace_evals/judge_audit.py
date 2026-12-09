"""Judge validation (docs/06-EVALUATION.md §5.2): a stratified sample of the judge's claim labels
for a human to label again, then raw agreement and Cohen's κ (supported vs not).

``sample-<date>.csv`` is written by ``brace eval judge-sample``. The human copies it to
``labels-<date>.csv`` and fills the ``human_label`` column (a human-only file: Claude never writes
labels). ``brace eval judge-agreement`` joins the two on ``sample_id``.
"""

import csv
import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from brace_evals.faithfulness import LABELS

KAPPA_TARGET = 0.60
SAMPLE_COLUMNS = (
    "sample_id",
    "item_id",
    "lang",
    "claim",
    "judge_label",
    "judge_source",
    "human_label",
    "answer",
    "sources",
)


@dataclass(frozen=True, slots=True)
class JudgedClaim:
    """One claim the judge labelled, with what a human needs to label it again."""

    item_id: str
    lang: str
    claim: str
    judge_label: str
    judge_source: str
    answer: str
    sources: str

    @property
    def sample_id(self) -> str:
        """Stable id: the same claim gets the same id in every sample."""
        blob = f"{self.item_id}|{self.claim}".encode()
        return hashlib.sha1(blob, usedforsecurity=False).hexdigest()[:10]


def stratified_sample(claims: Sequence[JudgedClaim], n: int, seed: int = 13) -> list[JudgedClaim]:
    """Up to ``n`` claims, taking turns over (judge label x language) strata. Inside a stratum the
    order comes from a seeded hash, so the sample is deterministic."""

    def order(c: JudgedClaim) -> str:
        return hashlib.sha1(f"{seed}:{c.sample_id}".encode(), usedforsecurity=False).hexdigest()

    strata: dict[tuple[str, str], list[JudgedClaim]] = {}
    for c in sorted(claims, key=order):
        strata.setdefault((c.judge_label, c.lang), []).append(c)
    keys = sorted(strata)
    out: list[JudgedClaim] = []
    while len(out) < n and any(strata[k] for k in keys):
        for k in keys:
            if strata[k] and len(out) < n:
                out.append(strata[k].pop(0))
    return out


def write_sample(path: Path, claims: Iterable[JudgedClaim]) -> None:
    """The CSV the human labels (UTF-8 with BOM so spreadsheet apps show Tamil)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SAMPLE_COLUMNS)
        w.writeheader()
        for c in claims:
            w.writerow(
                {
                    "sample_id": c.sample_id,
                    "item_id": c.item_id,
                    "lang": c.lang,
                    "claim": c.claim,
                    "judge_label": c.judge_label,
                    "judge_source": c.judge_source,
                    "human_label": "",
                    "answer": c.answer,
                    "sources": c.sources,
                }
            )


def read_rows(path: Path) -> list[dict[str, str]]:
    """Rows of a sample or labels CSV."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@dataclass(frozen=True, slots=True)
class Agreement:
    """Judge vs human."""

    n: int
    raw: float | None  # 3 labels
    binary_raw: float | None  # supported vs not
    kappa: float | None  # Cohen's κ, supported vs not
    skipped: int  # rows without a valid human label
    disagreements: tuple[tuple[str, str, str], ...]  # (sample_id, judge, human)

    @property
    def accepted(self) -> bool | None:
        """κ ≥ 0.60 (None when it cannot be computed)."""
        return None if self.kappa is None else self.kappa >= KAPPA_TARGET


def cohen_kappa(a: Sequence[bool], b: Sequence[bool]) -> float | None:
    """Cohen's κ for two binary raters. None when undefined (no items, or chance agreement 1)."""
    n = len(a)
    if n == 0 or n != len(b):
        return None
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    if pe >= 1.0:
        return None
    return (po - pe) / (1 - pe)


def agreement(judge: Mapping[str, str], human: Mapping[str, str]) -> Agreement:
    """``judge`` and ``human`` map sample_id → label. Only ids in both, with a valid human label."""
    pairs = [
        (sid, judge[sid], human[sid].strip().lower())
        for sid in sorted(judge)
        if sid in human and human[sid].strip().lower() in LABELS
    ]
    skipped = len(judge) - len(pairs)
    if not pairs:
        return Agreement(0, None, None, None, skipped, ())
    j_sup = [j == "supported" for _, j, _ in pairs]
    h_sup = [h == "supported" for _, _, h in pairs]
    n = len(pairs)
    return Agreement(
        n=n,
        raw=sum(j == h for _, j, h in pairs) / n,
        binary_raw=sum(x == y for x, y in zip(j_sup, h_sup, strict=True)) / n,
        kappa=cohen_kappa(j_sup, h_sup),
        skipped=skipped,
        disagreements=tuple((s, j, h) for s, j, h in pairs if j != h),
    )
