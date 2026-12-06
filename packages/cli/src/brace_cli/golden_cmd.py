"""``brace golden validate | stats``. Read-only on the golden set: Claude never writes
golden.yaml."""

from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from brace_cli.paths import RepoPaths, report_issues, today_ist
from brace_engine.facts import parse_facts
from brace_evals.golden import Known, load_golden, validate_golden
from brace_evals.stats import SplitConfig, render_stats
from brace_rag.corpus.manifest import load_manifest
from brace_rag.corpus.registry import load_registry
from brace_rag.issues import Issue, error, warning
from brace_rag.quotes import processed_page_text
from brace_rag.yamlio import YamlFileError, read_yaml, write_text_atomic

RootOption = Annotated[
    Path | None,
    typer.Option("--root", help="Repo root (default: search upward from the current folder)."),
]
FileOption = Annotated[
    Path | None,
    typer.Option(
        "--file", help="Golden file (default: eval/golden/golden.yaml, else the template)."
    ),
]


def _golden_file(paths: RepoPaths, file: Path | None) -> Path:
    if file is not None:
        return file if file.is_absolute() else paths.root / file
    if paths.golden.exists():
        return paths.golden
    typer.echo(
        f"{paths.rel(paths.golden)} does not exist yet: using {paths.rel(paths.golden_template)}. "
        "Create golden.yaml by copying the template (human task).",
        err=True,
    )
    return paths.golden_template


def load_known(paths: RepoPaths) -> tuple[Known, list[Issue]]:
    """Scheme ids, documents and fact keys the golden set may reference."""
    issues: list[Issue] = []
    scheme_ids: frozenset[str] = frozenset()
    doc_pages: dict[str, int | None] = {}
    doc_langs: dict[str, str] = {}
    fact_keys: frozenset[str] = frozenset()
    try:
        scheme_ids = frozenset(load_registry(paths.registry).ids())
    except (YamlFileError, ValidationError):
        issues.append(
            error(paths.rel(paths.registry), "invalid: run `uv run brace rules validate`")
        )
    try:
        manifest = load_manifest(paths.manifest)
        doc_pages = {d.doc_id: d.pages for d in manifest.documents}
        doc_langs = {d.doc_id: d.lang for d in manifest.documents}
    except (YamlFileError, ValidationError):
        issues.append(
            error(paths.rel(paths.manifest), "invalid: run `uv run brace corpus validate`")
        )
    try:
        fact_keys = frozenset(parse_facts(read_yaml(paths.facts)).facts)
    except (YamlFileError, ValidationError):
        issues.append(error(paths.rel(paths.facts), "invalid: run `uv run brace rules validate`"))
    return Known(scheme_ids, doc_pages, doc_langs, fact_keys), issues


def validate(root: RootOption = None, file: FileOption = None) -> None:
    """Validate the golden set: schema, unique ids, known scheme/doc ids, profile keys, quotes."""
    paths = RepoPaths.resolve(root)
    target = _golden_file(paths, file)
    known, issues = load_known(paths)
    items, item_issues = validate_golden(
        target, known, processed_page_text(paths.processed_dir), label=paths.rel(target)
    )
    issues += item_issues
    rel = paths.rel(target)
    raise typer.Exit(report_issues(issues, f"{rel}: {len(items)} item(s) valid"))


def _split_config(paths: RepoPaths) -> SplitConfig | None:
    if not paths.split_config.exists():
        return None
    data = read_yaml(paths.split_config)
    if not isinstance(data, dict):
        raise typer.BadParameter(
            f"{paths.rel(paths.split_config)} must be a mapping with seed and dev_ratio"
        )
    return SplitConfig(seed=int(data["seed"]), dev_ratio=float(data["dev_ratio"]))


def stats(root: RootOption = None, file: FileOption = None) -> None:
    """Coverage matrix (scheme x language x category vs targets) → eval/golden/STATS.md."""
    paths = RepoPaths.resolve(root)
    target = _golden_file(paths, file)
    try:
        items = load_golden(target)
    except (YamlFileError, ValidationError) as exc:
        typer.echo(
            str(warning(paths.rel(target), "invalid: run `uv run brace golden validate`")), err=True
        )
        raise typer.Exit(1) from exc
    known, _ = load_known(paths)
    report = render_stats(
        items,
        scheme_ids=known.scheme_ids,
        doc_langs=known.doc_langs,
        source=paths.rel(target),
        today=today_ist(),
        split_cfg=_split_config(paths),
    )
    write_text_atomic(paths.golden_stats, report)
    real = sum(not i.example for i in items)
    typer.echo(
        f"Wrote {paths.rel(paths.golden_stats)}: {real} item(s), {len(items) - real} example(s) "
        f"excluded."
    )
