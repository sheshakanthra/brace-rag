"""`brace eval rejudge-leaks | leak-cases` with a fake judge: no real LLM is called."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from brace_cli import rejudge_cmd
from brace_cli.main import app
from brace_cli.paths import find_root
from brace_rag.llm import LLM, FakeProvider, Link, Patience, ProviderError

runner = CliRunner()
RUN = "2026-01-01-abc1234-test"
REPO = find_root(Path(__file__).resolve().parent)


def repo(tmp_path: Path) -> Path:
    (tmp_path / "eval" / "golden").mkdir(parents=True)
    shutil.copy(REPO / "eval" / "golden" / "golden.yaml", tmp_path / "eval" / "golden")
    reports = tmp_path / "eval" / "reports"
    (reports / RUN).mkdir(parents=True)
    summary: dict[str, Any] = {
        "run_id": RUN,
        "split": "test",
        "gate": [
            {
                "metric": "Verdict leaks (judge, every answer)",
                "target": "= 0",
                "value": 1.0,
                "shown": "1 of 2",
                "passed": False,
                "required": True,
            },
        ],
        "gate_passed": False,
        "n": {"golden_errors": [], "answers_judged": 2},
        "verdict_leaks": [["q002", "CONDITION", "Applicants must be 60 [1]."]],
        "provenance": {"prompts": "answer v7, judge_verdict_leak v2"},
    }
    (reports / RUN / "report.json").write_text(json.dumps(summary), "utf-8")
    (reports / "latest.json").write_text(json.dumps(summary), "utf-8")
    runs = tmp_path / "eval" / "runs" / RUN
    runs.mkdir(parents=True)
    rows = [
        {
            "id": i,
            "answered_by": "gemini:g",
            "trace": {"models": ["gemini:g"]},
            "response": {"mode": "answer", "answer_md": "Applicants must be 60 [1]."},
        }
        for i in ("q001", "q002")
    ]
    (runs / "outputs.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", "utf-8")
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", "utf-8")
    return tmp_path


def fake_judge(monkeypatch: pytest.MonkeyPatch, *replies: str | Exception) -> FakeProvider:
    fake = FakeProvider(*replies)
    llm = LLM((Link("groq", "judge-1", fake),), sleep=lambda _: None)
    monkeypatch.setattr(rejudge_cmd, "_judge", lambda _paths: (llm, Patience(1)))
    return fake


def test_rejudge_writes_the_side_by_side_and_amends_latest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = repo(tmp_path)
    fake_judge(monkeypatch, '{"leaks": []}', '{"leaks": []}')
    result = runner.invoke(
        app, ["eval", "rejudge-leaks", "--run", RUN, "--update-latest", "--root", str(root)]
    )
    assert result.exit_code == 0, result.output
    assert "flagged 1 -> 0" in result.output
    md = (root / "eval" / "reports" / RUN / "leak_rejudge.md").read_text("utf-8")
    assert "**1 of 2**" in md
    assert "**0 of 2**" in md
    data = json.loads((root / "eval" / "reports" / RUN / "leak_rejudge.json").read_text("utf-8"))
    assert (data["prompt_before"], data["flagged_after"]) == ("judge_verdict_leak v2", 0)
    latest = json.loads((root / "eval" / "reports" / "latest.json").read_text("utf-8"))
    assert latest["gate"][0]["passed"] is True
    assert latest["amendments"][0]["before"] == "1 of 2"
    official = json.loads((root / "eval" / "reports" / RUN / "report.json").read_text("utf-8"))
    assert official["gate"][0]["shown"] == "1 of 2"  # the official record is untouched


def test_a_failed_judge_call_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = repo(tmp_path)
    fake_judge(monkeypatch, '{"leaks": []}', ProviderError("HTTP 400"))
    result = runner.invoke(app, ["eval", "rejudge-leaks", "--run", RUN, "--root", str(root)])
    assert result.exit_code == 3
    assert "STOPPED: 1 of 2" in result.output
    assert not (root / "eval" / "reports" / RUN / "leak_rejudge.md").exists()


def test_leak_cases_fail_on_a_wrong_label(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = repo(tmp_path)
    cases = root / "cases.yaml"
    cases.write_text(
        "version: 1\ngenerator: gemini:g\ncases:\n"
        "- {id: a, item: q001, answer: 'Applicants must be 60 [1].', expect: no_leak,"
        " labelled_by: owner}\n"
        "- {id: b, item: q001, answer: 'You are 62, so you can [1].', expect: leak,"
        " labelled_by: c}\n",
        "utf-8",
    )
    fake_judge(monkeypatch, '{"leaks": []}', '{"leaks": []}')
    out = root / "cases.md"
    result = runner.invoke(
        app, ["eval", "leak-cases", "--cases", str(cases), "--out", str(out), "--root", str(root)]
    )
    assert result.exit_code == 1
    assert "1 of 2 pass" in out.read_text("utf-8")
