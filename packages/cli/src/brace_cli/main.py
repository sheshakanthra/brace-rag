"""``brace`` CLI entry point.

Every command group is wired here. Implemented commands live in ``*_cmd.py`` modules; planned ones
are stubs that name their phase, print a TODO line to stderr and exit 0 (the Makefile's TODO
policy).
"""

import io
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import TextIO

import typer

from brace_cli import (
    __version__,
    answer_eval_cmd,
    corpus_cmd,
    eval_cmd,
    export_cmd,
    golden_cmd,
    index_cmd,
    ingest_cmd,
    rejudge_cmd,
    rules_cmd,
    scored_eval_cmd,
    search_cmd,
)
from brace_cli.schemas import schemas


@dataclass(frozen=True, slots=True)
class Stub:
    """A planned subcommand that is not implemented yet."""

    name: str
    phase: str
    help: str


# Group name -> (group help, planned subcommands). Names follow the phase files in docs/phases/.
STUB_GROUPS: dict[str, tuple[str, tuple[Stub, ...]]] = {
    "corpus": ("Corpus manifest, polite downloads and audit.", ()),
    "ingest": (
        "Tamil-aware extraction, normalization and chunking.",
        (),
    ),
    "index": ("Embedding, Qdrant collections and the index artifact.", ()),
    "rules": ("Eligibility rules: draft, validate, render, human review.", ()),
    "golden": (
        "Golden-set tooling (the questions themselves are hand-written by humans).",
        (
            Stub(
                "suggest-evidence", "06", "Write evidence suggestions to eval/golden/suggestions/."
            ),
            Stub("accept", "06", "HUMAN ONLY: accept an evidence suggestion."),
        ),
    ),
    "eval": (
        "Evaluation runs and reports.",
        (),
    ),
    "export": (
        "Export build artifacts for other apps.",
        (),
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


# Group name -> implemented (subcommand name, function) pairs.
COMMANDS: dict[str, tuple[tuple[str, Callable[..., None]], ...]] = {
    "corpus": (
        ("validate", corpus_cmd.validate),
        ("fetch", corpus_cmd.fetch),
        ("audit", corpus_cmd.audit),
        ("scope", ingest_cmd.scope),
    ),
    "ingest": (
        ("run", ingest_cmd.run),
        ("sections-sample", ingest_cmd.sections_sample),
        ("sections-score", ingest_cmd.sections_score),
    ),
    "index": (
        ("build", index_cmd.build),
        ("export", index_cmd.export),
        ("load", index_cmd.load),
        ("alias", index_cmd.alias_cmd),
        ("status", index_cmd.status),
    ),
    "export": (("web-content", export_cmd.web_content), ("openapi", export_cmd.openapi)),
    "rules": (
        ("validate", rules_cmd.validate),
        ("draft", rules_cmd.draft),
        ("render", rules_cmd.render),
        ("review", rules_cmd.review),
        ("bench", rules_cmd.bench),
    ),
    "golden": (
        ("validate", golden_cmd.validate),
        ("stats", golden_cmd.stats),
        ("review", golden_cmd.review),
    ),
    "eval": (
        ("retrieval", eval_cmd.retrieval),
        ("bakeoff", eval_cmd.bakeoff),
        ("latency", eval_cmd.latency),
        ("full", scored_eval_cmd.full),
        ("calibrate", scored_eval_cmd.calibrate),
        ("judge-sample", scored_eval_cmd.judge_sample),
        ("judge-agreement", scored_eval_cmd.judge_agreement),
        ("tanglish", answer_eval_cmd.tanglish),
        ("leak-cases", rejudge_cmd.leak_cases),
        ("rejudge-leaks", rejudge_cmd.rejudge_leaks),
    ),
}


def _register_groups(root: typer.Typer) -> None:
    for group, (group_help, stubs) in STUB_GROUPS.items():
        sub = typer.Typer(help=group_help, no_args_is_help=True)
        for name, func in COMMANDS.get(group, ()):
            sub.command(name)(func)
        for stub in stubs:
            sub.command(stub.name)(_make_stub(group, stub))
        root.add_typer(sub, name=group)


_register_groups(app)
app.command("schemas")(schemas)
app.command("search")(search_cmd.search)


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
