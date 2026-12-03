"""``brace`` CLI entry point.

Phase 00 wires every command group with stub subcommands. Each stub names the phase that implements
it, prints a TODO line to stderr and exits 0, matching the Makefile's TODO policy.
"""

import io
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, TextIO

import typer

from brace_cli import __version__


@dataclass(frozen=True, slots=True)
class Stub:
    """A planned subcommand that is not implemented yet."""

    name: str
    phase: str
    help: str


# Group name -> (group help, planned subcommands). Names follow the phase files in docs/phases/.
STUB_GROUPS: dict[str, tuple[str, tuple[Stub, ...]]] = {
    "corpus": (
        "Corpus manifest and downloads.",
        (
            Stub("fetch", "01", "Download documents in data/manifest.yaml (sha256, pages)."),
            Stub("audit", "01", "Audit the corpus: coverage, freshness, missing documents."),
            Stub("validate", "01", "Validate data/manifest.yaml against its schema."),
        ),
    ),
    "ingest": (
        "Tamil-aware extraction, normalization and chunking.",
        (Stub("run", "02", "Extract, repair, normalize and chunk documents (--doc <id>)."),),
    ),
    "index": (
        "Embedding, Qdrant collections and the index artifact.",
        (
            Stub("build", "03", "Embed chunks and build a Qdrant collection."),
            Stub("export", "03", "Write data/index/{chunks.parquet,meta.json}."),
            Stub("load", "03", "Rebuild a collection from the data/index artifact."),
            Stub("alias", "03", "Point the `chunks` alias at a collection (--to <name>)."),
        ),
    ),
    "rules": (
        "Eligibility rules: draft, validate, render, human review.",
        (
            Stub("draft", "04", "Draft a rule from the corpus (LLM + quote validation)."),
            Stub("validate", "04", "Validate rule files, citations and scenario tests."),
            Stub("render", "04", "Render a rule as bilingual readable text."),
            Stub("review", "04", "HUMAN ONLY: review and verify a scheme rule."),
        ),
    ),
    "golden": (
        "Golden-set tooling (the questions themselves are hand-written by humans).",
        (
            Stub("validate", "01", "Validate eval/golden/golden.yaml against its schema."),
            Stub("stats", "01", "Coverage matrix: language x category x scheme."),
            Stub(
                "suggest-evidence", "06", "Write evidence suggestions to eval/golden/suggestions/."
            ),
            Stub("accept", "06", "HUMAN ONLY: accept an evidence suggestion."),
        ),
    ),
    "eval": (
        "Evaluation runs and reports.",
        (
            Stub("retrieval", "03", "recall@k / MRR on the golden set."),
            Stub("full", "06", "End-to-end: faithfulness, abstention, eligibility."),
            Stub("judge-sample", "06", "Sample judge decisions for human labeling."),
            Stub("judge-agreement", "06", "Judge vs human agreement (kappa)."),
            Stub("calibrate", "06", "Calibrate thresholds on the dev split only."),
            Stub("report", "06", "Render the latest eval report."),
        ),
    ),
    "export": (
        "Export build artifacts for other apps.",
        (
            Stub("openapi", "07", "Write apps/api/openapi.json."),
            Stub("web-content", "06", "Write apps/web/content/*.json."),
        ),
    ),
}

app = typer.Typer(
    name="brace",
    help="BRACE: Tamil + English welfare scheme finder.",
    no_args_is_help=True,
    add_completion=False,
)


def _todo(command: str, phase: str) -> None:
    typer.echo(f"TODO: Phase {phase}: `brace {command}` is not implemented yet.", err=True)


def _make_stub(group: str, stub: Stub) -> Callable[[], None]:
    def command() -> None:
        _todo(f"{group} {stub.name}", stub.phase)

    command.__doc__ = f"{stub.help} [Phase {stub.phase}]"
    return command


def _register_groups(root: typer.Typer) -> None:
    for group, (group_help, stubs) in STUB_GROUPS.items():
        sub = typer.Typer(help=group_help, no_args_is_help=True)
        for stub in stubs:
            sub.command(stub.name)(_make_stub(group, stub))
        root.add_typer(sub, name=group)


_register_groups(app)


@app.command("search")
def search(
    query: Annotated[str, typer.Argument(help="The question, in Tamil, English or Tanglish.")],
    lang: Annotated[str | None, typer.Option(help="Force query language: ta or en.")] = None,
    en: Annotated[str | None, typer.Option("--en", help="English query variant.")] = None,
    ta: Annotated[str | None, typer.Option("--ta", help="Tamil query variant.")] = None,
    explain: Annotated[bool, typer.Option(help="Show retrieval scores per stage.")] = False,
) -> None:
    """Hybrid search over the index, printing top chunks. [Phase 03]"""
    del query, lang, en, ta, explain
    _todo("search", "03")


@app.command("version")
def version() -> None:
    """Print the CLI version."""
    typer.echo(__version__)


def force_utf8(*streams: TextIO) -> None:
    """Re-encode text streams as UTF-8 so Tamil output never crashes.

    On Windows, piped or redirected stdout defaults to the ANSI code page (cp1252), which cannot
    encode Tamil: ``brace --help`` would raise ``UnicodeEncodeError``. Streams that cannot be
    reconfigured (e.g. test capture buffers) are left alone.
    """
    for stream in streams:
        if isinstance(stream, io.TextIOWrapper) and stream.encoding.lower() not in (
            "utf-8",
            "utf8",
        ):
            stream.reconfigure(encoding="utf-8", errors="replace")


def run() -> None:
    """Console-script entry point (``brace``)."""
    force_utf8(sys.stdout, sys.stderr)
    app()


if __name__ == "__main__":
    run()
