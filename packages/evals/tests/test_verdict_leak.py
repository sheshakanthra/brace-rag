"""The judge-based verdict-leak check. The judge is a fake: no real LLM is called."""

import json

from brace_evals.verdict_leak import (
    LeakCheck,
    check_answer,
    leak_message,
    leak_prompt,
    summarize,
)
from brace_rag.llm import LLM, FakeProvider, Link, ProviderError


def judge(*replies: str | Exception) -> tuple[LLM, FakeProvider]:
    fake = FakeProvider(*replies)
    return LLM((Link("fake", "judge-1", fake),), sleep=lambda _: None), fake


def leaks(*pairs: tuple[str, str]) -> str:
    return json.dumps({"leaks": [{"sentence": s, "says": k} for s, k in pairs]})


def test_the_prompt_is_versioned_and_asks_for_every_kind() -> None:
    prompt = leak_prompt()
    assert prompt.version >= 1
    for kind in ("ELIGIBLE", "NOT_ELIGIBLE", "CONDITION", "APPROVAL"):
        assert kind in prompt.text


def test_a_leak_is_found_and_counted() -> None:
    llm, fake = judge(leaks(("In your case you can get it [1].", "ELIGIBLE")))
    check = check_answer(llm, leak_prompt(), "q1", "Can my mother get it?", "In your case ... [1].")
    assert check.leaked
    assert check.judge == "fake:judge-1"
    assert "<answer>\nIn your case ... [1].\n</answer>" in fake.prompts[0]


def test_a_clean_answer() -> None:
    llm, _ = judge('{"leaks": []}')
    check = check_answer(llm, leak_prompt(), "q2", "Who can apply?", "Widows can apply [1].")
    assert not check.leaked
    assert check.error is None


def test_personal_data_never_reaches_the_judge() -> None:
    message = leak_message("My phone is 9876543210, can I get it?", "Widows can apply [1].")
    assert "9876543210" not in message


def test_a_judge_failure_is_not_clean() -> None:
    llm, _ = judge(ProviderError("HTTP 400"))
    check = check_answer(llm, leak_prompt(), "q3", "Q", "A [1].")
    assert check.error is not None
    summary = summarize([check])
    assert (summary.unchecked, summary.passed) == (1, False)
    assert "1 not checked" in summary.gate_row()


def test_summary_and_gate_row() -> None:
    clean = LeakCheck("a")
    llm, _ = judge(
        leaks(("You will surely get it.", "APPROVAL"), ("You are 64, so yes.", "CONDITION"))
    )
    leaky = check_answer(llm, leak_prompt(), "b", "Q", "A")
    summary = summarize([clean, leaky])
    assert (summary.answers, summary.leaked, summary.unchecked) == (2, 1, 0)
    assert summary.by_kind == {"APPROVAL": 1, "CONDITION": 1}
    assert not summary.passed
    assert summary.gate_row().endswith("| 1 of 2 | ❌ | ✅ |")
    assert summarize([clean]).gate_row().endswith("| 0 of 1 | ✅ | ✅ |")
