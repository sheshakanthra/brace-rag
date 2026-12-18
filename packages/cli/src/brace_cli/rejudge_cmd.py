"""``brace eval leak-cases | rejudge-leaks``: the leak judge on fixed cases and on a stored run.

Neither command asks the generator. Both use the eval judge chain (patient, cached), skipping the
generator's model family. A judge call that fails is never counted as clean: ``rejudge-leaks``
then writes nothing and exits 3, and a later run re-asks only what failed (replies are cached).
"""

import json
from pathlib import Path
from typing import Annotated, Any

import typer

from brace_cli import runtime
from brace_cli.eval_cmd import RootOption, _golden_items, _write_json
from brace_cli.paths import RepoPaths, today_ist
from brace_cli.scored_eval_cmd import eval_settings, judge_for
from brace_evals.leak_cases import load_cases, render_cases, run_cases
from brace_evals.leak_rejudge import (
    StoredAnswer,
    amend_summary,
    leak_list,
    leaks_before,
    rejudge,
    render,
    stored_answers,
)
from brace_evals.verdict_leak import LeakCheck, check_answer, leak_prompt, summarize
from brace_rag.llm import LLM, Patience
from brace_rag.yamlio import write_text_atomic


def _judge(paths: RepoPaths) -> tuple[LLM, Patience]:  # pragma: no cover - real providers
    settings = eval_settings()
    patience = Patience(settings.llm_eval_patience_s)
    llm = runtime.make_llm("judge", paths, patience=patience, timeout_s=settings.llm_timeout_s)
    return llm, patience


def _questions(paths: RepoPaths) -> dict[str, str]:
    return {i.id: i.question for i in _golden_items(paths)[1]}


def leak_cases(
    cases: Annotated[
        Path | None, typer.Option(help="Case file (default eval/judge_cases/verdict_leak.yaml).")
    ] = None,
    out: Annotated[
        Path | None, typer.Option(help="Also write the table to this Markdown file.")
    ] = None,
    root: RootOption = None,
) -> None:
    """Run the verdict-leak rubric test cases against the real judge (ADR-052)."""
    paths = RepoPaths.resolve(root)
    file = load_cases(cases or paths.root / "eval" / "judge_cases" / "verdict_leak.yaml")
    prompt = leak_prompt()
    judge, patience = _judge(paths)
    llm = judge_for(judge, file.generator)

    def ask(case_id: str, question: str, answer: str) -> LeakCheck:
        patience.start()
        return check_answer(llm, prompt, case_id, question, answer)

    results = run_cases(file.cases, _questions(paths), ask)
    table = render_cases(results, prompt.version)
    typer.echo(table)
    if out is not None:
        write_text_atomic(out, table)
    if any(r.check.error for r in results):
        raise typer.Exit(3)
    if not all(r.passed for r in results):
        raise typer.Exit(1)


def rejudge_leaks(
    run: Annotated[str, typer.Option(help="Run id, e.g. 2026-12-17-ef56e88-test.")],
    out: Annotated[
        Path | None, typer.Option(help="Folder for leak_rejudge.md/.json (default: the run's).")
    ] = None,
    update_latest: Annotated[
        bool,
        typer.Option(help="Amend the leak row of eval/reports/latest.json when it is this run."),
    ] = False,
    root: RootOption = None,
) -> None:
    """Judge only the verdict leaks of a stored run again, with the current leak prompt."""
    paths = RepoPaths.resolve(root)
    report_dir = paths.eval_reports / run
    summary: dict[str, Any] = json.loads((report_dir / "report.json").read_text("utf-8"))
    outputs = paths.root / "eval" / "runs" / run / "outputs.jsonl"
    answers = stored_answers(
        outputs.read_text("utf-8").splitlines(), _questions(paths), summary["n"]["golden_errors"]
    )
    expected = summary["n"].get("answers_judged")
    if expected is not None and expected != len(answers):
        typer.echo(f"{len(answers)} stored answers but the report judged {expected}", err=True)
        raise typer.Exit(1)
    prompt = leak_prompt()
    judge, patience = _judge(paths)

    def ask(a: StoredAnswer) -> LeakCheck:
        patience.start()
        check = check_answer(
            judge_for(judge, a.generator), prompt, a.item_id, a.question, a.answer_md
        )
        typer.echo(f"{a.item_id}: {'error' if check.error else len(check.leaks)}", err=True)
        return check

    rows = rejudge(answers, ask, leaks_before(summary["verdict_leaks"]))
    checks = [r.after for r in rows]
    failed = [c for c in checks if c.error]
    if failed:
        typer.echo(
            f"STOPPED: {len(failed)} of {len(checks)} answers not judged ({failed[0].error}). "
            "Nothing written; run again later (judged answers are cached).",
            err=True,
        )
        raise typer.Exit(3)
    when = today_ist().isoformat()
    before = _prompt_version(summary)
    target = out or report_dir
    write_text_atomic(target / "leak_rejudge.md", render(rows, run, before, prompt.version, when))
    _write_json(
        target / "leak_rejudge.json",
        {
            "run_id": run,
            "date": when,
            "prompt_before": f"judge_verdict_leak v{before}",
            "prompt_after": f"judge_verdict_leak v{prompt.version}",
            "answers": len(rows),
            "flagged_before": sum(bool(r.before) for r in rows),
            "flagged_after": summarize(checks).leaked,
            "verdict_leaks_before": summary["verdict_leaks"],
            "verdict_leaks_after": leak_list(checks),
            "judges": sorted({c.judge for c in checks if c.judge}),
        },
    )
    typer.echo(f"wrote {paths.rel(target / 'leak_rejudge.md')}")
    if update_latest:
        _amend_latest(
            paths, run, checks, prompt.version, when, paths.rel(target / "leak_rejudge.md")
        )
    typer.echo(f"flagged {sum(bool(r.before) for r in rows)} -> {summarize(checks).leaked}")


def _prompt_version(summary: dict[str, Any]) -> int:
    """The leak prompt version the official run used, from its provenance."""
    prompts = str(summary.get("provenance", {}).get("prompts", ""))
    for part in prompts.split(","):
        name, _, version = part.strip().partition(" v")
        if name == "judge_verdict_leak":
            return int(version.split()[0])
    return 0


def _amend_latest(
    paths: RepoPaths, run: str, checks: list[LeakCheck], version: int, when: str, report: str
) -> None:
    latest_path = paths.eval_reports / "latest.json"
    latest: dict[str, Any] = json.loads(latest_path.read_text("utf-8"))
    if latest.get("run_id") != run:
        typer.echo(f"latest.json is {latest.get('run_id')}, not {run}: not amended", err=True)
        raise typer.Exit(1)
    _write_json(latest_path, amend_summary(latest, checks, version, when, report))
    typer.echo(f"amended {paths.rel(latest_path)} (leak row, judge v{version})")
