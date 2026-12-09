"""Phase 06 metrics: abstention, eligibility, citations, golden errors, faithfulness, calibration
and the judge audit. Items are built in memory (invented fixtures, not the golden set); the judge is
a fake LLM."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from brace_evals.calibration import TAUS, CalPoint, CalRow, choose, grid, replay
from brace_evals.errata import Errata, Erratum, load_errata
from brace_evals.faithfulness import (
    FaithCheck,
    check_faithfulness,
    faith_message,
    faith_prompt,
    summarize_faithfulness,
)
from brace_evals.golden import Evidence, GoldenItem
from brace_evals.judge_audit import (
    JudgedClaim,
    agreement,
    cohen_kappa,
    read_rows,
    stratified_sample,
    write_sample,
)
from brace_evals.retrieval import RankedChunk
from brace_evals.scoring import (
    GateRow,
    Observed,
    VerdictCheck,
    abstention,
    at_least,
    at_most,
    citation_precision,
    fact_extraction,
    gate_passed,
    golden_error_rows,
    partition,
    slices,
    verdict_accuracy,
)
from brace_rag.llm import LLM, FakeProvider, Link, ProviderError

REPO = Path(__file__).resolve().parents[3]
QUOTE = "Widows aged 60 and above get Rs.1,200 a month"


def item(item_id: str, expected: str = "answer", **kw: Any) -> GoldenItem:
    data: dict[str, Any] = {
        "id": item_id,
        "question": "q",
        "lang": "en",
        "script": "latin",
        "category": "scheme_info" if expected == "answer" else "out_of_scope",
        "expected_behavior": expected,
        "author": "T",
        "created_on": date(2026, 12, 1),
        "verified": True,
        **kw,
    }
    return GoldenItem.model_construct(**{**GoldenItem.model_construct().__dict__, **data})


def obs(i: GoldenItem, mode: str, reason: str | None = None, **kw: Any) -> Observed:
    return Observed(item=i, mode=mode, reason=reason, **kw)


# --------------------------------------------------------------------------- abstention
def test_abstention_metrics_and_confusion() -> None:
    rows = [
        obs(item("a1"), "answer"),
        obs(item("a2"), "abstain", "LOW_RETRIEVAL_CONFIDENCE"),  # over-abstention
        obs(item("b1", "abstain", expected_reason="OUT_OF_SCOPE"), "abstain", "OUT_OF_SCOPE"),
        obs(item("b2", "abstain"), "answer"),  # harmful
        obs(item("c1", "clarify", expected_reason="MISSING_FACTS"), "abstain", "RULE_UNCLEAR"),
    ]
    a = abstention(rows)
    assert a.n == 5
    assert a.accuracy == pytest.approx(2 / 5)
    assert a.binary == pytest.approx(3 / 5)  # a1, b1, c1 right on answer-vs-not
    assert (a.harmful, a.harmful_n) == (pytest.approx(1 / 3), 3)
    assert (a.over_abstention, a.over_n) == (0.5, 2)
    assert (a.reason_agreement, a.reason_n) == (0.5, 2)
    assert a.confusion["abstain"] == {"answer": 1, "clarify": 0, "abstain": 1}
    assert a.confusion["clarify"]["abstain"] == 1
    assert slices(rows, lambda o: o.item.expected_behavior)["answer"] == (2, 0.5)
    empty = abstention([])
    assert (empty.accuracy, empty.harmful) == (None, None)


def test_golden_errors_and_degraded_rows_never_reach_the_headline() -> None:
    errata = {"e101": erratum("e101")}
    rows = [
        obs(item("a1"), "answer"),
        obs(item("e101"), "abstain", "RULE_UNCLEAR", verdicts={"alpha": "UNKNOWN"}),
        obs(item("d101"), "abstain", "SERVICE_DEGRADED"),
        obs(item("e101x"), "abstain", "SERVICE_DEGRADED"),
    ]
    p = partition(rows, errata)
    assert [o.item.id for o in p.scored] == ["a1"]
    assert [o.item.id for o in p.golden_errors] == ["e101"]
    assert [o.item.id for o in p.degraded] == ["d101", "e101x"]
    (row,) = golden_error_rows(p.golden_errors, errata)
    assert row.matches_corrected
    assert row.actual == "abstain RULE_UNCLEAR (alpha UNKNOWN)"
    assert row.corrected == "abstain RULE_UNCLEAR"
    wrong = golden_error_rows([obs(item("e101"), "answer")], errata)[0]
    assert not wrong.matches_corrected


def erratum(item_id: str) -> Erratum:
    return Erratum(
        id=item_id,
        golden_says="answer, alpha ELIGIBLE",
        correct_behavior="abstain",
        correct_reason="RULE_UNCLEAR",
        correct_verdicts={"alpha": "UNKNOWN"},
        why="The rule cannot decide it.",
    )


def test_the_errata_file_loads_and_lists_the_audit() -> None:
    errata = load_errata(REPO / "eval" / "golden" / "errata.yaml")
    assert sorted(errata.by_id) == ["q047", "q049", "q055", "q056", "q058", "q060", "q072"]
    assert errata.by_id["q072"].correct_behavior == "clarify"
    assert load_errata(REPO / "nope.yaml") == Errata(version=1)


# --------------------------------------------------------------------------- eligibility
def test_verdict_accuracy_and_fact_extraction() -> None:
    checks = [
        VerdictCheck("a", "alpha", "ELIGIBLE", "ELIGIBLE", None),
        VerdictCheck("b", "alpha", "ELIGIBLE", "UNKNOWN", "RULE_UNCLEAR"),
    ]
    assert verdict_accuracy(checks) == 0.5
    assert verdict_accuracy([]) is None
    rows = [
        obs(
            item("a", profile={"age_years": 64, "districts": ["x", "y"]}),
            "answer",
            facts_used={"age_years": 64, "districts": ["y", "x"], "gender": "female"},
        ),
        obs(item("b", profile={"age_years": 30}), "clarify", facts_used={"age_years": 31}),
        obs(item("c"), "answer", facts_used={"age_years": 1}),  # no profile: not counted
    ]
    f = fact_extraction(rows)
    assert (f.correct, f.predicted, f.expected) == (2, 4, 3)
    assert f.precision == 0.5
    assert f.recall == pytest.approx(2 / 3)
    assert f.per_fact["gender"] == {"expected": 0, "predicted": 1, "correct": 0}


def test_citation_precision_counts_cited_chunks_on_answered_items() -> None:
    ev = Evidence(doc_id="doc-a", page=3, quote=QUOTE)
    good = RankedChunk("c1", "doc-a", 3, 3, f"... {QUOTE} ...")
    bad = RankedChunk("c2", "doc-b", 3, 3, QUOTE)
    rows = [
        obs(item("a", gold_evidence=[ev]), "answer", cited=[good, bad]),
        obs(item("b", gold_evidence=[ev]), "abstain", "UNGROUNDED_ANSWER", cited=[bad]),
        obs(item("c"), "answer", cited=[bad]),  # no gold evidence
    ]
    assert citation_precision(rows) == (0.5, 2)
    assert citation_precision([]) == (None, 0)


# --------------------------------------------------------------------------- the gate
def test_gate_rows() -> None:
    assert at_least("R", 0.85, 0.9).passed
    assert at_least("R", 0.85, 0.8).passed is False
    assert at_least("R", 0.85, None).markdown() == "| R | ≥ 0.85 | not measured | - | ✅ |"
    row = at_most("C", 0.02, 0.01, " (9 claims)", required=False)
    assert row.markdown() == "| C | ≤ 0.02 | 0.010 (9 claims) | ✅ | recommended |"
    rows = [at_least("R", 0.85, 0.9), row]
    assert gate_passed(rows) is True
    assert gate_passed([*rows, at_least("F", 0.9, 0.5)]) is False
    assert gate_passed([*rows, GateRow("K", "≥ 0.60", None, None, True)]) is None


# --------------------------------------------------------------------------- faithfulness
def judge(*replies: str | Exception) -> tuple[LLM, FakeProvider]:
    fake = FakeProvider(*replies)
    return LLM((Link("fake", "judge-1", fake),), sleep=lambda _: None), fake


def claims(*labels: str) -> str:
    return json.dumps(
        {
            "claims": [
                {"claim": f"c{i}", "label": lab, "source": "1"} for i, lab in enumerate(labels)
            ]
        }
    )


def test_faithfulness_judge_and_summary() -> None:
    prompt = faith_prompt()
    assert prompt.version >= 1
    for word in ("supported", "unsupported", "contradicted", '"E"'):
        assert word in prompt.text
    message = faith_message(
        "My phone is 9876543210. Who gets it?", [(1, "Widows <get> it.")], "[]", "Widows [1]."
    )
    assert "9876543210" not in message
    assert '<source n="1">\nWidows (get) it.\n</source>' in message
    llm, fake = judge(
        claims("supported", "supported"), claims("supported", "contradicted"), '{"claims": []}'
    )
    # Each answer is its own message (the LLM layer caches replies per message).
    full = check_faithfulness(llm, prompt, "a", message + "a", "gemini:g")
    half = check_faithfulness(llm, prompt, "b", message + "b")
    none = check_faithfulness(llm, prompt, "c", message + "c")
    down = check_faithfulness(judge(ProviderError("HTTP 400"))[0], prompt, "d", message)
    nobody = check_faithfulness(LLM(()), prompt, "e", message)
    assert fake.prompts[0].startswith("<sources>")
    assert (full.score, half.score, none.score, down.score) == (1.0, 0.5, None, None)
    assert none.error == "the judge found no claim"
    assert nobody.error == "no judge of another model family"
    s = summarize_faithfulness([full, half, none, down, nobody])
    assert (s.answers, s.judged, s.unchecked, s.claims) == (5, 2, 3, 4)
    assert s.macro == 0.75
    assert s.micro == 0.75
    assert s.fully_faithful == 0.5
    assert s.contradiction_rate == 0.25
    assert s.contradicted == (("b", "c1"),)
    empty = summarize_faithfulness([FaithCheck("x", error="down")])
    assert (empty.macro, empty.fully_faithful, empty.contradiction_rate) == (None, None, None)


# --------------------------------------------------------------------------- calibration
def cal(item_id: str, expected: str, mode: str, conf: float, reached: bool = True) -> CalRow:
    return CalRow(obs(item(item_id, expected), mode), reached, conf)


def test_replay_only_moves_questions_that_reached_the_tau_check() -> None:
    row = cal("a", "abstain", "answer", 0.3)
    assert replay(row, 0.25).mode == "answer"
    assert (replay(row, 0.35).mode, replay(row, 0.35).reason) == (
        "abstain",
        "LOW_RETRIEVAL_CONFIDENCE",
    )
    early = cal("b", "abstain", "abstain", 0.0, reached=False)
    assert replay(early, 0.6) is early.observed


def test_grid_and_choice() -> None:
    rows = [
        cal("a1", "answer", "answer", 0.50),
        cal("a2", "answer", "answer", 0.40),
        cal("b1", "abstain", "answer", 0.20),  # harmful unless τ > 0.20
        cal("b2", "abstain", "answer", 0.30),  # harmful unless τ > 0.30
    ]
    points = grid({6: rows, 4: rows}, {6: 0.9, 4: 0.5})
    assert len(points) == 2 * len(TAUS)
    best = choose(points, current_k=6)
    assert best is not None
    assert best.final_k == 6  # final_k 4 loses on recall@5 (0.5 < 0.9 - 0.01)
    assert best.accuracy == 1.0
    # Accuracy is 1.0 for 0.30 < τ ≤ 0.40, i.e. τ ∈ {0.325, 0.35, 0.375, 0.40}: the middle one.
    assert best.tau == 0.35
    assert best.harmful == 0.0
    infeasible = [CalPoint(6, 0.1, 2, 0.5, 0.5, 0.0, 0.9)]
    assert choose(infeasible, 6) is None


# --------------------------------------------------------------------------- judge audit
def claim(i: int, label: str, lang: str) -> JudgedClaim:
    return JudgedClaim(f"q{i}", lang, f"claim {i}", label, "1", "answer", "[1] source")


def test_stratified_sample_takes_turns_and_is_deterministic(tmp_path: Path) -> None:
    pool = [
        claim(i, lab, lang)
        for i, (lab, lang) in enumerate(
            [("supported", "en")] * 10 + [("supported", "ta")] * 10 + [("unsupported", "ta")] * 2
        )
    ]
    picked = stratified_sample(pool, 6)
    assert [c.judge_label for c in picked].count("unsupported") == 2
    assert stratified_sample(list(reversed(pool)), 6) == picked
    assert len(stratified_sample(pool, 100)) == 22
    path = tmp_path / "sample-2026-12-09.csv"
    write_sample(path, picked)
    rows = read_rows(path)
    assert rows[0]["human_label"] == ""
    assert rows[0]["sample_id"] == picked[0].sample_id
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")


def test_kappa_and_agreement() -> None:
    assert cohen_kappa([True, False, True, False], [True, False, True, False]) == 1.0
    assert cohen_kappa([True, True], [True, True]) is None  # chance agreement is 1
    assert cohen_kappa([], []) is None
    judge_labels = {"s1": "supported", "s2": "supported", "s3": "unsupported", "s4": "contradicted"}
    human = {
        "s1": "Supported",
        "s2": "unsupported",
        "s3": "contradicted",
        "s4": "contradicted",
        "s5": "supported",
    }
    a = agreement({**judge_labels, "s6": "supported"}, {**human, "s6": "maybe"})
    assert (a.n, a.skipped) == (4, 1)
    assert a.raw == 0.5
    assert a.binary_raw == 0.75
    assert a.kappa == pytest.approx(0.5)
    assert a.accepted is False
    assert ("s2", "supported", "unsupported") in a.disagreements
    assert agreement(judge_labels, {}).kappa is None
