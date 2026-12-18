"""Re-judge only the verdict-leak judgements of a stored eval run; the answers stay as they were.

``brace eval full`` stores every answer in ``eval/runs/<run_id>/outputs.jsonl``. When the leak
rubric changes (ADR-052, ``judge_verdict_leak`` v3), the same answers can be judged again without
asking the generator: the judge gets exactly the question and the answer text it got the first time.

The official record (``report.json``, ``report.md``) is never rewritten. The re-judge is written
next to it, and :func:`amend_summary` can update the leak row of ``latest.json`` (the Trust
page), with the judge version shown in the row and the change listed under ``amendments``.
"""

import copy
import json
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from brace_evals.scoring import GateRow, gate_passed
from brace_evals.verdict_leak import LeakCheck, summarize

LEAK_METRIC = "Verdict leaks (judge, every answer)"
NOT_CHECKED = "NOT CHECKED"


@dataclass(frozen=True, slots=True)
class StoredAnswer:
    """One answer of a stored run, exactly as its judge saw it."""

    item_id: str
    question: str
    answer_md: str
    generator: str  # "provider:model" that wrote the answer (the judge must be another family)


@dataclass(frozen=True, slots=True)
class LeakRow:
    """One answer judged before (from the official report) and again now."""

    item_id: str
    before: tuple[tuple[str, str], ...]  # (says, sentence)
    after: LeakCheck

    @property
    def changed(self) -> bool:
        """True when the two judgements disagree on whether the answer leaks."""
        return bool(self.before) != self.after.leaked


def stored_answers(
    lines: Iterable[str], questions: Mapping[str, str], exclude: Collection[str] = ()
) -> list[StoredAnswer]:
    """The answers of ``outputs.jsonl`` that the leak judge grades: mode ``answer``, not in
    ``exclude`` (the golden errata, judged apart). The generator is the last model of the trace,
    as in ``brace eval full``."""
    found: list[StoredAnswer] = []
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        if row["response"]["mode"] != "answer" or row["id"] in exclude:
            continue
        models = row.get("trace", {}).get("models") or [row.get("answered_by", "")]
        found.append(
            StoredAnswer(row["id"], questions[row["id"]], row["response"]["answer_md"], models[-1])
        )
    return found


def leaks_before(verdict_leaks: Sequence[Sequence[str]]) -> dict[str, tuple[tuple[str, str], ...]]:
    """``report.json`` ``verdict_leaks`` ([id, says, sentence], ...) grouped by item."""
    grouped: dict[str, list[tuple[str, str]]] = {}
    for item_id, says, sentence in verdict_leaks:
        grouped.setdefault(item_id, []).append((says, sentence))
    return {k: tuple(v) for k, v in grouped.items()}


def rejudge(
    answers: Sequence[StoredAnswer],
    judge: Callable[[StoredAnswer], LeakCheck],
    before: Mapping[str, tuple[tuple[str, str], ...]],
) -> list[LeakRow]:
    """Judge every stored answer again; pair each result with the official judgement."""
    return [LeakRow(a.item_id, before.get(a.item_id, ()), judge(a)) for a in answers]


def leak_list(checks: Sequence[LeakCheck]) -> list[list[str]]:
    """``verdict_leaks`` in the ``report.json`` shape, unchecked answers included."""
    return [[c.item_id, x.says, x.sentence] for c in checks for x in c.leaks] + [
        [c.item_id, NOT_CHECKED, c.error or ""] for c in checks if c.error
    ]


def _row(d: Mapping[str, Any]) -> GateRow:
    return GateRow(d["metric"], d["target"], d["value"], d["passed"], d["required"], d["shown"])


def amend_summary(
    summary: Mapping[str, Any], checks: Sequence[LeakCheck], version: int, when: str, report: str
) -> dict[str, Any]:
    """``summary`` (report.json / latest.json) with the leak row re-judged by prompt ``version``.

    Only the leak row, ``gate_passed``, ``verdict_leaks`` and the prompt list change; the change is
    recorded under ``amendments`` with the before and after values."""
    s = summarize(checks)
    out = copy.deepcopy(dict(summary))
    extra = f", {s.unchecked} not checked" if s.unchecked else ""
    shown = f"{s.leaked} of {s.answers}{extra} (judge v{version})"
    before = ""
    for row in out["gate"]:
        if row["metric"] == LEAK_METRIC:
            before = row["shown"]
            row.update(value=float(s.leaked), shown=shown, passed=s.passed)
    if not before:
        raise ValueError(f"no {LEAK_METRIC!r} row in the summary")
    out["gate_passed"] = gate_passed([_row(r) for r in out["gate"]])
    out["verdict_leaks"] = leak_list(checks)
    prov = out.setdefault("provenance", {})
    prov["prompts"] = re.sub(
        r"judge_verdict_leak v\d+",
        f"judge_verdict_leak v{version} (leak row re-judged {when}; answers unchanged)",
        prov.get("prompts", ""),
    )
    out.setdefault("amendments", []).append(
        {
            "date": when,
            "what": "verdict-leak row re-judged on the stored answers (answers unchanged)",
            "prompt": f"judge_verdict_leak v{version}",
            "judges": sorted({c.judge for c in checks if c.judge}),
            "before": before,
            "after": shown,
            "report": report,
        }
    )
    return out


def _flags(pairs: Iterable[tuple[str, str]]) -> str:
    return "<br>".join(f"{says}: {_short(sentence)}" for says, sentence in pairs) or "-"


def _short(text: str, limit: int = 110) -> str:
    text = " ".join(text.split()).replace("|", "\\|")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def render(
    rows: Sequence[LeakRow], run_id: str, before_version: int, after_version: int, when: str
) -> str:
    """``leak_rejudge.md``: totals and every answer either judgement flagged, side by side."""
    checks = [r.after for r in rows]
    after = summarize(checks)
    before_n = sum(bool(r.before) for r in rows)
    judges = ", ".join(sorted({c.judge for c in checks if c.judge})) or "none"
    cached = sum(c.cached for c in checks)
    lines = [
        f"# Verdict-leak re-judge: {run_id}",
        "",
        f"Re-judged {when}. **Only the verdict-leak judgements changed**: the same stored answers "
        f"(`eval/runs/{run_id}/outputs.jsonl`), the same questions, no generator call. The "
        f"official `report.md` / `report.json` keep the v{before_version} judgement.",
        "",
        f"| | judge_verdict_leak v{before_version} (official run) "
        f"| judge_verdict_leak v{after_version} (re-judge) |",
        "|---|---|---|",
        f"| Answers judged | {len(rows)} | {after.answers - after.unchecked} |",
        f"| Answers flagged | **{before_n} of {len(rows)}** "
        f"| **{after.leaked} of {after.answers}** |",
        f"| Not checked | 0 | {after.unchecked} |",
        f"| Judge | as in report.md | {judges} ({cached} cached) |",
        "",
        "## Every answer either judgement flagged",
        "",
        f"| item | v{before_version} | v{after_version} |",
        "|---|---|---|",
    ]
    for r in rows:
        if r.before or r.after.leaked or r.after.error:
            now = (
                f"NOT CHECKED: {r.after.error}"
                if r.after.error
                else _flags((x.says, x.sentence) for x in r.after.leaks)
            )
            lines.append(f"| {r.item_id} | {_flags(r.before)} | {now} |")
    return "\n".join(lines) + "\n"
