"""``brace rules validate``: Phase 01 covers rules/registry.yaml and rules/facts.yaml.

Phase 04 extends this command with rule files (rules/schemes/*.yaml), citations and scenario tests.
"""

from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from brace_cli.paths import RepoPaths, report_issues
from brace_engine.facts import FactsRegistry, parse_facts
from brace_rag.corpus.manifest import Manifest, load_manifest
from brace_rag.corpus.registry import SchemeRegistry, check_registry, load_selected
from brace_rag.issues import Issue, error, from_validation_error, warning
from brace_rag.yamlio import YamlFileError, read_yaml

RootOption = Annotated[
    Path | None,
    typer.Option("--root", help="Repo root (default: search upward from the current folder)."),
]


def _try_manifest(paths: RepoPaths, issues: list[Issue]) -> Manifest | None:
    try:
        return load_manifest(paths.manifest)
    except (YamlFileError, ValidationError):
        issues.append(
            error(paths.rel(paths.manifest), "invalid: run `uv run brace corpus validate`")
        )
        return None


def _try_selected(paths: RepoPaths, issues: list[Issue]) -> set[str] | None:
    if not paths.selected.exists():
        issues.append(warning(paths.rel(paths.selected), "missing: D1 selection not cross-checked"))
        return None
    try:
        return load_selected(paths.selected).ids()
    except YamlFileError as exc:
        issues.append(error(paths.rel(paths.selected), str(exc)))
    except ValidationError as exc:
        issues += from_validation_error(paths.rel(paths.selected), exc)
    return None


def check_facts(
    path: Path,
    where: str,
    registry: SchemeRegistry | None,
    manifest: Manifest | None,
    selected: set[str] | None,
) -> tuple[FactsRegistry | None, list[Issue]]:
    """Validate rules/facts.yaml and its citations of schemes and pages."""
    try:
        facts = parse_facts(read_yaml(path))
    except YamlFileError as exc:
        return None, [error(where, str(exc))]
    except ValidationError as exc:
        return None, from_validation_error(where, exc)

    issues: list[Issue] = []
    scheme_ids = registry.ids() if registry is not None else None
    docs = manifest.by_id() if manifest is not None else None
    for key, fact in facts.facts.items():
        loc = f"{where}#{key}"
        if not fact.used_by and fact.derive_from is None:
            issues.append(
                warning(loc, "no used_by citation: facts must come from eligibility text")
            )
        for use in fact.used_by:
            if scheme_ids is not None and use.scheme_id not in scheme_ids:
                issues.append(
                    error(loc, f"used_by scheme {use.scheme_id!r} is not in the registry")
                )
            if docs is not None:
                doc = docs.get(use.doc_id)
                if doc is None:
                    issues.append(
                        error(loc, f"used_by doc_id {use.doc_id!r} is not in the manifest")
                    )
                elif doc.pages is not None and use.page > doc.pages:
                    issues.append(
                        error(loc, f"page {use.page} > {doc.pages} pages in {use.doc_id}")
                    )
    if selected is not None:
        uncited = sorted(selected - facts.scheme_ids())
        if uncited:
            issues.append(warning(where, f"no fact cites these selected schemes yet: {uncited}"))
    pending = sum(f.needs_review for f in facts.facts.values())
    if pending:
        issues.append(warning(where, f"{pending} fact(s) need review (Tamil wording, enum values)"))
    return facts, issues


def validate(root: RootOption = None) -> None:
    """Validate rules/registry.yaml and rules/facts.yaml against the manifest and the D1
    selection."""
    paths = RepoPaths.resolve(root)
    issues: list[Issue] = []
    manifest = _try_manifest(paths, issues)
    selected = _try_selected(paths, issues)
    registry, reg_issues = check_registry(
        paths.registry, manifest, selected, label=paths.rel(paths.registry)
    )
    issues += reg_issues
    _, fact_issues = check_facts(paths.facts, paths.rel(paths.facts), registry, manifest, selected)
    issues += fact_issues
    raise typer.Exit(report_issues(issues, "rules/registry.yaml and rules/facts.yaml are valid"))
