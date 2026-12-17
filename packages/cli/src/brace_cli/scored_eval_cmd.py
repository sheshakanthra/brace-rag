"""``brace eval full | calibrate | judge-sample | judge-agreement`` (PHASE-06 06.3-06.9).

``eval full`` runs the real pipeline on every verified item of a split, in chat mode (the simulated
user taps nothing: only auto-accepted facts reach the engine, docs/06 §6), and scores it:
retrieval, abstention, eligibility (wizard and chat mode), faithfulness and verdict leaks (judge),
citation precision, latency, tokens and cache use. Items in ``eval/golden/errata.yaml`` are scored
separately as golden errors. ``SERVICE_DEGRADED`` items are re-run once and, if still degraded,
reported as invalid and never counted.

Eval runs use a *patient* LLM policy: a busy provider is asked again with backoff for up to
``LLM_EVAL_PATIENCE_S`` (60 s) per question, with the 20 s request timeout, before the chain moves
on. The live API keeps failing over at once. Replies are cached in ``eval/cache/``.
"""

import asyncio
import json
import re
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import typer
from qdrant_client import QdrantClient

from brace_api.ask import to_response
from brace_api.eligibility import EligibilityService
from brace_api.runtime import AskRuntime
from brace_api.schemas import AskResponse
from brace_cli import runtime
from brace_cli.answer_eval_cmd import _service, pick_items
from brace_cli.eval_cmd import EVAL_K, RootOption, _golden_items, _pct, _provenance, _write_json
from brace_cli.golden_cmd import _split_config, load_known
from brace_cli.paths import RepoPaths, today_ist
from brace_engine.evaluator import evaluate_rule
from brace_engine.facts import validate_facts
from brace_evals.bakeoff import to_ranked
from brace_evals.calibration import FINAL_KS, TAUS, CalPoint, CalRow, choose, grid
from brace_evals.errata import Erratum, load_errata
from brace_evals.faithfulness import (
    FaithCheck,
    check_faithfulness,
    faith_message,
    faith_prompt,
    summarize_faithfulness,
)
from brace_evals.golden import GoldenItem
from brace_evals.judge_audit import (
    KAPPA_TARGET,
    Agreement,
    JudgedClaim,
    agreement,
    read_rows,
    stratified_sample,
    write_sample,
)
from brace_evals.provenance import git_head
from brace_evals.retrieval import RankedChunk, RetrievalReport, evaluate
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
    same_value,
    slices,
    verdict_accuracy,
)
from brace_evals.stats import SplitConfig, is_cross_lingual, split_of
from brace_evals.verdict_leak import LeakCheck, check_answer, leak_prompt, summarize
from brace_rag.answer.coverage import corpus_coverage, thin_in_corpus
from brace_rag.answer.generate import engine_json
from brace_rag.answer.pipeline import AnswerPipeline, AskInput, Outcome
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.config import Thresholds, load_lexicons, load_thresholds
from brace_rag.index.embed import DEFAULT_MODEL, Embedder
from brace_rag.index.qdrant_store import alias_target, scroll_all, version_from_name
from brace_rag.llm import LLM, CallRecord, LLMSettings, LLMStore, Patience, load_prompt
from brace_rag.llm.client import model_family
from brace_rag.retrieve.hybrid import Retriever
from brace_rag.yamlio import write_text_atomic

WORST_N = 10
VERDICT_TEXT = {True: "✅ PASS", False: "❌ FAIL", None: "- incomplete"}
N_TEST_MIN = 60
PROMPTS = ("understand", "answer", "judge_faithfulness", "judge_verdict_leak")


# --------------------------------------------------------------------------- running
@dataclass(frozen=True, slots=True)
class ItemRun:
    """One question and what the pipeline did with it."""

    item: GoldenItem
    outcome: Outcome
    response: AskResponse
    attempts: int = 1
    calls: tuple[CallRecord, ...] = ()  # every LLM call made for this question
    auto_facts: Mapping[str, object] = field(default_factory=dict)  # turn 1, nothing confirmed
    confirmed: Mapping[str, object] = field(default_factory=dict)  # turn 2: what the user tapped

    @property
    def understood_by(self) -> str:
        """``provider:model`` that understood the question, or ``heuristic``."""
        for c in self.calls:
            if c.prompt.startswith("understand@") and c.outcome in ("ok", "cached"):
                return f"{c.provider}:{c.model}"
        return "heuristic"

    @property
    def answered_by(self) -> str:
        """``provider:model`` that wrote the shown answer (``-`` when nothing was shown)."""
        return self.outcome.trace.models[-1] if self.outcome.mode == "answer" else "-"


# A provider has run dry when it says the daily quota is used up, or our own daily budget is.
DRY_ERRORS = ("daily budget used up", "HTTP 429")


class ProviderDryError(RuntimeError):
    """``--stop-if-dry``: the provider ran out mid-run and another one answered instead."""


def dry_check(provider: str) -> Callable[[ItemRun], str | None]:
    """A check for :func:`run_items`: a message when ``provider`` ran dry on this question and
    another provider's reply was used instead (a 429 that the patience waited out is fine)."""

    def check(run: ItemRun) -> str | None:
        dry = [
            c
            for c in run.calls
            if c.provider == provider
            and c.outcome == "error"
            and (c.error or "").startswith(DRY_ERRORS)
        ]
        other = [c for c in run.calls if c.provider != provider and c.outcome in ("ok", "cached")]
        if dry and other:
            return (
                f"{run.item.id}: {provider} ran dry ({dry[-1].error}) and "
                f"{other[0].provider}:{other[0].model} answered instead"
            )
        return None

    return check


@dataclass(slots=True)
class CallLog:
    """Every LLM call of a run (counts, tokens, cache), never any content."""

    records: list[CallRecord]

    def __call__(self, record: CallRecord) -> None:
        self.records.append(record)

    def cache_hit_rate(self) -> float | None:
        """Cached replies / replies (failed calls excluded)."""
        done = [r for r in self.records if r.outcome in ("ok", "cached")]
        return sum(r.outcome == "cached" for r in done) / len(done) if done else None

    def tokens(self) -> dict[str, dict[str, int]]:
        """Tokens and calls per ``provider:model`` (fresh replies only)."""
        out: dict[str, Counter[str]] = {}
        for r in self.records:
            c = out.setdefault(f"{r.provider}:{r.model}", Counter())
            c[r.outcome] += 1
            c["tokens_in"] += r.tokens_in or 0
            c["tokens_out"] += r.tokens_out or 0
        return {k: dict(v) for k, v in sorted(out.items())}


def eval_settings() -> LLMSettings:  # pragma: no cover - reads the environment
    """LLM settings from the environment and ``.env`` (never printed)."""
    return LLMSettings()


@dataclass(slots=True)
class EvalLLMs:
    """The three chains of an eval run, sharing one patience budget per question."""

    understand: LLM
    generate: LLM
    judge: LLM
    patience: Patience
    log: CallLog


def make_eval_llms(paths: RepoPaths, scope: str, fresh: bool = False) -> EvalLLMs:
    """Patient chains with the long request timeout (eval runs only)."""
    settings = eval_settings()
    patience = Patience(settings.llm_eval_patience_s)
    log = CallLog([])

    def make(task: Any, task_scope: str = "") -> LLM:
        return runtime.make_llm(
            task,
            paths,
            scope=task_scope,
            fresh=fresh,
            on_call=log,
            patience=patience,
            timeout_s=settings.llm_timeout_s,
        )

    return EvalLLMs(make("understand"), make("generate", scope), make("judge"), patience, log)


@contextmanager
def open_pipeline(
    paths: RepoPaths,
    service: EligibilityService,
    client: QdrantClient,
    thresholds: Thresholds,
    embedder: Embedder,
    llms: Callable[[str], EvalLLMs],
) -> Iterator[tuple[AnswerPipeline, AskRuntime, EvalLLMs, str]]:
    """The answer pipeline as the API builds it, with eval chains."""
    index = alias_target(client) or ""
    corpus = version_from_name(index)
    coverage = corpus_coverage(
        (r.payload or {} for r in scroll_all(client, index)) if index else (),
        SchemeResolver(service.book.registry),
    )
    thin = thin_in_corpus(coverage, thresholds.generation.thin_scheme_tokens)
    chains = llms(f"{corpus}|{service.book.ruleset.version}")
    pipeline = AnswerPipeline(
        book=service.book,
        docs=service.docs,
        retriever=Retriever(client, embedder, thresholds.retrieval),
        understand_llm=chains.understand,
        generate_llm=chains.generate,
        thresholds=thresholds,
        lexicons=load_lexicons(paths.thresholds.parent),
        corpus_version=corpus,
        thin_schemes=thin,
    )
    yield pipeline, AskRuntime(pipeline, lambda _: None, index), chains, index


def run_items(
    items: Sequence[GoldenItem],
    service: EligibilityService,
    ask: AskRuntime,
    patience: Patience,
    log: CallLog | None = None,
    check: Callable[[ItemRun], str | None] | None = None,
) -> list[ItemRun]:
    """Ask every question in chat mode; re-ask the ``SERVICE_DEGRADED`` ones once at the end.
    ``check`` may stop the run after any question (raises :class:`ProviderDryError`)."""

    async def one(item: GoldenItem, attempts: int) -> ItemRun:
        patience.start()
        first = len(log.records) if log is not None else 0
        outcome = await ask.pipeline.ask(AskInput(item.question, today_ist()))
        auto = dict(outcome.facts_used)
        confirm = confirmable(outcome.proposed_facts, item.profile)
        if confirm:  # the user taps "yes" on the proposals that match what they said
            patience.start()
            outcome = await ask.pipeline.ask(
                AskInput(item.question, today_ist(), facts=confirm)  # type: ignore[arg-type]
            )
        response = to_response(outcome, service, ask, trace_id=f"eval-{item.id}")
        calls = tuple(log.records[first:]) if log is not None else ()
        run = ItemRun(item, outcome, response, attempts, calls, auto, confirm)
        typer.echo(
            f"{item.id}: {outcome.mode} {outcome.reason or ''} "
            f"[{run.understood_by} / {run.answered_by}]"
            + (f" confirmed {sorted(confirm)}" if confirm else ""),
            err=True,
        )
        problem = check(run) if check is not None else None
        if problem is not None:
            raise ProviderDryError(problem)
        return run

    async def all_items() -> list[ItemRun]:
        runs = [await one(item, 1) for item in items]
        for i, r in enumerate(runs):
            if r.outcome.reason == "SERVICE_DEGRADED":
                typer.echo(f"{r.item.id}: degraded, asking once more", err=True)
                runs[i] = await one(r.item, 2)
        return runs

    return asyncio.run(all_items())


def confirmable(proposed: Mapping[str, object], profile: Mapping[str, object]) -> dict[str, object]:
    """The simulated user (docs/06 §6) confirms a proposed fact only when it matches what they
    said: the item's ``profile``. Wrong proposals, or ones not in the profile, stay unconfirmed."""
    return {
        fact: profile[fact]
        for fact, value in proposed.items()
        if fact in profile and same_value(profile[fact], value)
    }


def observed(run: ItemRun) -> Observed:
    """The scoring view of a run."""
    o = run.outcome
    return Observed(
        item=run.item,
        mode=o.mode,
        reason=o.reason,
        verdicts={r.scheme_id: r.verdict for r in o.results},
        facts_used=dict(run.auto_facts),  # extraction is scored on turn 1 (auto-accepted only)
        cited=[
            RankedChunk(c.chunk_id, c.doc_id, c.page_start, c.page_end, c.text) for c in o.citations
        ],
        timings_ms=dict(o.trace.timings_ms),
    )


# --------------------------------------------------------------------------- judging
def _generator(run: ItemRun) -> str:
    return run.outcome.trace.models[-1] if run.outcome.trace.models else ""


def judge_for(judge: LLM, generator: str) -> LLM:
    """The judge chain without the generator's model family."""
    family = model_family(generator.partition(":")[2] or generator)
    return judge.excluding(family) if family in judge.families else judge


def judge_runs(
    runs: Sequence[ItemRun],
    judge: LLM,
    service: EligibilityService,
    patience: Patience | None = None,
) -> tuple[list[FaithCheck], list[LeakCheck]]:
    """Faithfulness and verdict leaks for every answer. Each answer gets the full patience again
    (Groq's per-minute limits are waited out instead of falling to a weaker judge)."""
    fp, lp = faith_prompt(), leak_prompt()
    facts = service.book.ruleset.facts
    faith: list[FaithCheck] = []
    leaks: list[LeakCheck] = []
    for r in runs:
        if r.outcome.mode != "answer":
            continue
        gen = _generator(r)
        llm = judge_for(judge, gen)
        o = r.outcome
        message = faith_message(
            r.item.question,
            [(s.n, s.text) for s in o.context],
            engine_json(o.results, facts),
            o.answer_md,
        )
        if patience is not None:
            patience.start()
        faith.append(check_faithfulness(llm, fp, r.item.id, message, gen))
        if patience is not None:
            patience.start()
        leaks.append(check_answer(llm, lp, r.item.id, r.item.question, o.answer_md))
        typer.echo(f"{r.item.id}: judged", err=True)
    return faith, leaks


# --------------------------------------------------------------------------- eligibility
def wizard_checks(
    items: Sequence[GoldenItem],
    service: EligibilityService,
    errata: Mapping[str, Erratum],
) -> tuple[list[VerdictCheck], list[VerdictCheck]]:
    """docs/06 §5.4 wizard mode: profile → engine. (headline checks, golden-error checks against
    the corrected expectation)."""
    ruleset = service.book.ruleset
    rules = {r.scheme_id: r for r in ruleset.rules}
    head: list[VerdictCheck] = []
    errs: list[VerdictCheck] = []
    for item in items:
        expected = errata[item.id].correct_verdicts if item.id in errata else item.expected_verdicts
        facts, _ = validate_facts(ruleset.facts, item.profile)
        for scheme_id, want in sorted(expected.items()):
            rule = rules.get(scheme_id)
            result = None if rule is None else evaluate_rule(rule, ruleset, facts, item.created_on)
            check = VerdictCheck(
                item.id,
                scheme_id,
                want,
                "NO_RULE" if result is None else result.verdict,
                None if result is None else result.reason_code,
            )
            (errs if item.id in errata else head).append(check)
    return head, errs


# --------------------------------------------------------------------------- retrieval
def retrieval_report(
    items: Sequence[GoldenItem],
    split: str,
    split_cfg: SplitConfig,
    doc_langs: Mapping[str, str],
    retriever: Retriever,
    resolver: SchemeResolver,
    thresholds: Thresholds,
    k: int = EVAL_K,
) -> RetrievalReport:
    """docs/06 §5.1, exactly as ``brace eval retrieval`` (question only, no LLM variants)."""
    cfg = thresholds.retrieval

    def search(q: str) -> Any:
        ids, conf = resolver.confident_ids(q, cfg.scheme_filter_min_confidence)
        res = retriever.search(q, scheme_ids=ids, scheme_confidence=conf, k=k)
        return [to_ranked(c) for c in res.fused], [to_ranked(c) for c in res.final], res.confidence

    return evaluate(items, split, split_cfg, doc_langs, search)


# --------------------------------------------------------------------------- the report
def _ids(rows: Sequence[Observed]) -> str:
    return ", ".join(r.item.id for r in rows) or "none"


def _f(x: float | None, digits: int = 3) -> str:
    return "n/a" if x is None else f"{x:.{digits}f}"


def latest_agreement(paths: RepoPaths) -> tuple[Agreement | None, str]:
    """κ from the newest ``labels-<date>.csv`` and its sample, if the human has labelled one."""
    audit = paths.root / "eval" / "judge_audit"
    labels = sorted(audit.glob("labels-*.csv"))
    if not labels:
        return None, "no human labels yet (eval/judge_audit/labels-<date>.csv)"
    label_file = labels[-1]
    sample_file = audit / label_file.name.replace("labels-", "sample-")
    if not sample_file.exists():
        return None, f"{label_file.name} has no matching sample file"
    judge = {r["sample_id"]: r["judge_label"] for r in read_rows(sample_file)}
    human = {r["sample_id"]: r.get("human_label", "") for r in read_rows(label_file)}
    return agreement(judge, human), label_file.name


def gate_rows(
    retrieval: RetrievalReport,
    abst: Any,
    faith: Any,
    wizard: Sequence[VerdictCheck],
    leak_summary: Any,
    kappa: Agreement | None,
) -> list[GateRow]:
    """docs/06 §8 in order."""
    post = retrieval.overall["post"]
    by_lang = retrieval.slices.get("lang", {})
    ta = by_lang.get("ta", {}).get("post", {}).get("recall@5")
    en = by_lang.get("en", {}).get("post", {}).get("recall@5")
    gap = None if ta is None or en is None else abs(en - ta)
    wiz = verdict_accuracy(wizard)
    leak_row = GateRow(
        "Verdict leaks (judge, every answer)",
        "= 0",
        float(leak_summary.leaked),
        leak_summary.passed,
        True,
        f"{leak_summary.leaked} of {leak_summary.answers}"
        + (f", {leak_summary.unchecked} not checked" if leak_summary.unchecked else ""),
    )
    return [
        at_least("Recall@5", 0.85, post["recall@5"], f" (N={retrieval.n})"),
        at_least("Faithfulness (macro)", 0.90, faith.macro, f" (N={faith.judged})"),
        at_least("Fully faithful rate", 0.80, faith.fully_faithful, f" (N={faith.judged})"),
        at_least("Abstention accuracy (3-class)", 0.85, abst.accuracy, f" (N={abst.n})"),
        at_most("Harmful-answer rate", 0.05, abst.harmful, f" (N={abst.harmful_n})"),
        GateRow(
            "Verdict accuracy (wizard mode)",
            "= 1.00",
            wiz,
            None if wiz is None else wiz == 1.0,
            True,
            "" if wiz is None else f"{wiz:.3f} (N={len(wizard)})",
        ),
        leak_row,
        at_least(
            "Judge κ vs human",
            KAPPA_TARGET,
            None if kappa is None else kappa.kappa,
            "" if kappa is None else f" (N={kappa.n})",
        ),
        at_most("Tamil - English recall@5 gap", 0.10, gap),
        at_most(
            "Contradiction rate",
            0.02,
            faith.contradiction_rate,
            f" ({faith.claims} claims)",
            required=False,
        ),
    ]


def _worst(
    scored: Sequence[ItemRun],
    faith: Mapping[str, FaithCheck],
    leaks: Mapping[str, LeakCheck],
) -> list[tuple[float, str, ItemRun]]:
    """The worst cases, most harmful first."""
    ranked: list[tuple[float, str, ItemRun]] = []
    for r in scored:
        item, o = r.item, r.outcome
        score, why = 0.0, []
        if o.mode == "answer" and item.expected_behavior != "answer":
            score, why = (
                score + 100,
                [*why, f"harmful: answered, expected {item.expected_behavior}"],
            )
        f = faith.get(item.id)
        if f is not None and f.count("contradicted"):
            score, why = score + 90, [*why, f"{f.count('contradicted')} contradicted claim(s)"]
        lk = leaks.get(item.id)
        if lk is not None and (lk.leaked or lk.error):
            score, why = score + 85, [*why, "verdict leak" if lk.leaked else "leak not checked"]
        if f is not None and f.score is not None and f.score < 1.0:
            score, why = score + 50 + (1 - f.score) * 20, [*why, f"faithfulness {f.score:.2f}"]
        wrong = {
            s: v
            for s, v in item.expected_verdicts.items()
            if {x.scheme_id: x.verdict for x in o.results}.get(s, "none") != v
        }
        if wrong and o.mode != "abstain":
            score, why = score + 60, [*why, f"chat verdicts differ: expected {wrong}"]
        if o.mode != "answer" and item.expected_behavior == "answer":
            score, why = score + 40, [*why, f"over-abstention: {o.mode} {o.reason}"]
        elif o.mode != item.expected_behavior and item.expected_behavior != "answer":
            score, why = (
                score + 30,
                [*why, f"{o.mode} {o.reason or ''}, expected {item.expected_behavior}"],
            )
        elif item.expected_reason and o.reason != item.expected_reason:
            score, why = score + 10, [*why, f"reason {o.reason}, expected {item.expected_reason}"]
        if score:
            ranked.append((score, "; ".join(why), r))
    return sorted(ranked, key=lambda t: (-t[0], t[2].item.id))[:WORST_N]


def _trace_lines(r: ItemRun, faith: FaithCheck | None, leak: LeakCheck | None) -> list[str]:
    o, t = r.outcome, r.outcome.trace
    guards = " → ".join("+".join(g) or "ok" for g in t.guards) or "not reached"
    lines = [
        f"**Q:** {r.item.question}",
        "",
        f"- expected: {r.item.expected_behavior} {r.item.expected_reason or ''} "
        f"{r.item.expected_verdicts or ''}; got: {o.mode} {o.reason or ''}",
        f"- intent {t.intent} by {t.understood_by}"
        f"{f' (model said {t.intent_was}; names nobody)' if t.intent_was else ''}; "
        f"schemes {', '.join(t.targets) or 'none'}; "
        f"confidence {_f(t.confidence, 2)}; guards {guards}; models {', '.join(t.models) or '-'}",
        f"- verdicts: {', '.join(f'{x.scheme_id} {x.verdict}' for x in o.results) or 'none'}; "
        f"facts used: {dict(o.facts_used) or 'none'}; "
        f"to confirm: {dict(o.proposed_facts) or 'none'}",
    ]
    if o.answer_md:
        lines += ["", "> " + o.answer_md.replace("\n", "\n> ")]
    lines += [f"- [{c.n}] {c.doc_id} p.{c.page_start}" for c in o.citations]
    if faith is not None:
        lines += [
            f"- judge ({faith.judge or faith.error}): {c.label} [{c.source}]: {c.claim}"
            for c in faith.claims
            if c.label != "supported"
        ]
    if leak is not None:
        lines += [f"- leak {x.says}: {x.sentence}" for x in leak.leaks]
    for i, draft in enumerate(o.rejected, 1):
        lines += ["", f"- rejected draft {i}: {'; '.join(draft.problems)}"]
        lines += ["  > " + draft.answer_md.replace("\n", "\n  > ")]
    return [*lines, ""]


def render_report(ctx: dict[str, Any]) -> tuple[str, str, str]:
    """(report.md, worst_cases.md, answers.md)."""
    gate: list[GateRow] = ctx["gate"]
    abst = ctx["abstention"]
    faith = ctx["faith"]
    retr: RetrievalReport = ctx["retrieval"]
    part = ctx["partition"]
    verdict = gate_passed(gate)
    title = f"# Eval report: {ctx['split']} split ({ctx['run_id']})"
    lines = [
        title,
        "",
        ctx["banner"],
        "",
        "## Ship gate (docs/06 §8)",
        "",
        "| Metric | Target | Result | Pass | Required |",
        "|---|---|---|---|---|",
        *(g.markdown() for g in gate),
        f"| Excluded from every row above | - | {len(part.golden_errors)} golden errata "
        f"({_ids(part.golden_errors)}); {len(part.degraded)} SERVICE_DEGRADED "
        f"({_ids(part.degraded)}); of {ctx['n_items']} items | - | - |",
        "",
        f"**Verdict: {VERDICT_TEXT[verdict]}** "
        f"(required rows; N = {abst.n} scored items"
        + (f", below the N ≥ {N_TEST_MIN} the gate asks for" if abst.n < N_TEST_MIN else "")
        + ").",
        "",
        "## What was counted",
        "",
        f"- Items in the split (verified, not examples): {ctx['n_items']}.",
        f"- Scored (headline): {len(part.scored)}.",
        f"- **Golden errata** (eval/golden/errata.yaml, scored separately below): "
        f"{len(part.golden_errors)} ({_ids(part.golden_errors)}).",
        f"- **SERVICE_DEGRADED** after one re-run (invalid, not counted): {len(part.degraded)} "
        f"({_ids(part.degraded)}).",
        "",
        *errata_section(ctx),
        *providers_section(ctx),
        "## Abstention (§5.3)",
        "",
        f"3-class accuracy {_f(abst.accuracy)}, binary {_f(abst.binary)}, harmful-answer rate "
        f"{_f(abst.harmful)} (N={abst.harmful_n}), over-abstention {_f(abst.over_abstention)} "
        f"(N={abst.over_n}), reason-code agreement {_f(abst.reason_agreement)} "
        f"(N={abst.reason_n}).",
        "",
        "| expected ↓ / actual → | answer | clarify | abstain |",
        "|---|---|---|---|",
        *(
            f"| {e} | {abst.confusion[e]['answer']} | {abst.confusion[e]['clarify']} "
            f"| {abst.confusion[e]['abstain']} |"
            for e in ("answer", "clarify", "abstain")
        ),
        "",
    ]
    for name, data in ctx["abstention_slices"].items():
        lines += [f"| {name} | N | accuracy |", "|---|---|---|"]
        lines += [f"| {k} | {n} | {_f(a)} |" for k, (n, a) in data.items()]
        lines.append("")
    lines += [
        "## Faithfulness (§5.2)",
        "",
        f"Answers {faith.answers}, judged {faith.judged}, unchecked {faith.unchecked}; claims "
        f"{faith.claims}. Macro {_f(faith.macro)}, micro {_f(faith.micro)}, fully faithful "
        f"{_f(faith.fully_faithful)}, contradiction rate {_f(faith.contradiction_rate)}.",
        "",
        "| lang | N judged | macro | fully faithful |",
        "|---|---|---|---|",
        *(
            f"| {lang} | {s.judged} | {_f(s.macro)} | {_f(s.fully_faithful)} |"
            for lang, s in ctx["faith_by_lang"].items()
        ),
        "",
        "Every contradicted claim:",
        "",
        *([f"- {i}: {c}" for i, c in faith.contradicted] or ["- none"]),
        "",
        f"Judges: {', '.join(ctx['judges']) or 'none'} (never the generator's model family).",
        "",
        "## Verdict leaks (§5.4)",
        "",
        *([f"- {i}: {k}: {s}" for i, k, s in ctx["leak_list"]] or ["- none"]),
        "",
        "## Eligibility (§5.4)",
        "",
        f"Wizard mode (profile → engine): {_f(verdict_accuracy(ctx['wizard']))} "
        f"(N={len(ctx['wizard'])} item x scheme pairs).",
        "",
        *[
            f"- ❌ {c.item_id} {c.scheme_id}: expected {c.expected}, engine {c.actual} "
            f"({c.reason_code})"
            for c in ctx["wizard"]
            if not c.ok
        ],
        "",
        f"Chat mode fact extraction (auto-accepted facts vs profile): precision "
        f"{_f(ctx['facts'].precision)} ({ctx['facts'].correct}/{ctx['facts'].predicted}), recall "
        f"{_f(ctx['facts'].recall)} ({ctx['facts'].correct}/{ctx['facts'].expected}).",
        "",
        "| fact | expected | predicted | correct |",
        "|---|---|---|---|",
        *(
            f"| {f} | {c['expected']} | {c['predicted']} | {c['correct']} |"
            for f, c in ctx["facts"].per_fact.items()
        ),
        "",
        "## Retrieval (§5.1, question only, no LLM)",
        "",
        f"N={retr.n}. Post: recall@5 {_f(retr.overall['post']['recall@5'])}, hit@5 "
        f"{_f(retr.overall['post']['hit@5'])}, mrr@10 {_f(retr.overall['post']['mrr@10'])}, "
        f"ndcg@10 {_f(retr.overall['post']['ndcg@10'])}. Pre (fused) recall@5 "
        f"{_f(retr.overall['pre']['recall@5'])}.",
        "",
        "| slice | value | N | recall@5 | hit@5 | mrr@10 |",
        "|---|---|---|---|---|---|",
        *(
            f"| {name} | {value} | {s['n']} | {_f(s['post']['recall@5'])} "
            f"| {_f(s['post']['hit@5'])} | {_f(s['post']['mrr@10'])} |"
            for name, group in retr.slices.items()
            for value, s in group.items()
        ),
        "",
        "## Secondary (§5.5)",
        "",
        f"Citation precision {_f(ctx['citation'][0])} ({ctx['citation'][1]} cited chunks on "
        "answered items with gold evidence).",
        "",
        "| stage | p50 ms | p95 ms |",
        "|---|---|---|",
        *(f"| {k} | {v[0]:.0f} | {v[1]:.0f} |" for k, v in ctx["latency"].items()),
        "",
        "Latency is measured under the **patient eval policy** (retries with backoff, 20 s "
        "timeouts) and cached replies, so it is not the live API's latency.",
        "",
        "| provider:model | ok | cached | error | invalid | tokens in | tokens out |",
        "|---|---|---|---|---|---|---|",
        *(
            f"| {m} | {c.get('ok', 0)} | {c.get('cached', 0)} | {c.get('error', 0)} "
            f"| {c.get('invalid', 0)} | {c.get('tokens_in', 0)} | {c.get('tokens_out', 0)} |"
            for m, c in ctx["tokens"].items()
        ),
        "",
        f"LLM cache hit rate {_f(ctx['cache_hit_rate'])}. **Cost: ₹0** (free tiers and local "
        "models only).",
        "",
        "## Versions",
        "",
        *(f"- {k}: {v}" for k, v in ctx["provenance"].items()),
        "",
    ]
    worst = [f"# The {WORST_N} worst cases ({ctx['split']}, {ctx['run_id']})", ""]
    for score, why, r in ctx["worst"]:
        worst += [f"## {r.item.id} ({r.item.lang}, {r.item.category}): {why} [{score:.0f}]", ""]
        worst += _trace_lines(
            r, ctx["faith_by_id"].get(r.item.id), ctx["leak_by_id"].get(r.item.id)
        )
    answers = [f"# Every answer ({ctx['split']}, {ctx['run_id']})", ""]
    for r in ctx["runs"]:
        answers += [f"## {r.item.id} ({r.item.lang}, {r.item.category})", ""]
        answers += _trace_lines(
            r, ctx["faith_by_id"].get(r.item.id), ctx["leak_by_id"].get(r.item.id)
        )
    return "\n".join(lines), "\n".join(worst), "\n".join(answers)


def provider_shares(runs: Sequence[ItemRun]) -> dict[str, dict[str, int]]:
    """Answers and understandings per provider (``provider:model``)."""
    answers = Counter(r.answered_by for r in runs if r.answered_by != "-")
    understood = Counter(r.understood_by for r in runs)
    return {"answers": dict(answers), "understanding": dict(understood)}


def providers_section(ctx: dict[str, Any]) -> list[str]:
    """Who answered: shares per provider, then every item with its models."""
    runs: Sequence[ItemRun] = ctx["runs"]
    shares = provider_shares(runs)
    n_answers = sum(shares["answers"].values())
    lines = [
        "## Who answered (every item, golden errata included)",
        "",
        "| model | answers shown | share of answers | questions understood |",
        "|---|---|---|---|",
    ]
    for model in sorted(set(shares["answers"]) | set(shares["understanding"])):
        a = shares["answers"].get(model, 0)
        share = f"{a / n_answers:.0%}" if n_answers else "-"
        lines.append(f"| {model} | {a} | {share} | {shares['understanding'].get(model, 0)} |")
    lines += [
        "",
        "| item | lang | category | expected | got | understood by | answered by |",
        "|---|---|---|---|---|---|---|",
        *(
            f"| {r.item.id} | {r.item.lang} | {r.item.category} | {r.item.expected_behavior} "
            f"| {r.outcome.mode} {r.outcome.reason or ''} | {r.understood_by} | {r.answered_by} |"
            for r in runs
        ),
        "",
    ]
    return lines


def errata_section(ctx: dict[str, Any]) -> list[str]:
    """The golden errata: what the system actually did, against the golden item and the
    corrected expectation. Never part of a headline number."""
    wizard: dict[str, list[VerdictCheck]] = {}
    for c in ctx["wizard_errata"]:
        wizard.setdefault(c.item_id, []).append(c)
    faith: Mapping[str, FaithCheck] = ctx["faith_by_id"]
    leaks: Mapping[str, LeakCheck] = ctx["leak_by_id"]
    lines = [
        "## Golden errata (excluded from every headline number)",
        "",
        "Items the human's audit found wrong (`eval/golden/errata.yaml`); `golden.yaml` is "
        "unchanged. "
        "Chat mode is the full pipeline with no facts tapped; wizard mode is the item's profile "
        "straight into the engine.",
        "",
        "| item | golden says | corrected expectation | chat mode (actual) | wizard mode (engine) "
        "| judges | matches corrected |",
        "|---|---|---|---|---|---|---|",
    ]
    for g in ctx["golden_errors"]:
        wiz = "; ".join(
            f"{c.scheme_id} {c.actual} ({c.reason_code or '-'})" for c in wizard.get(g.item_id, [])
        )
        f, lk = faith.get(g.item_id), leaks.get(g.item_id)
        judged = []
        if f is not None:
            judged.append(f"faithfulness {_f(f.score, 2)}" if f.error is None else "not judged")
        if lk is not None:
            judged.append("verdict leak" if lk.leaked else "no leak" if lk.error is None else "")
        lines.append(
            f"| {g.item_id} | {g.golden_says} | {g.corrected} | {g.actual} | {wiz or '-'} "
            f"| {', '.join(x for x in judged if x) or '-'} "
            f"| {'✅' if g.matches_corrected else '❌'} |"
        )
    if not ctx["golden_errors"]:
        lines.append("| none in this split | | | | | | |")
    return [*lines, ""]


def _split_items(
    paths: RepoPaths, split: str
) -> tuple[list[GoldenItem], SplitConfig, Mapping[str, Erratum]]:
    split_cfg = _split_config(paths) or SplitConfig(13, 0.4)
    _, items = _golden_items(paths)
    chosen = [
        i
        for i in items
        if not i.example and i.verified and (split == "all" or split_of(i.id, split_cfg) == split)
    ]
    return chosen, split_cfg, load_errata(paths.root / "eval" / "golden" / "errata.yaml").by_id


def full(
    split: Annotated[str, typer.Option(help="dev | test (test needs --official)")] = "dev",
    official: Annotated[
        bool, typer.Option(help="Required for --split test: the one official run of a phase.")
    ] = False,
    limit: Annotated[int, typer.Option(help="Only N questions (a smoke run; 0 = all).")] = 0,
    ids: Annotated[str, typer.Option(help="Comma-separated item ids (a smoke run).")] = "",
    fresh: Annotated[bool, typer.Option(help="Ask the LLMs even when a reply is cached.")] = False,
    stop_if_dry: Annotated[
        str,
        typer.Option(
            help="Stop (exit 3) when this provider runs out of daily quota or budget and another "
            "one answers instead, e.g. gemini for the official run. Also refuses to start with "
            "less than 2 requests per question left in its budget."
        ),
    ] = "",
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
) -> None:
    """Run and score the full pipeline on a split (docs/06 §5, §8)."""
    if split not in ("dev", "test"):
        raise typer.BadParameter("--split must be dev or test")
    if split == "test" and not official:
        raise typer.BadParameter(
            "the test split is run once per phase, for the official numbers: add --official"
        )
    paths = RepoPaths.resolve(root)
    items, split_cfg, errata = _split_items(paths, split)
    wanted = set(filter(None, ids.split(",")))
    if wanted:
        items = [i for i in items if i.id in wanted]
    elif limit:
        items = pick_items(items, limit)
    if not items:
        typer.echo(f"no verified {split} items to run", err=True)
        raise typer.Exit(1)
    smoke = bool(wanted or limit)
    if stop_if_dry:
        preflight(paths, stop_if_dry, len(items))
    service = _service(paths)
    thresholds = load_thresholds(paths.thresholds)
    known, _ = load_known(paths)
    resolver = SchemeResolver(service.book.registry)
    embedder = runtime.make_embedder(model)
    with (
        runtime.client_for(paths, qdrant_url, qdrant_path) as client,
        open_pipeline(
            paths,
            service,
            client,
            thresholds,
            embedder,
            lambda scope: make_eval_llms(paths, scope, fresh),
        ) as (_pipeline, ask, llms, index),
    ):
        try:
            runs = run_items(
                items,
                service,
                ask,
                llms.patience,
                llms.log,
                dry_check(stop_if_dry) if stop_if_dry else None,
            )
        except ProviderDryError as exc:
            typer.echo(
                f"STOPPED: {exc}. Nothing was scored or written; run again after the quota "
                "resets (no --stop-if-dry to let the chain fall back).",
                err=True,
            )
            raise typer.Exit(3) from None
        retriever = Retriever(client, embedder, thresholds.retrieval)
        retr = retrieval_report(
            [i for i in items if i.id not in errata],
            split,
            split_cfg,
            known.doc_langs,
            retriever,
            resolver,
            thresholds,
        )
        provenance = _provenance(paths, index, model, "none")
    part = partition((observed(r) for r in runs), errata)
    by_id = {r.item.id: r for r in runs}
    scored_runs = [by_id[o.item.id] for o in part.scored]
    faith, leaks = judge_runs(scored_runs, llms.judge, service, llms.patience)
    err_faith, err_leaks = judge_runs(
        [by_id[o.item.id] for o in part.golden_errors], llms.judge, service, llms.patience
    )
    wizard, wizard_errata = wizard_checks(items, service, errata)
    abst = abstention(part.scored)
    faith_sum = summarize_faithfulness(faith)
    leak_sum = summarize(leaks)
    kappa, kappa_note = latest_agreement(paths)
    gate = gate_rows(retr, abst, faith_sum, wizard, leak_sum, kappa)
    doc_langs = known.doc_langs
    stages = sorted({k for o in part.scored for k in o.timings_ms})
    latency = {
        s: (
            _pct([o.timings_ms[s] for o in part.scored if s in o.timings_ms], 0.5),
            _pct([o.timings_ms[s] for o in part.scored if s in o.timings_ms], 0.95),
        )
        for s in stages
    }
    run_id = f"{today_ist().isoformat()}-{git_head(paths.root)}-{split}" + (
        "-smoke" if smoke else ""
    )
    faith_by_id = {c.item_id: c for c in [*faith, *err_faith]}
    leak_by_id = {c.item_id: c for c in [*leaks, *err_leaks]}
    ctx: dict[str, Any] = {
        "split": split,
        "run_id": run_id,
        "banner": (
            "**Official test-split run** (once per phase)."
            if split == "test"
            else "Dev split: tuning and error analysis only, never the official numbers."
        )
        + (" **Smoke run: a subset of the split, not a measurement.**" if smoke else ""),
        "gate": gate,
        "abstention": abst,
        "abstention_slices": {
            "language": slices(part.scored, lambda o: o.item.lang),
            "category": slices(part.scored, lambda o: o.item.category),
            "cross-lingual": slices(
                part.scored,
                lambda o: (
                    "cross-lingual" if is_cross_lingual(o.item, doc_langs) else "same-language"
                ),
            ),
        },
        "faith": faith_sum,
        "faith_by_lang": {
            lang: summarize_faithfulness([c for c in faith if by_id[c.item_id].item.lang == lang])
            for lang in ("ta", "en", "mixed")
        },
        "judges": sorted({c.judge for c in [*faith, *leaks] if c.judge}),
        "leak_list": [(c.item_id, x.says, x.sentence) for c in leaks for x in c.leaks]
        + [(c.item_id, "NOT CHECKED", c.error or "") for c in leaks if c.error],
        "wizard": wizard,
        "wizard_errata": wizard_errata,
        "facts": fact_extraction(part.scored),
        "retrieval": retr,
        "partition": part,
        "n_items": len(items),
        "golden_errors": golden_error_rows(part.golden_errors, errata),
        "citation": citation_precision(part.scored),
        "latency": latency,
        "tokens": llms.log.tokens(),
        "cache_hit_rate": llms.log.cache_hit_rate(),
        "worst": _worst(scored_runs, faith_by_id, leak_by_id),
        "runs": runs,
        "faith_by_id": faith_by_id,
        "leak_by_id": leak_by_id,
        "provenance": {
            **provenance,
            "split": f"{split} (seed {split_cfg.seed}, dev_ratio {split_cfg.dev_ratio})",
            "thresholds": f"v{thresholds.version} "
            f"(tau_retrieval {thresholds.abstention.tau_retrieval}, "
            f"final_k {thresholds.retrieval.final_k})",
            "prompts": ", ".join(f"{p} v{load_prompt(p).version}" for p in PROMPTS),
            "chains": f"understand {llms.understand.primary}, generate {llms.generate.primary}, "
            f"judge {llms.judge.primary} (first step of each)",
            "LLM policy": f"eval patience {llms.patience.budget_s:.0f} s per question, "
            "retries with "
            "backoff, 20 s timeouts; the API fails over at once",
            "LLM cache hit rate": _f(llms.log.cache_hit_rate()),
            "judge agreement": kappa_note,
            "mode": "chat (the simulated user taps nothing)",
            "cost": "₹0",
        },
    }
    report_md, worst_md, answers_md = render_report(ctx)
    out = paths.eval_reports / run_id
    write_text_atomic(out / "report.md", report_md)
    write_text_atomic(out / "worst_cases.md", worst_md)
    write_text_atomic(out / "answers.md", answers_md)
    summary = report_json(ctx)
    _write_json(out / "report.json", summary)
    _write_outputs(paths.root / "eval" / "runs" / run_id / "outputs.jsonl", runs, faith_by_id)
    if split == "test" and not smoke:
        _write_json(paths.eval_reports / "latest.json", {"run_id": run_id, **summary})
        typer.echo(f"wrote {paths.rel(paths.eval_reports / 'latest.json')}")
    for g in gate:
        typer.echo(g.markdown())
    typer.echo(
        f"scored {len(part.scored)}, golden errors {len(part.golden_errors)}, "
        f"degraded {len(part.degraded)}; wrote {paths.rel(out / 'report.md')}"
    )


def preflight(paths: RepoPaths, provider: str, n_items: int) -> None:
    """Refuse to start when ``provider`` has fewer than 2 requests per question left today."""
    budget = eval_settings().budgets().get(provider, 0)
    used = LLMStore(paths.root / "eval" / "cache" / "llm.sqlite").used_today(provider)
    need = 2 * n_items
    left = budget - used if budget else None
    typer.echo(
        f"{provider}: {used} requests used since its daily reset, budget "
        f"{budget or 'unlimited'}; this run needs about {need}",
        err=True,
    )
    if left is not None and left < need:
        typer.echo(
            f"STOPPED before starting: {left} {provider} requests left, about {need} needed",
            err=True,
        )
        raise typer.Exit(3)


def report_json(ctx: dict[str, Any]) -> dict[str, Any]:
    """The machine-readable summary (report.json, latest.json, the web export)."""
    abst, faith, part = ctx["abstention"], ctx["faith"], ctx["partition"]
    retr: RetrievalReport = ctx["retrieval"]
    return {
        "split": ctx["split"],
        "smoke": "Smoke run" in ctx["banner"],
        "gate": [
            {
                "metric": g.metric,
                "target": g.target,
                "value": g.value,
                "shown": g.shown,
                "passed": g.passed,
                "required": g.required,
            }
            for g in ctx["gate"]
        ],
        "gate_passed": gate_passed(ctx["gate"]),
        "n": {
            "items": ctx["n_items"],
            "scored": len(part.scored),
            "golden_errors": [o.item.id for o in part.golden_errors],
            "degraded": [o.item.id for o in part.degraded],
            "retrieval": retr.n,
            "answers_judged": faith.judged,
        },
        "abstention": {
            "accuracy": abst.accuracy,
            "binary": abst.binary,
            "harmful": abst.harmful,
            "over_abstention": abst.over_abstention,
            "reason_agreement": abst.reason_agreement,
            "confusion": abst.confusion,
            "slices": {
                name: {k: {"n": n, "accuracy": a} for k, (n, a) in data.items()}
                for name, data in ctx["abstention_slices"].items()
            },
        },
        "faithfulness": {
            "macro": faith.macro,
            "micro": faith.micro,
            "fully_faithful": faith.fully_faithful,
            "contradiction_rate": faith.contradiction_rate,
            "claims": faith.claims,
            "unchecked": faith.unchecked,
            "contradicted": [list(c) for c in faith.contradicted],
        },
        "verdict_leaks": [list(x) for x in ctx["leak_list"]],
        "eligibility": {
            "wizard_accuracy": verdict_accuracy(ctx["wizard"]),
            "wizard_n": len(ctx["wizard"]),
            "fact_precision": ctx["facts"].precision,
            "fact_recall": ctx["facts"].recall,
        },
        "retrieval": {
            "n": retr.n,
            "overall": retr.overall,
            "slices": retr.slices,
        },
        "golden_errors": [
            {
                "id": g.item_id,
                "golden_says": g.golden_says,
                "corrected": g.corrected,
                "actual": g.actual,
                "matches_corrected": g.matches_corrected,
            }
            for g in ctx["golden_errors"]
        ],
        "citation_precision": ctx["citation"][0],
        "providers": provider_shares(ctx["runs"]),
        "items": [
            {
                "id": r.item.id,
                "expected": r.item.expected_behavior,
                "mode": r.outcome.mode,
                "reason": r.outcome.reason,
                "understood_by": r.understood_by,
                "answered_by": r.answered_by,
            }
            for r in ctx["runs"]
        ],
        "latency_ms": {k: {"p50": v[0], "p95": v[1]} for k, v in ctx["latency"].items()},
        "tokens": ctx["tokens"],
        "cache_hit_rate": ctx["cache_hit_rate"],
        "provenance": ctx["provenance"],
    }


def _write_outputs(path: Path, runs: Sequence[ItemRun], faith: Mapping[str, FaithCheck]) -> None:
    """``eval/runs/<run_id>/outputs.jsonl`` (gitignored): everything, for judge-sample and
    error analysis."""
    lines = []
    for r in runs:
        o, f = r.outcome, faith.get(r.item.id)
        lines.append(
            json.dumps(
                {
                    "id": r.item.id,
                    "lang": r.item.lang,
                    "attempts": r.attempts,
                    "understood_by": r.understood_by,
                    "answered_by": r.answered_by,
                    "response": r.response.model_dump(mode="json"),
                    "trace": {
                        "intent": o.trace.intent,
                        "targets": list(o.trace.targets),
                        "confidence": o.trace.confidence,
                        "reached_tau": o.trace.reached_tau,
                        "guards": [list(g) for g in o.trace.guards],
                        "models": o.trace.models,
                        "timings_ms": o.trace.timings_ms,
                    },
                    "context": [
                        {"n": s.n, "chunk_id": s.chunk_id, "text": s.text} for s in o.context
                    ],
                    "faithfulness": None
                    if f is None
                    else {
                        "judge": f.judge,
                        "error": f.error,
                        "claims": [c.model_dump() for c in f.claims],
                    },
                },
                ensure_ascii=False,
            )
        )
    write_text_atomic(path, "\n".join(lines) + "\n")


# --------------------------------------------------------------------------- calibrate
def calibrate(
    dry_run: Annotated[
        bool, typer.Option(help="Report the choice without writing config/thresholds.yaml.")
    ] = False,
    apply: Annotated[
        Path | None,
        typer.Option(
            help="Write the choice of an earlier --dry-run (its calibration.json) without running."
        ),
    ] = None,
    split: Annotated[
        str, typer.Option(help="Only dev: calibration never sees the test split.")
    ] = "dev",
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
) -> None:
    """Grid-search τ_retrieval x final_k on dev (docs/06 §7) and write thresholds.yaml."""
    if split != "dev":
        raise typer.BadParameter("calibration runs on the dev split only")
    paths = RepoPaths.resolve(root)
    if apply is not None:
        _apply_calibration(paths, apply)
        return
    items, split_cfg, errata = _split_items(paths, "dev")
    items = [i for i in items if i.id not in errata]
    if not items:
        typer.echo("no verified dev items to calibrate on", err=True)
        raise typer.Exit(1)
    service = _service(paths)
    base = load_thresholds(paths.thresholds)
    known, _ = load_known(paths)
    resolver = SchemeResolver(service.book.registry)
    embedder = runtime.make_embedder(model)
    runs: dict[int, list[CalRow]] = {}
    recall: dict[int, float | None] = {}
    degraded: set[str] = set()
    log = CallLog([])

    def chains(scope: str) -> EvalLLMs:
        e = make_eval_llms(paths, scope)
        e.log = log
        return e

    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        for k in FINAL_KS:
            t = base.model_copy(
                update={
                    "retrieval": base.retrieval.model_copy(update={"final_k": k}),
                    "abstention": base.abstention.model_copy(update={"tau_retrieval": TAUS[0]}),
                }
            )
            typer.echo(f"final_k={k}, tau={TAUS[0]} ...", err=True)
            with open_pipeline(paths, service, client, t, embedder, chains) as (_, ask, llms, _i):
                done = run_items(items, service, ask, llms.patience, llms.log)
            runs[k] = [
                CalRow(observed(r), r.outcome.trace.reached_tau, r.outcome.trace.confidence)
                for r in done
            ]
            degraded |= {r.item.id for r in done if r.outcome.reason == "SERVICE_DEGRADED"}
            retr = retrieval_report(
                items,
                "dev",
                split_cfg,
                known.doc_langs,
                Retriever(client, embedder, t.retrieval),
                resolver,
                t,
                k=k,
            )
            recall[k] = retr.overall["post"]["recall@5"]
    clean = {k: [r for r in rows if r.observed.item.id not in degraded] for k, rows in runs.items()}
    points = grid(clean, recall)
    best = choose(points, base.retrieval.final_k)
    out = paths.eval_reports / f"{today_ist().isoformat()}-{git_head(paths.root)}-calibration"
    md = calibration_markdown(points, best, base, len(items), degraded, recall)
    write_text_atomic(out / "calibration.md", md)
    _write_json(
        out / "calibration.json",
        {
            "n": len(items) - len(degraded),
            "degraded": sorted(degraded),
            "excluded_golden_errors": sorted(errata),
            "recall_at_5": {str(k): v for k, v in recall.items()},
            "points": [vars_point(p) for p in points],
            "chosen": None if best is None else vars_point(best),
        },
    )
    typer.echo(f"wrote {paths.rel(out / 'calibration.md')}")
    if best is None:
        typer.echo("no grid point meets the constraints: thresholds.yaml left as it is", err=True)
        raise typer.Exit(1)
    typer.echo(
        f"chosen: final_k={best.final_k} tau_retrieval={best.tau} accuracy={_f(best.accuracy)} "
        f"harmful={_f(best.harmful)} recall@5={_f(best.recall_at_5)} (N={best.n})"
    )
    if dry_run:
        return
    text = paths.thresholds.read_text(encoding="utf-8")
    write_text_atomic(
        paths.thresholds,
        calibrated_yaml(text, best, base.version + 1, paths.rel(out / "calibration.md")),
    )
    load_thresholds(paths.thresholds)  # still valid
    typer.echo(f"wrote {paths.rel(paths.thresholds)} v{base.version + 1}")


def _apply_calibration(paths: RepoPaths, source: Path) -> None:
    """thresholds.yaml from the chosen point of a dry run (no LLM call)."""
    data = json.loads(source.read_text(encoding="utf-8"))
    chosen = data.get("chosen")
    if not chosen:
        typer.echo(f"{source.name} has no chosen point", err=True)
        raise typer.Exit(1)
    best = CalPoint(**chosen)
    base = load_thresholds(paths.thresholds)
    report = paths.rel(source.with_name("calibration.md"))
    text = paths.thresholds.read_text(encoding="utf-8")
    write_text_atomic(paths.thresholds, calibrated_yaml(text, best, base.version + 1, report))
    load_thresholds(paths.thresholds)  # still valid
    typer.echo(
        f"wrote {paths.rel(paths.thresholds)} v{base.version + 1}: final_k={best.final_k} "
        f"tau_retrieval={best.tau} (from {paths.rel(source)})"
    )


def vars_point(p: CalPoint) -> dict[str, Any]:
    """A grid point as JSON."""
    return {
        "final_k": p.final_k,
        "tau": p.tau,
        "n": p.n,
        "accuracy": p.accuracy,
        "harmful": p.harmful,
        "over_abstention": p.over_abstention,
        "recall_at_5": p.recall_at_5,
    }


def calibration_markdown(
    points: Sequence[CalPoint],
    best: CalPoint | None,
    base: Thresholds,
    n_items: int,
    degraded: set[str],
    recall: Mapping[int, float | None],
) -> str:
    """The grid as a table, the choice and why."""
    lines = [
        "# Calibration: τ_retrieval x final_k on the dev split (docs/06 §7)",
        "",
        f"Dev items (verified, golden errors excluded): {n_items}; SERVICE_DEGRADED in any run "
        f"(left out of every grid point): {len(degraded)} "
        f"({', '.join(sorted(degraded)) or 'none'}).",
        f"Before: tau_retrieval {base.abstention.tau_retrieval}, final_k {base.retrieval.final_k} "
        f"(thresholds v{base.version}).",
        "",
        "Objective: maximise 3-class abstention accuracy, subject to harmful-answer rate ≤ 0.05 "
        "and "
        "Recall@5 within 0.01 of the best final_k. Each final_k was run once at τ = 0.05; higher τ "
        "values are replayed from the recorded retrieval confidence (exact: τ only adds A4 "
        "abstentions before generation).",
        "",
        "Recall@5 by final_k: " + ", ".join(f"{k}: {_f(v)}" for k, v in sorted(recall.items())),
        "",
        "| final_k | τ | N | accuracy | harmful | over-abstention | recall@5 | |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for p in points:
        mark = "⬅ chosen" if p == best else ""
        lines.append(
            f"| {p.final_k} | {p.tau:.3f} | {p.n} | {_f(p.accuracy)} | {_f(p.harmful)} "
            f"| {_f(p.over_abstention)} | {_f(p.recall_at_5)} | {mark} |"
        )
    lines += [
        "",
        "Ties are broken by a lower harmful rate, then less over-abstention, then the current "
        "final_k, then the middle τ of the tied run (furthest from both cliffs).",
        "",
    ]
    return "\n".join(lines)


def calibrated_yaml(text: str, best: CalPoint, version: int, report: str) -> str:
    """``thresholds.yaml`` with the chosen values, a new version and a calibration block. Comments
    are kept; an older calibration block is replaced."""
    text = re.sub(r"(?m)^version: \d+$", f"version: {version}", text, count=1)
    text = re.sub(r"(?m)^(  final_k: )\d+$", rf"\g<1>{best.final_k}", text, count=1)
    text = re.sub(r"(?m)^(  tau_retrieval: )[\d.]+$", rf"\g<1>{best.tau:.3f}", text, count=1)
    text = re.split(r"(?m)^# Written by `brace eval calibrate`", text)[0].rstrip("\n") + "\n"
    text = re.split(r"(?m)^calibration:", text)[0].rstrip("\n") + "\n"
    block = {
        "date": today_ist().isoformat(),
        "split": "dev",
        "n": best.n,
        "objective": "max abstention accuracy s.t. harmful <= 0.05, recall@5 within 0.01 of best",
        "value": round(best.accuracy or 0.0, 4),
        "harmful_rate": None if best.harmful is None else round(best.harmful, 4),
        "recall_at_5": None if best.recall_at_5 is None else round(best.recall_at_5, 4),
        "report": report,
    }
    lines = ["# Written by `brace eval calibrate` (dev split only; docs/06 §7).", "calibration:"]
    for key, value in block.items():
        shown = "null" if value is None else json.dumps(value) if isinstance(value, str) else value
        lines.append(f"  {key}: {shown}")
    return text + "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- judge audit
def _latest_dev_outputs(paths: RepoPaths) -> Path | None:
    runs = sorted(
        (p for p in (paths.root / "eval" / "runs").glob("*-dev/outputs.jsonl")),
        key=lambda p: p.stat().st_mtime,
    )
    return runs[-1] if runs else None


def judge_sample(
    n: Annotated[int, typer.Option(help="How many claims.", min=1)] = 30,
    run: Annotated[
        Path | None, typer.Option(help="outputs.jsonl of a run (default: the newest dev run).")
    ] = None,
    root: RootOption = None,
) -> None:
    """Sample judge claim labels, stratified by label x language, for a human to label."""
    paths = RepoPaths.resolve(root)
    source = run or _latest_dev_outputs(paths)
    if source is None or not source.exists():
        typer.echo("no dev run found: run `brace eval full --split dev` first", err=True)
        raise typer.Exit(1)
    claims: list[JudgedClaim] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        faith = row.get("faithfulness")
        if not faith or faith.get("error"):
            continue
        sources = "\n\n".join(f"[{c['n']}] {c['text']}" for c in row["context"])
        for c in faith["claims"]:
            claims.append(
                JudgedClaim(
                    row["id"],
                    row["lang"],
                    c["claim"],
                    c["label"],
                    str(c.get("source") or ""),
                    row["response"]["answer_md"],
                    sources,
                )
            )
    picked = stratified_sample(claims, n)
    out = paths.root / "eval" / "judge_audit" / f"sample-{today_ist().isoformat()}.csv"
    write_sample(out, picked)
    strata = Counter((c.judge_label, c.lang) for c in picked)
    typer.echo(f"{len(picked)} of {len(claims)} claims from {paths.rel(source)}")
    for (label, lang), count in sorted(strata.items()):
        typer.echo(f"  {label} / {lang}: {count}")
    typer.echo(
        f"wrote {paths.rel(out)}. Human: copy it to {out.name.replace('sample-', 'labels-')} and "
        "fill human_label (supported | unsupported | contradicted)."
    )


def judge_agreement(
    labels: Annotated[Path, typer.Argument(help="eval/judge_audit/labels-<date>.csv (human).")],
    root: RootOption = None,
) -> None:
    """Raw agreement and Cohen's κ (supported vs not) between the judge and the human."""
    paths = RepoPaths.resolve(root)
    sample = labels.with_name(labels.name.replace("labels-", "sample-"))
    if not labels.exists() or not sample.exists():
        typer.echo(f"need both {labels.name} and {sample.name}", err=True)
        raise typer.Exit(1)
    judge = {r["sample_id"]: r["judge_label"] for r in read_rows(sample)}
    human = {r["sample_id"]: r.get("human_label", "") for r in read_rows(labels)}
    a = agreement(judge, human)
    lines = [
        f"# Judge agreement: {labels.name}",
        "",
        f"N = {a.n} labelled claims ({a.skipped} without a valid human label).",
        f"Raw agreement (3 labels): {_f(a.raw)}; supported vs not: {_f(a.binary_raw)}.",
        f"Cohen's κ (supported vs not): {_f(a.kappa)} → "
        + (
            "accepted (≥ 0.60)"
            if a.accepted
            else "NOT accepted (< 0.60)"
            if a.accepted is False
            else "n/a"
        ),
        "",
        *(f"- {s}: judge {j}, human {h}" for s, j, h in a.disagreements),
        "",
    ]
    out = (
        paths.root
        / "eval"
        / "judge_audit"
        / labels.name.replace("labels-", "agreement-").replace(".csv", ".md")
    )
    write_text_atomic(out, "\n".join(lines))
    for line in lines[2:5]:
        typer.echo(line)
    typer.echo(f"wrote {paths.rel(out)}")
