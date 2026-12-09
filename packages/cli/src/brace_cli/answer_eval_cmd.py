"""``brace eval tanglish`` and helpers shared with the scored eval (PHASE-05 §05.12).

``brace eval full`` lives in :mod:`brace_cli.scored_eval_cmd`. Runs spend free-tier quota; replies
are cached in ``eval/cache/``, so a second run is free.
"""

from collections import Counter, defaultdict
from collections.abc import Sequence
from typing import Any

import typer

from brace_api.eligibility import EligibilityService, load_service
from brace_api.settings import Settings
from brace_cli import runtime
from brace_cli.eval_cmd import EVAL_K, RootOption, _run_dir, _write_json
from brace_cli.golden_cmd import load_known
from brace_cli.paths import RepoPaths
from brace_evals.bakeoff import to_ranked
from brace_evals.golden import GoldenItem
from brace_evals.probe import probe_metrics, probe_queries, probe_targets
from brace_rag.answer.understand import understand, understand_prompt
from brace_rag.config import load_lexicons, load_thresholds
from brace_rag.index.embed import DEFAULT_MODEL
from brace_rag.pii import scrub
from brace_rag.retrieve.hybrid import Retriever
from brace_rag.yamlio import write_text_atomic

LANG_ORDER = ("ta", "en", "mixed")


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
