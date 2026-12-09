"""``brace eval full | tanglish``: the answer pipeline with the real LLM chains (PHASE-05 §05.12).

Both are run by hand: they spend free-tier quota. Replies are cached in ``eval/cache/``, so a second
run is free. ``full`` is a smoke run until Phase 06 adds the metrics: it lists what happened and
scores nothing.
"""

import asyncio
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated, Any

import typer

from brace_api.ask import to_response
from brace_api.eligibility import EligibilityService, load_service
from brace_api.runtime import AskRuntime
from brace_api.schemas import AskResponse
from brace_api.settings import Settings
from brace_cli import runtime
from brace_cli.eval_cmd import EVAL_K, RootOption, _golden_items, _pct, _run_dir, _write_json
from brace_cli.golden_cmd import _split_config, load_known
from brace_cli.paths import RepoPaths, today_ist
from brace_engine.facts import validate_facts
from brace_evals.bakeoff import to_ranked
from brace_evals.golden import GoldenItem
from brace_evals.probe import probe_metrics, probe_queries, probe_targets
from brace_evals.stats import SplitConfig, split_of
from brace_evals.verdict_leak import LeakCheck, check_answer, leak_prompt, summarize
from brace_rag.answer.coverage import corpus_coverage, thin_in_corpus
from brace_rag.answer.pipeline import AnswerPipeline, AskInput, Outcome
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.answer.understand import understand, understand_prompt
from brace_rag.config import load_lexicons, load_thresholds
from brace_rag.index.embed import DEFAULT_MODEL
from brace_rag.index.qdrant_store import alias_target, scroll_all, version_from_name
from brace_rag.llm import LLM, CallRecord
from brace_rag.pii import scrub
from brace_rag.retrieve.hybrid import Retriever
from brace_rag.yamlio import write_text_atomic

LANG_ORDER = ("ta", "en", "mixed")


@dataclass(frozen=True, slots=True)
class SmokeRow:
    """One question and what the pipeline did with it."""

    item: GoldenItem
    outcome: Outcome
    response: AskResponse


def pick_items(items: Sequence[GoldenItem], limit: int) -> list[GoldenItem]:
    """A mix of languages and categories: languages take turns, and within a language a category
    comes up again only after every other one. Deterministic."""
    queues: dict[str, list[GoldenItem]] = {}
    for lang in LANG_ORDER:
        seen: Counter[str] = Counter()
        ranked: list[tuple[int, str, GoldenItem]] = []
        for item in sorted((i for i in items if i.lang == lang), key=lambda i: i.id):
            ranked.append((seen[item.category], item.id, item))
            seen[item.category] += 1
        queues[lang] = [item for *_, item in sorted(ranked, key=lambda r: r[:2])]
    out: list[GoldenItem] = []
    while len(out) < limit and any(queues.values()):
        for lang in LANG_ORDER:
            if queues[lang] and len(out) < limit:
                out.append(queues[lang].pop(0))
    return out


def _service(paths: RepoPaths) -> EligibilityService:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        rules_dir=str(paths.rules_dir),
        manifest_path=str(paths.manifest),
        thresholds_path=str(paths.thresholds),
    )
    service = load_service(settings)
    if service is None:
        typer.echo("the rules cannot be loaded: run `brace rules validate`", err=True)
        raise typer.Exit(1)
    return service


def _run_smoke(
    items: Sequence[GoldenItem], service: EligibilityService, ask: AskRuntime
) -> list[SmokeRow]:
    rows: list[SmokeRow] = []

    async def run() -> None:
        for item in items:
            facts, _ = validate_facts(service.book.ruleset.facts, item.profile)
            outcome = await ask.pipeline.ask(AskInput(item.question, today_ist(), facts=facts))
            response = to_response(outcome, service, ask, trace_id=f"eval-{item.id}")
            rows.append(SmokeRow(item, outcome, response))
            typer.echo(f"{item.id}: {outcome.mode} {outcome.reason or ''}", err=True)

    asyncio.run(run())
    return rows


def _guards(outcome: Outcome) -> str:
    """``numbers → ok``: what each attempt failed on."""
    return " → ".join("+".join(g) or "ok" for g in outcome.trace.guards) or "not reached"


def check_leaks(rows: Sequence[SmokeRow], llm: LLM) -> list[LeakCheck]:
    """The judge's verdict-leak check on every answer (abstentions hold no model text)."""
    prompt = leak_prompt()
    return [
        check_answer(llm, prompt, r.item.id, r.item.question, r.outcome.answer_md)
        for r in rows
        if r.outcome.mode == "answer"
    ]


def leak_markdown(checks: Sequence[LeakCheck], judge: str) -> list[str]:
    """The ship-gate rows this run can fill, and every leak found."""
    summary = summarize(checks)
    lines = [
        "## Ship gate (partial: the other metrics arrive with the scored Phase 06 run)",
        "",
        "| Metric | Target | Result | Pass | Required |",
        "|---|---|---|---|---|",
        summary.gate_row(),
        "",
        f"Judge: {judge}, prompt `judge_verdict_leak`; leaks by kind: "
        f"{', '.join(f'{k} {n}' for k, n in sorted(summary.by_kind.items())) or 'none'}.",
        "",
    ]
    for c in checks:
        lines += [f"- {c.item_id}: {leak.says}: {leak.sentence}" for leak in c.leaks]
        if c.error:
            lines.append(f"- {c.item_id}: not checked ({c.error})")
    return [*lines, ""] if lines[-1] else lines


def smoke_markdown(rows: Sequence[SmokeRow], calls: Counter[str], leaks: Sequence[str] = ()) -> str:
    """The report: a table, latency, LLM calls and every answer in full."""
    totals = [r.outcome.trace.timings_ms["total"] for r in rows]
    lines = [
        f"# Answer pipeline smoke run ({len(rows)} questions)",
        "",
        "A look at real output, **not a measurement**: the golden items are AI-drafted and not yet",
        "verified by a human, so nothing here is scored. `expected` is the draft's own label.",
        "",
        *leaks,
        "| id | lang | category | expected | mode / reason | guards | verdicts | model | seconds |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        t = r.outcome.trace
        verdicts = Counter(e.verdict for e in r.response.eligibility)
        lines.append(
            f"| {r.item.id} | {r.item.lang} | {r.item.category} | {r.item.expected_behavior} "
            f"| {r.outcome.mode} {r.outcome.reason or ''} | {_guards(r.outcome)} "
            f"| {', '.join(f'{v} {n}' for v, n in sorted(verdicts.items())) or '-'} "
            f"| {', '.join(dict.fromkeys(t.models)) or '-'} | {t.timings_ms['total'] / 1000:.1f} |"
        )
    stages = sorted({k for r in rows for k in r.outcome.trace.timings_ms})
    lines += ["", "| stage | p50 ms | p95 ms |", "|---|---|---|"]
    for stage in stages:
        ms = [v for r in rows if (v := r.outcome.trace.timings_ms.get(stage)) is not None]
        lines.append(f"| {stage} | {_pct(ms, 0.5):.0f} | {_pct(ms, 0.95):.0f} |")
    lines += [
        "",
        f"p50 {_pct(totals, 0.5) / 1000:.1f} s, p95 {_pct(totals, 0.95) / 1000:.1f} s per question "
        "(cached LLM replies make it look faster).",
        "",
        "| LLM call | count |",
        "|---|---|",
        *(f"| {name} | {n} |" for name, n in sorted(calls.items())),
        "",
        "## Answers",
        "",
    ]
    for r in rows:
        lines += [
            f"### {r.item.id} ({r.item.lang}, {r.item.category}): "
            f"{r.outcome.mode} {r.outcome.reason or ''}",
            "",
            f"**Q:** {r.item.question}",
            "",
            r.response.answer_md,
            "",
        ]
        shown = r.response.citations or r.response.sources_only
        lines += [f"- [{c.n}] {c.title}, p.{c.page}: {c.snippet[:120]}" for c in shown]
        lines += [f"- asks: {q.question}" for q in r.response.followup_questions]
        confidence = r.outcome.trace.confidence
        lines += [
            f"- intent {r.outcome.trace.intent} by {r.outcome.trace.understood_by}; "
            f"schemes {', '.join(r.outcome.trace.targets) or 'none'}; "
            f"thin {', '.join(r.outcome.trace.thin) or 'none'}; "
            f"confidence {'n/a' if confidence is None else f'{confidence:.2f}'}; "
            f"facts used {r.response.facts_used or 'none'}; "
            f"to confirm {r.response.proposed_facts or 'none'}",
            "",
        ]
    return "\n".join(lines)


def full(
    split: Annotated[str, typer.Option(help="dev (the test split arrives in Phase 06)")] = "dev",
    limit: Annotated[int, typer.Option(help="How many questions.", min=1)] = 10,
    ids: Annotated[str, typer.Option(help="Comma-separated item ids instead of a mix.")] = "",
    fresh: Annotated[
        bool, typer.Option(help="Ask the LLMs even when a reply is cached (latency runs).")
    ] = False,
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
) -> None:
    """Ask the real pipeline some golden dev questions and write down what it says."""
    if split != "dev":
        raise typer.BadParameter("only --split dev until Phase 06: the test split stays unseen")
    paths = RepoPaths.resolve(root)
    _, items = _golden_items(paths)
    split_cfg = _split_config(paths) or SplitConfig(13, 0.4)
    dev = [i for i in items if not i.example and split_of(i.id, split_cfg) == "dev"]
    wanted = set(filter(None, ids.split(",")))
    chosen = [i for i in dev if i.id in wanted] if wanted else pick_items(dev, limit)
    if not chosen:
        typer.echo("no dev questions to ask", err=True)
        raise typer.Exit(1)

    calls: Counter[str] = Counter()

    def on_call(c: CallRecord) -> None:
        error = f" ({c.error})" if c.error else ""
        calls[f"{c.prompt} {c.provider}:{c.model} {c.outcome}{error}"] += 1

    service = _service(paths)
    thresholds = load_thresholds(paths.thresholds)
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        index = alias_target(client) or ""
        corpus = version_from_name(index)
        coverage = corpus_coverage(
            (r.payload or {} for r in scroll_all(client, index)) if index else (),
            SchemeResolver(service.book.registry),
        )
        thin = thin_in_corpus(coverage, thresholds.generation.thin_scheme_tokens)
        typer.echo(f"thinly covered schemes: {', '.join(sorted(thin)) or 'none'}", err=True)
        pipeline = AnswerPipeline(
            book=service.book,
            docs=service.docs,
            retriever=Retriever(client, runtime.make_embedder(model), thresholds.retrieval),
            understand_llm=runtime.make_llm("understand", paths, fresh=fresh, on_call=on_call),
            generate_llm=runtime.make_llm(
                "generate",
                paths,
                scope=f"{corpus}|{service.book.ruleset.version}",
                fresh=fresh,
                on_call=on_call,
            ),
            thresholds=thresholds,
            lexicons=load_lexicons(paths.thresholds.parent),
            corpus_version=corpus,
            thin_schemes=thin,
        )
        rows = _run_smoke(chosen, service, AskRuntime(pipeline, lambda _: None, index))

    judge = runtime.make_llm("judge", paths, on_call=on_call)
    checks = check_leaks(rows, judge)
    out = _run_dir(paths, "dev-smoke")
    write_text_atomic(
        out / "full.md", smoke_markdown(rows, calls, leak_markdown(checks, judge.primary))
    )
    summary = summarize(checks)
    _write_json(
        out / "full.json",
        {
            "scored": False,
            "calls": dict(calls),
            "verdict_leaks": {
                "judge": judge.primary,
                "answers": summary.answers,
                "leaked": summary.leaked,
                "unchecked": summary.unchecked,
                "passed": summary.passed,
                "checks": [
                    {
                        "id": c.item_id,
                        "judge": c.judge,
                        "error": c.error,
                        "leaks": [leak.model_dump() for leak in c.leaks],
                    }
                    for c in checks
                ],
            },
            "items": [_row_json(r) for r in rows],
        },
    )
    modes = Counter(r.outcome.mode for r in rows)
    typer.echo(", ".join(f"{m} {n}" for m, n in sorted(modes.items())))
    typer.echo(summary.gate_row())
    typer.echo(f"wrote {paths.rel(out / 'full.md')}")


def _row_json(r: SmokeRow) -> dict[str, Any]:
    t = r.outcome.trace
    return {
        "id": r.item.id,
        "expected": r.item.expected_behavior,
        "guards": [list(g) for g in t.guards],
        "models": t.models,
        "confidence": t.confidence,
        "timings_ms": t.timings_ms,
        "response": r.response.model_dump(mode="json"),
    }


# --------------------------------------------------------------------------- tanglish
def tanglish(
    root: RootOption = None,
    qdrant_url: runtime.QdrantUrlOption = None,
    qdrant_path: runtime.QdrantPathOption = None,
    model: runtime.ModelOption = DEFAULT_MODEL,
) -> None:
    """Probe hit@5 with the question alone (before) and with the LLM's query_en and query_ta
    (after). No scheme filter: it would find a registry alias by itself."""
    paths = RepoPaths.resolve(root)
    service = _service(paths)
    registry = service.book.registry
    known, _ = load_known(paths)
    targets = probe_targets(registry)
    queries = [q for q in probe_queries(registry) if targets.get(q.scheme_id)]
    thresholds = load_thresholds(paths.thresholds)
    lexicon = load_lexicons(paths.thresholds.parent).intents
    llm = runtime.make_llm("understand", paths)
    prompt = understand_prompt(service.book.ruleset.facts)

    metrics: dict[str, dict[str, list[dict[str, float]]]] = defaultdict(
        lambda: {"before": [], "after": []}
    )
    details: list[dict[str, Any]] = []
    fallbacks = 0
    with runtime.client_for(paths, qdrant_url, qdrant_path) as client:
        retriever = Retriever(client, runtime.make_embedder(model), thresholds.retrieval)
        for q in queries:
            u = understand(scrub(q.text), llm, prompt, lexicon)
            fallbacks += u.source != "llm"
            row: dict[str, Any] = {"id": q.id, "query_en": u.query_en, "query_ta": u.query_ta}
            for name, variants in (("before", ()), ("after", (u.query_en, u.query_ta))):
                found = retriever.search(q.text, variants=variants, k=EVAL_K)
                m = probe_metrics(
                    [to_ranked(c) for c in found.final], targets[q.scheme_id], known.doc_langs
                )
                metrics[q.form][name].append(m)
                row[name] = m["hit@5"]
            details.append(row)
            typer.echo(f"{q.id}: {row['before']:.0f} -> {row['after']:.0f}", err=True)

    def mean(form: str, name: str, key: str) -> float:
        values = [m[key] for m in metrics[form][name]]
        return sum(values) / len(values)

    lines = [
        "# Registry probe: the LLM's search variants",
        "",
        f"Before: the question only. After: plus `query_en` and `query_ta` from {llm.primary}.",
        "No scheme filter. A proxy (scheme names, cited pages), not Recall@k.",
        "",
        "| form | N | hit@5 before | hit@5 after | mrr@10 before | mrr@10 after |",
        "|---|---|---|---|---|---|",
    ]
    for form in sorted(metrics):
        lines.append(
            f"| {form} | {len(metrics[form]['before'])} "
            f"| {mean(form, 'before', 'hit@5'):.3f} | {mean(form, 'after', 'hit@5'):.3f} "
            f"| {mean(form, 'before', 'mrr@10'):.3f} | {mean(form, 'after', 'mrr@10'):.3f} |"
        )
    lines += [
        "",
        f"Queries the LLM did not answer (searched with the question only): {fallbacks}.",
        "",
        "| query | before | after | query_en | query_ta |",
        "|---|---|---|---|---|",
        *(
            f"| {d['id']} | {d['before']:.0f} | {d['after']:.0f} "
            f"| {d['query_en']} | {d['query_ta']} |"
            for d in details
        ),
        "",
    ]
    out = _run_dir(paths, "tanglish")
    write_text_atomic(out / "tanglish.md", "\n".join(lines))
    _write_json(out / "tanglish.json", {"fallbacks": fallbacks, "queries": details})
    for line in lines[5:10]:
        typer.echo(line)
    typer.echo(f"fallbacks: {fallbacks}; wrote {paths.rel(out / 'tanglish.md')}")
