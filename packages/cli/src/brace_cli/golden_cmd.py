"""``brace golden validate | stats | review``. Claude never writes golden.yaml: ``review`` is the
human's tool for marking items verified, and refuses to run without a person at a terminal."""

import contextlib
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from rich.console import Console
from rich.text import Text

from brace_cli.golden_review import Action, GoldenReview, review_golden
from brace_cli.paths import RepoPaths, report_issues, today_ist
from brace_cli.rules_review import check_reviewer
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


# --------------------------------------------------------------------------- review (human only)
class _ReviewSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    reviewer_name: str = ""


def flush_typeahead() -> None:
    """Throw away keys typed before the prompt appeared, so a held-down "a" cannot accept the next
    item unseen. Best effort: does nothing where stdin is not a console."""
    if sys.platform == "win32":
        import msvcrt

        while msvcrt.kbhit():
            msvcrt.getwch()
        return
    import termios

    with contextlib.suppress(OSError, ValueError, termios.error):
        termios.tcflush(sys.stdin, termios.TCIFLUSH)


class GoldenTerminal:
    """The real screen and keyboard for ``brace golden review``."""

    def __init__(self) -> None:
        self._console = Console()

    def show(self, text: str) -> None:
        """Print a paragraph. No markup: page text may contain square brackets."""
        self._console.print(text, markup=False, highlight=False)
        self._console.print()

    def show_quote(self, before: str, quote: str, after: str) -> None:
        """Page text with the quote highlighted (and marked, for terminals without colour)."""
        line = Text(before)
        line.append(">>>" + quote + "<<<", style="bold black on yellow")
        line.append(after)
        self._console.print(line)
        self._console.print()

    def choose(self, actions: list[Action]) -> Action:
        """Ask until one action (or its first letter) is typed. Typeahead is flushed first."""
        prompt = " / ".join(f"[{a[0]}]{a[1:]}" for a in actions)
        while True:
            flush_typeahead()
            self._console.print(prompt, markup=False, highlight=False, end=" > ")
            answer = input().strip().lower()
            for action in actions:
                if answer and answer in (action, action[0]):
                    return action

    def edit(self, path: Path) -> None:
        """Open the reviewer's editor (``$EDITOR``, else Notepad or nano)."""
        editor = os.environ.get("EDITOR") or ("notepad" if sys.platform == "win32" else "nano")
        command = [*shlex.split(editor, posix=sys.platform != "win32"), str(path)]
        subprocess.run(command, check=False)  # noqa: S603 - the reviewer's own editor


def review(
    start: Annotated[
        str | None,
        typer.Option("--from", help="Start at this item id (default: where you stopped)."),
    ] = None,
    root: RootOption = None,
    file: FileOption = None,
) -> None:
    """HUMAN ONLY: check each unverified golden item against its sources and mark it verified."""
    name = _ReviewSettings().reviewer_name.strip()
    warn = lambda t: typer.echo(t, err=True)  # noqa: E731
    if not check_reviewer(sys.stdin.isatty(), name, warn, command="brace golden review"):
        raise typer.Exit(1)
    paths = RepoPaths.resolve(root)
    target = file if file is None or file.is_absolute() else paths.root / file
    target = target or paths.golden
    if not target.exists():
        typer.echo(f"{paths.rel(target)} does not exist.", err=True)
        raise typer.Exit(1)
    known, issues = load_known(paths)
    for issue in issues:
        typer.echo(str(issue), err=True)
    review_golden(
        GoldenReview(
            golden_path=target,
            known=known,
            pages=processed_page_text(paths.processed_dir),
            reviewer=name,
            today=today_ist(),
            state_path=paths.root / "eval" / "cache" / "golden_review.json",
        ),
        GoldenTerminal(),
        start,
    )
