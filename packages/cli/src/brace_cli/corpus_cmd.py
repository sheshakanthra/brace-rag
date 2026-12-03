"""``brace corpus validate | fetch | audit``."""

from pathlib import Path
from typing import Annotated, cast

import typer
from pydantic import ValidationError

from brace_cli.paths import RepoPaths, report_issues, today_ist
from brace_rag.corpus.audit import TablesMode, audit_pages, read_pdf_pages, render_report
from brace_rag.corpus.fetch import (
    FetchConfig,
    Fetcher,
    Outcome,
    system_trust_client,
    write_manual_downloads,
)
from brace_rag.corpus.manifest import check_manifest, load_manifest, save_manifest
from brace_rag.corpus.registry import load_registry
from brace_rag.issues import warning
from brace_rag.yamlio import YamlFileError, write_text_atomic

RootOption = Annotated[
    Path | None,
    typer.Option("--root", help="Repo root (default: search upward from the current folder)."),
]
OnlyOption = Annotated[
    list[str] | None, typer.Option("--only", help="Limit to these doc_ids (repeatable).")
]


def validate(root: RootOption = None) -> None:
    """Validate data/manifest.yaml (schema, official hosts, scheme ids known to the registry)."""
    paths = RepoPaths.resolve(root)
    known: set[str] | None = None
    issues = []
    if paths.registry.exists():
        try:
            known = load_registry(paths.registry).ids()
        except (YamlFileError, ValidationError):
            issues.append(
                warning(paths.rel(paths.registry), "invalid: scheme ids not cross-checked")
            )
    else:
        issues.append(warning(paths.rel(paths.registry), "missing: scheme ids not cross-checked"))
    issues += check_manifest(paths.manifest, known, label=paths.rel(paths.manifest))
    raise typer.Exit(report_issues(issues, f"{paths.rel(paths.manifest)} is valid"))


def fetch(
    root: RootOption = None,
    only: OnlyOption = None,
    refresh: Annotated[
        bool, typer.Option(help="Re-download files that already match, to detect upstream changes.")
    ] = False,
) -> None:
    """Download manifest documents politely; record sha256, pages, retrieved_on.

    Anything that cannot be fetched goes to data/raw/MANUAL_DOWNLOADS.md.
    """
    paths = RepoPaths.resolve(root)
    manifest = load_manifest(paths.manifest)
    config = FetchConfig()
    with system_trust_client() as client:
        fetcher = Fetcher(client=client, raw_dir=paths.raw_dir, config=config)
        updated, results = fetcher.fetch_all(
            manifest, today=today_ist(), only=set(only) if only else None, refresh=refresh
        )
    save_manifest(paths.manifest, updated)
    write_manual_downloads(paths.manual_downloads, updated, results)
    for r in results:
        typer.echo(f"{r.outcome.value:10} {r.doc_id}{'  (' + r.detail + ')' if r.detail else ''}")
    manual = sum(r.outcome is Outcome.MANUAL for r in results)
    changed = sum(r.outcome is Outcome.CHANGED for r in results)
    typer.echo(
        f"{len(results) - manual}/{len(results)} present; {manual} listed in "
        f"{paths.rel(paths.manual_downloads)}; {changed} changed upstream (re-audit them)."
    )


def audit(
    root: RootOption = None,
    only: OnlyOption = None,
    tables: Annotated[
        str, typer.Option(help="Table detection: sample (fast, default), full (~2 s/page) or off.")
    ] = "sample",
    sample_size: Annotated[int, typer.Option(help="Pages checked for tables in sample mode.")] = 12,
) -> None:
    """Audit the downloaded corpus and write docs/reports/CORPUS_AUDIT.md."""
    if tables not in ("sample", "full", "off"):
        raise typer.BadParameter("--tables must be sample, full or off")
    mode = cast(TablesMode, tables)  # checked just above
    paths = RepoPaths.resolve(root)
    manifest = load_manifest(paths.manifest)
    audits, missing = [], []
    for doc in manifest.documents:
        if only and doc.doc_id not in only:
            continue
        pdf = paths.raw_dir / doc.filename
        if not pdf.exists():
            missing.append(doc.doc_id)
            typer.echo(f"missing    {doc.doc_id}", err=True)
            continue
        typer.echo(f"auditing   {doc.doc_id}", err=True)
        audits.append(audit_pages(doc, read_pdf_pages(pdf, tables=mode, sample_size=sample_size)))
    report = render_report(manifest, audits, missing, today=today_ist(), tables_mode=mode)
    write_text_atomic(paths.audit_report, report)
    typer.echo(
        f"Wrote {paths.rel(paths.audit_report)}: {len(audits)} audited, {len(missing)} missing."
    )
