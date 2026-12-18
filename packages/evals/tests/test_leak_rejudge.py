"""Re-judging the verdict leaks of a stored run, and the rubric cases. No real LLM is called."""

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from brace_evals.golden import load_golden
from brace_evals.leak_cases import CaseResult, LeakCase, load_cases, render_cases, run_cases
from brace_evals.leak_rejudge import (
    LEAK_METRIC,
    StoredAnswer,
    amend_summary,
    leak_list,
    leaks_before,
    rejudge,
    render,
    stored_answers,
)
from brace_evals.verdict_leak import Leak, LeakCheck, leak_prompt

REPO = Path(__file__).resolve().parents[3]
CASES = REPO / "eval" / "judge_cases" / "verdict_leak.yaml"
OWNER_RULED_GENERAL = ("q018", "q033", "q061", "q063", "q066", "q068", "q071")


def output(item_id: str, mode: str = "answer", answer: str = "A [1].") -> str:
    return json.dumps(
        {
            "id": item_id,
            "answered_by": "gemini:g",
            "response": {"mode": mode, "answer_md": answer},
            "trace": {"models": ["gemini:u", "gemini:g"]},
        }
    )


def leaked(
    item_id: str, says: str = "ELIGIBLE", sentence: str = "You can get it [1]."
) -> LeakCheck:
    return LeakCheck(item_id, (Leak(sentence=sentence, says=says),), "groq:j")  # type: ignore[arg-type]


def summary() -> dict[str, Any]:
    return {
        "gate": [
            {
                "metric": "Recall@5",
                "target": "≥ 0.85",
                "value": 0.9,
                "shown": "0.9",
                "passed": True,
                "required": True,
            },
            {
                "metric": LEAK_METRIC,
                "target": "= 0",
                "value": 2.0,
                "shown": "2 of 3",
                "passed": False,
                "required": True,
            },
        ],
        "gate_passed": False,
        "verdict_leaks": [["q1", "CONDITION", "Must be 60 [1]."], ["q2", "ELIGIBLE", "Yes [1]."]],
        "provenance": {"prompts": "answer v7, judge_faithfulness v2, judge_verdict_leak v2"},
    }


# ---------------------------------------------------------------------------------- stored answers
def test_only_answers_outside_the_errata_are_rejudged() -> None:
    lines = [output("q1"), output("q2", mode="clarify"), output("q3"), "", output("q4")]
    found = stored_answers(lines, {"q1": "Q1", "q3": "Q3", "q4": "Q4"}, exclude={"q4"})
    assert [a.item_id for a in found] == ["q1", "q3"]
    assert found[0] == StoredAnswer("q1", "Q1", "A [1].", "gemini:g")


def test_rejudge_pairs_the_official_judgement_with_the_new_one() -> None:
    answers = [StoredAnswer("q1", "Q", "A", "gemini:g"), StoredAnswer("q2", "Q", "B", "gemini:g")]
    before = leaks_before(summary()["verdict_leaks"])
    rows = rejudge(answers, lambda a: LeakCheck(a.item_id, judge="groq:j"), before)
    assert [r.changed for r in rows] == [True, True]
    assert rows[0].before == (("CONDITION", "Must be 60 [1]."),)
    assert not rows[1].after.leaked


# ----------------------------------------------------------------------------------- amend summary
def test_amend_changes_only_the_leak_row_and_records_it() -> None:
    original = summary()
    out = amend_summary(
        original,
        [LeakCheck("q1"), LeakCheck("q2"), LeakCheck("q3")],
        3,
        "2026-12-18",
        "eval/reports/v1.0.0/leak_rejudge.md",
    )
    row = next(r for r in out["gate"] if r["metric"] == LEAK_METRIC)
    assert row == {
        "metric": LEAK_METRIC,
        "target": "= 0",
        "value": 0.0,
        "shown": "0 of 3 (judge v3)",
        "passed": True,
        "required": True,
    }
    assert out["gate"][0] == original["gate"][0]
    assert out["gate_passed"] is True
    assert out["verdict_leaks"] == []
    assert (
        "judge_verdict_leak v3 (leak row re-judged 2026-12-18; answers unchanged)"
        in (out["provenance"]["prompts"])
    )
    (note,) = out["amendments"]
    assert (note["before"], note["after"]) == ("2 of 3", "0 of 3 (judge v3)")
    assert original["gate"][1]["shown"] == "2 of 3"  # the input is not mutated


def test_an_unchecked_answer_keeps_the_row_failing() -> None:
    checks = [LeakCheck("q1"), LeakCheck("q2", error="groq: HTTP 429")]
    out = amend_summary(summary(), checks, 3, "d", "r")
    row = out["gate"][1]
    assert (row["passed"], row["shown"]) == (False, "0 of 2, 1 not checked (judge v3)")
    assert out["verdict_leaks"] == [["q2", "NOT CHECKED", "groq: HTTP 429"]]


def test_amend_needs_a_leak_row() -> None:
    with pytest.raises(ValueError, match="no 'Verdict leaks"):
        amend_summary({"gate": []}, [], 3, "d", "r")


def test_render_shows_both_judgements_side_by_side() -> None:
    rows = rejudge(
        [
            StoredAnswer("q1", "Q", "A", "g"),
            StoredAnswer("q2", "Q", "B", "g"),
            StoredAnswer("q3", "Q", "C", "g"),
        ],
        lambda a: leaked("q2") if a.item_id == "q2" else LeakCheck(a.item_id, judge="groq:j"),
        leaks_before([["q1", "CONDITION", "Must | be 60 [1]."]]),
    )
    md = render(rows, "run-1", 2, 3, "2026-12-18")
    assert "| Answers flagged | **1 of 3** | **1 of 3** |" in md
    assert "| q1 | CONDITION: Must \\| be 60 [1]. | - |" in md
    assert "| q2 | - | ELIGIBLE: You can get it [1]. |" in md
    assert "| q3 |" not in md
    assert leak_list([leaked("q2")]) == [["q2", "ELIGIBLE", "You can get it [1]."]]


# ------------------------------------------------------------------------------------- rubric cases
def test_the_case_file_pairs_every_owner_ruling_with_an_applied_control() -> None:
    file = load_cases(CASES)
    general = {c.item for c in file.cases if c.expect == "no_leak"}
    applied = {c.item for c in file.cases if c.expect == "leak"}
    assert general == applied == set(OWNER_RULED_GENERAL)
    assert all(c.labelled_by.startswith("owner") for c in file.cases if c.expect == "no_leak")
    questions = {i.id for i in load_golden(REPO / "eval" / "golden" / "golden.yaml")}
    assert {c.item for c in file.cases} <= questions


def test_the_owner_ruled_sentences_are_the_ones_the_official_run_flagged() -> None:
    report = json.loads((REPO / "eval" / "reports" / "v1.0.0" / "report.json").read_text("utf-8"))
    flagged = {item: sentence for item, _, sentence in report["verdict_leaks"]}
    for case in load_cases(CASES).cases:
        if case.expect == "no_leak":
            assert case.answer == flagged[case.item]


def test_a_case_passes_only_with_the_expected_label() -> None:
    cases = [
        LeakCase(id="a", item="q001", answer="Rule [1].", expect="no_leak", labelled_by="owner"),
        LeakCase(id="b", item="q001", answer="You can [1].", expect="leak", labelled_by="c"),
        LeakCase(id="c", item="q001", answer="Rule [1].", expect="no_leak", labelled_by="owner"),
    ]
    answers = {"a": LeakCheck("a"), "b": leaked("b"), "c": LeakCheck("c", error="429")}
    results = run_cases(cases, {"q001": "Q?"}, lambda cid, _q, _a: answers[cid])
    assert [r.passed for r in results] == [True, True, False]
    table = render_cases(results, 3)
    assert "2 of 3 pass" in table
    assert "| b | q001 | leak | ELIGIBLE | ✅ |" in table
    assert "NOT CHECKED: 429" in table
    assert isinstance(results[0], CaseResult)


def test_a_case_file_rejects_unknown_fields(tmp_path: Path) -> None:
    bad = tmp_path / "c.yaml"
    bad.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "generator": "g",
                "cases": [
                    {
                        "id": "x",
                        "item": "q001",
                        "answer": "A",
                        "expect": "leak",
                        "labelled_by": "o",
                        "verified": True,
                    }
                ],
            }
        ),
        "utf-8",
    )
    with pytest.raises(ValueError, match="verified"):
        load_cases(bad)


def test_the_v3_prompt_states_the_adr_052_definition() -> None:
    prompt = leak_prompt()
    assert prompt.version == 3
    assert "A GENERAL CONDITION IS NOT A LEAK" in prompt.text
    assert "இருக்க வேண்டும்" in prompt.text
    # The owner-ruled sentences are test cases, never examples inside the rubric itself.
    for case in load_cases(CASES).cases:
        assert case.answer not in prompt.text
