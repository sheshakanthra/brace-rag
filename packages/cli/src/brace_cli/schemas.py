"""JSON Schemas generated from the Pydantic models (``brace schemas``).

Editors use them for YAML completion (``# yaml-language-server: $schema=...``); a test fails when a
committed schema drifts from its model.
"""

import json
from pathlib import Path
from typing import Annotated

import typer

from brace_cli.paths import RepoPaths
from brace_engine.facts import FactsRegistry
from brace_engine.rules import SchemeRule
from brace_engine.scenarios import ScenarioFile
from brace_evals.golden import GOLDEN_FILE_ADAPTER
from brace_rag.corpus.manifest import Manifest
from brace_rag.corpus.registry import SchemeRegistry, SelectedSchemes
from brace_rag.yamlio import write_text_atomic


def schema_documents() -> dict[str, dict[str, object]]:
    """Repo-relative path → JSON Schema."""
    golden = GOLDEN_FILE_ADAPTER.json_schema()
    golden["title"] = "BRACE golden set (hand-written; docs/06-EVALUATION.md §2)"
    return {
        "data/schema/manifest.schema.json": Manifest.model_json_schema(),
        "data/schema/schemes.selected.schema.json": SelectedSchemes.model_json_schema(),
        "rules/schema/registry.schema.json": SchemeRegistry.model_json_schema(),
        "rules/schema/facts.schema.json": FactsRegistry.model_json_schema(),
        "rules/schema/rule.schema.json": SchemeRule.model_json_schema(),
        "rules/schema/scenarios.schema.json": ScenarioFile.model_json_schema(),
        "eval/golden/schema/golden.schema.json": golden,
    }


def render(schema: dict[str, object]) -> str:
    """Stable, readable JSON."""
    return json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def stale_schemas(root: Path) -> list[str]:
    """Paths whose committed schema differs from the model (or is missing)."""
    stale: list[str] = []
    for rel, schema in schema_documents().items():
        path = root / rel
        if not path.exists() or path.read_text(encoding="utf-8") != render(schema):
            stale.append(rel)
    return stale


def schemas(
    root: Annotated[Path | None, typer.Option("--root", help="Repo root.")] = None,
    check: Annotated[
        bool, typer.Option(help="Only check that committed schemas are current.")
    ] = False,
) -> None:
    """Write (or --check) the JSON Schemas for manifest, registry, facts, rules and golden files."""
    paths = RepoPaths.resolve(root)
    stale = stale_schemas(paths.root)
    if check:
        for rel in stale:
            typer.echo(f"stale: {rel}", err=True)
        typer.echo("schemas are current" if not stale else "run `uv run brace schemas`")
        raise typer.Exit(1 if stale else 0)
    for rel, schema in schema_documents().items():
        write_text_atomic(paths.root / rel, render(schema))
        typer.echo(f"wrote {rel}")
