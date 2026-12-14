"""``brace export web-content`` (PHASE-06 06.10): static JSON for the web app.

- ``apps/web/content/schemes.json``: every scheme of the registry with its verified rule rendered in
  Tamil and English, the cited scheme-page lines (benefit, documents, how to apply) and its source
  documents. Scheme pages are built from it with ``generateStaticParams`` (Phase 07).
- ``apps/web/content/eval-latest.json``: the summary of the newest **official test-split** run
  (``eval/reports/latest.json``). Dev runs are never exported: the Trust page shows held-out
  numbers.
"""

import json
from collections.abc import Mapping
from typing import Any

import typer

from brace_cli.answer_eval_cmd import _service
from brace_cli.eval_cmd import RootOption, _write_json
from brace_cli.paths import RepoPaths
from brace_engine.render import RenderedNode, render_rule
from brace_engine.rules import Cite, DisplayItem
from brace_rag.corpus.manifest import Document

SCHEMA_VERSION = 1


def _cite(cite: Cite | None, docs: Mapping[str, Document]) -> dict[str, Any] | None:
    if cite is None:
        return None
    doc = docs.get(cite.doc_id)
    url = None if doc is None else f"{doc.source_url}#page={cite.page}"
    return {"doc_id": cite.doc_id, "page": cite.page, "quote": cite.quote, "url": url}


def _node(node: RenderedNode, docs: Mapping[str, Document]) -> dict[str, Any]:
    return {
        "kind": node.kind,
        "text": {"en": node.text.en, "ta": node.text.ta},
        "cite": _cite(node.cite, docs),
        "children": [_node(c, docs) for c in node.children],
    }


def _line(item: DisplayItem | None, docs: Mapping[str, Document]) -> dict[str, Any] | None:
    if item is None:
        return None
    return {"en": item.en, "ta": item.ta, "cite": _cite(item.cite, docs)}


def schemes_content(paths: RepoPaths) -> dict[str, Any]:
    """The scheme catalogue for the web app."""
    service = _service(paths)
    book, docs = service.book, service.docs
    rules = {r.scheme_id: r for r in book.ruleset.rules}
    schemes: list[dict[str, Any]] = []
    for s in sorted(book.registry.schemes, key=lambda s: s.scheme_id):
        rule = rules.get(s.scheme_id)
        rendered = None if rule is None else render_rule(rule, book.ruleset.facts)
        schemes.append(
            {
                "id": s.scheme_id,
                "names": {"en": s.names.en, "ta": s.names.ta},
                "level": s.level,
                "department": {"en": s.department.en, "ta": s.department.ta},
                "categories": list(s.categories),
                "beneficiary_tags": list(s.beneficiary_tags),
                "scheme_status": s.scheme_status,
                "rule": None
                if rule is None or rendered is None
                else {
                    "status": rule.status,
                    "version": rule.version,
                    "eligibility": _node(rendered.eligibility, docs),
                    "exclusions": None
                    if rendered.exclusions is None
                    else _node(rendered.exclusions, docs),
                    "benefit": _line(rule.display.benefit, docs),
                    "documents": [_line(d, docs) for d in rule.display.documents],
                    "how_to_apply": _line(rule.display.how_to_apply, docs),
                },
                "sources": [
                    {
                        "doc_id": d,
                        "title": None
                        if d not in docs
                        else {"en": docs[d].title.en, "ta": docs[d].title.ta},
                        "url": None if d not in docs else docs[d].source_url,
                        "published_on": None
                        if d not in docs or docs[d].published_on is None
                        else str(docs[d].published_on),
                    }
                    for d in s.doc_ids
                ],
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "rules_version": book.ruleset.version,
        "registry_version": book.registry.version,
        "schemes": schemes,
    }


def openapi_schema(paths: RepoPaths) -> dict[str, Any]:
    """The API's OpenAPI document, built without ``.env``, Qdrant or models (nothing is loaded)."""
    from brace_api.main import create_app
    from brace_api.settings import Settings

    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue] - pydantic-settings init kwarg
        app_env="prod",
        rules_dir=str(paths.root / "rules"),
        manifest_path=str(paths.root / "data" / "manifest.yaml"),
        thresholds_path=str(paths.thresholds),
        qdrant_url=None,
        qdrant_path=None,
    )
    return create_app(settings).openapi()


def openapi(root: RootOption = None) -> None:
    """Write apps/api/openapi.json (the web app generates its API types from it)."""
    paths = RepoPaths.resolve(root)
    out = paths.root / "apps" / "api" / "openapi.json"
    schema = openapi_schema(paths)
    _write_json(out, schema)
    typer.echo(f"wrote {paths.rel(out)} ({len(schema.get('paths', {}))} paths)")


def web_content(root: RootOption = None) -> None:
    """Write apps/web/content/schemes.json and, after an official test run, eval-latest.json."""
    paths = RepoPaths.resolve(root)
    content = paths.root / "apps" / "web" / "content"
    schemes = schemes_content(paths)
    _write_json(content / "schemes.json", schemes)
    typer.echo(f"wrote {paths.rel(content / 'schemes.json')} ({len(schemes['schemes'])} schemes)")
    latest = paths.eval_reports / "latest.json"
    if not latest.exists():
        typer.echo(
            "no official test-split run yet (eval/reports/latest.json): "
            "eval-latest.json not written",
            err=True,
        )
        return
    summary = json.loads(latest.read_text(encoding="utf-8"))
    if summary.get("split") != "test" or summary.get("smoke"):
        typer.echo("eval/reports/latest.json is not an official test run: not exported", err=True)
        raise typer.Exit(1)
    _write_json(content / "eval-latest.json", {"schema_version": SCHEMA_VERSION, **summary})
    typer.echo(f"wrote {paths.rel(content / 'eval-latest.json')} (run {summary.get('run_id')})")
