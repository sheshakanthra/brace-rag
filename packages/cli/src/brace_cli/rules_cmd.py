"""``brace rules ...``: validate, draft, render, review (human only) and bench."""

import asyncio
import os
import shlex
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Annotated, Any

import httpx
import typer
from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from rich.console import Console

from brace_api.eligibility import EligibilityService
from brace_api.main import create_app
from brace_api.settings import Settings
from brace_cli.paths import RepoPaths, report_issues, today_ist
from brace_cli.rules_review import Action, Review, check_reviewer, review_rule
from brace_engine.evaluator import evaluate_all
from brace_engine.facts import FactsRegistry, parse_facts
from brace_engine.ruleset import RuleSet
from brace_engine.scenarios import ScenarioFile
from brace_rag.config import load_thresholds
from brace_rag.corpus.manifest import Manifest, load_manifest
from brace_rag.corpus.registry import Scheme, SchemeRegistry, check_registry, load_selected
from brace_rag.issues import Issue, error, from_validation_error, has_errors, warning
from brace_rag.llm import LLM, LLMError, LLMSettings, LLMStore, build_chain
from brace_rag.quotes import processed_page_text
from brace_rag.rule_draft import DraftError, draft_rule
from brace_rag.rule_reports import draft_summary, rendered_rules
from brace_rag.rulekit import Rulebook, check_rules, dump_rule, load_rulebook
from brace_rag.yamlio import YamlFileError, read_yaml, write_text_atomic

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


@dataclass(frozen=True, slots=True)
class _Checked:
    facts: FactsRegistry | None
    registry: SchemeRegistry | None
    manifest: Manifest | None
    ruleset: RuleSet | None
    issues: list[Issue]


def _check(paths: RepoPaths, *, with_rules: bool = True) -> _Checked:
    issues: list[Issue] = []
    manifest = _try_manifest(paths, issues)
    selected = _try_selected(paths, issues)
    registry, reg_issues = check_registry(
        paths.registry, manifest, selected, label=paths.rel(paths.registry)
    )
    issues += reg_issues
    facts, fact_issues = check_facts(
        paths.facts, paths.rel(paths.facts), registry, manifest, selected
    )
    issues += fact_issues
    ruleset = None
    if with_rules and facts is not None and registry is not None:
        pages = processed_page_text(paths.processed_dir)
        ruleset, rule_issues = check_rules(paths.rules_dir, facts, registry, manifest, pages)
        issues += rule_issues
    return _Checked(facts, registry, manifest, ruleset, issues)


def validate(root: RootOption = None) -> None:
    """Validate the registry, the facts, every rule file (schema, facts, values, quotes) and the
    scenario tests."""
    checked = _check(RepoPaths.resolve(root))
    if checked.ruleset is not None:
        verified = sum(r.status == "verified" for r in checked.ruleset.rules)
        typer.echo(f"{len(checked.ruleset.rules)} rule(s), {verified} verified")
    raise typer.Exit(report_issues(checked.issues, "rules/ is valid"))


def _ready(paths: RepoPaths) -> tuple[Rulebook, dict[str, ScenarioFile]]:
    """The committed rules and scenarios, or exit 1 with a hint."""
    checked = _check(paths)
    if checked.ruleset is None or checked.registry is None or has_errors(checked.issues):
        typer.echo("The rules have errors: run `uv run brace rules validate`.", err=True)
        raise typer.Exit(1)
    scenarios = {
        r.scheme_id: ScenarioFile.model_validate(
            read_yaml(paths.rules_tests / f"{r.scheme_id}.yaml")
        )
        for r in checked.ruleset.rules
    }
    return Rulebook(checked.ruleset, checked.registry), scenarios


# --------------------------------------------------------------------------- draft
def _pick_schemes(
    registry: SchemeRegistry, scheme_id: str | None, everything: bool
) -> list[Scheme]:
    if everything == (scheme_id is not None):
        raise typer.BadParameter("give one scheme id, or --all")
    chosen = [s for s in registry.schemes if everything or s.scheme_id == scheme_id]
    if not chosen:
        raise typer.BadParameter(f"unknown scheme {scheme_id!r}")
    return chosen


def draft(
    scheme_id: Annotated[str | None, typer.Argument(help="Scheme to draft.")] = None,
    everything: Annotated[bool, typer.Option("--all", help="Every scheme.")] = False,
    force: Annotated[
        bool,
        typer.Option("--force", help="Redraft existing drafts (never verified rules)."),
    ] = False,
    out: Annotated[
        Path | None, typer.Option("--out", help="Write rules here instead of rules/schemes.")
    ] = None,
    chain: Annotated[
        str | None, typer.Option("--chain", help="LLM chain (default: DRAFT_CHAIN).")
    ] = None,
    root: RootOption = None,
) -> None:
    """Draft rules with an LLM from the official pages. Existing files are kept, quotes are checked,
    and the result is always `status: draft`."""
    paths = RepoPaths.resolve(root)
    checked = _check(paths, with_rules=False)
    if checked.facts is None or checked.registry is None:
        raise typer.Exit(report_issues(checked.issues, ""))
    settings = LLMSettings()
    llm = LLM(
        build_chain(settings.draft_chain if chain is None else chain, settings),
        LLMStore(paths.root / "var" / "llm_drafts.sqlite"),
        budgets=settings.budgets(),
        max_wait_s=60.0,
    )
    docs = checked.manifest.by_id() if checked.manifest is not None else None
    pages = processed_page_text(paths.processed_dir)
    folder = out or paths.rules_schemes
    failed = 0
    for s in _pick_schemes(checked.registry, scheme_id, everything):
        path = folder / f"{s.scheme_id}.yaml"
        # Read loosely: whatever else is wrong with the file, a human's verification must survive.
        verified = path.exists() and "status: verified" in path.read_text(encoding="utf-8")
        if path.exists() and (verified or not force):
            typer.echo(f"kept     {s.scheme_id}{' (verified)' if verified else ''}")
            continue
        try:
            d = draft_rule(s, checked.facts, docs, pages, llm)
        except (DraftError, LLMError) as exc:
            typer.echo(f"FAILED   {s.scheme_id}: {exc}", err=True)
            failed += 1
            continue
        header = (
            f"# {s.names.en}. DRAFT by an LLM: a human verifies it with "
            f"`uv run brace rules review {s.scheme_id}`.\n"
        )
        write_text_atomic(path, dump_rule(d.rule, header))
        notes = [f"{len(d.replaced)} node(s) made unclear"] if d.replaced else []
        notes += ["retried"] if d.retried else []
        typer.echo(f"drafted  {s.scheme_id}{f' ({", ".join(notes)})' if notes else ''}")
    if failed:
        raise typer.Exit(1)
    if out is None:
        book, scenarios = _ready(paths)
        write_text_atomic(
            paths.rules_draft_summary, draft_summary(book.ruleset, book.registry, scenarios)
        )
        typer.echo(f"wrote {paths.rel(paths.rules_draft_summary)}")


def render(root: RootOption = None) -> None:
    """Write every rule as readable English and Tamil to docs/reports/RULES_RENDERED.md."""
    paths = RepoPaths.resolve(root)
    book, _ = _ready(paths)
    write_text_atomic(paths.rules_rendered, rendered_rules(book.ruleset, book.registry))
    typer.echo(f"wrote {paths.rel(paths.rules_rendered)}")


# --------------------------------------------------------------------------- review (human only)
class _ReviewSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    reviewer_name: str = ""


class RichTerminal:
    """The real screen and keyboard."""

    def __init__(self) -> None:
        self._console = Console()

    def show(self, text: str) -> None:
        """Print a paragraph. No markup: page text may contain square brackets."""
        self._console.print(text, markup=False, highlight=False)
        self._console.print()

    def choose(self, actions: list[Action]) -> Action:
        """Ask until one action (or its first letter) is typed."""
        while True:
            answer = self.ask(" / ".join(f"[{a[0]}]{a[1:]}" for a in actions)).strip().lower()
            for action in actions:
                if answer and answer in (action, action[0]):
                    return action

    def ask(self, prompt: str) -> str:
        """Ask for a line of text."""
        self._console.print(prompt, markup=False, highlight=False, end=" > ")
        return input()

    def edit(self, path: Path) -> None:
        """Open the reviewer's editor (``$EDITOR``, else Notepad or nano)."""
        editor = os.environ.get("EDITOR") or ("notepad" if sys.platform == "win32" else "nano")
        command = [*shlex.split(editor, posix=sys.platform != "win32"), str(path)]
        subprocess.run(command, check=False)  # noqa: S603 - the reviewer's own editor


def review(
    scheme_id: Annotated[str, typer.Argument(help="Scheme to review.")], root: RootOption = None
) -> None:
    """HUMAN ONLY: check each condition against its source, then mark the rule verified."""
    name = _ReviewSettings().reviewer_name.strip()
    if not check_reviewer(sys.stdin.isatty(), name, lambda t: typer.echo(t, err=True)):
        raise typer.Exit(1)
    paths = RepoPaths.resolve(root)
    checked = _check(paths, with_rules=False)
    rule_path = paths.rules_schemes / f"{scheme_id}.yaml"
    if checked.facts is None or not rule_path.exists():
        typer.echo(f"No rule file for {scheme_id!r}, or rules/facts.yaml is invalid.", err=True)
        raise typer.Exit(1)
    done = review_rule(
        Review(
            rule_path=rule_path,
            tests_path=paths.rules_tests / f"{scheme_id}.yaml",
            facts=checked.facts,
            docs=checked.manifest.by_id() if checked.manifest is not None else None,
            pages=processed_page_text(paths.processed_dir),
            reviewer=name,
            today=today_ist(),
        ),
        RichTerminal(),
    )
    raise typer.Exit(0 if done else 1)


# --------------------------------------------------------------------------- bench
BENCH_FACTS: dict[str, Any] = {
    "age_years": 64,
    "gender": "female",
    "marital_status": "widowed",
    "is_bpl_household": True,
    "annual_family_income_inr": 90000,
    "fixed_assets_value_inr": 50000,
    "employment_status": "unemployed",
    "student_level": "not_studying",
}


def _quantiles(ms: list[float]) -> str:
    cuts = statistics.quantiles(ms, n=100)
    return f"p50 {cuts[49]:.2f} ms, p95 {cuts[94]:.2f} ms"


def _as_if_verified(ruleset: RuleSet) -> RuleSet:
    """Draft rules short-circuit, so time them as if verified. In memory only: never written, never
    served."""
    stamp = {"status": "verified", "verified_by": "bench", "verified_on": date(2000, 1, 1)}
    return replace(ruleset, rules=tuple(r.model_copy(update=stamp) for r in ruleset.rules))


async def _time_endpoint(service: EligibilityService, n: int) -> list[float]:
    app = create_app(Settings(app_env="test", log_level="ERROR"), service)
    out: list[float] = []
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://bench") as client:
        for _ in range(n):
            start = time.perf_counter()
            reply = await client.post("/v1/eligibility/evaluate", json={"facts": BENCH_FACTS})
            out.append((time.perf_counter() - start) * 1000)
            reply.raise_for_status()
    return out


def bench(
    n: Annotated[int, typer.Option("--n", min=20, help="Runs.")] = 500, root: RootOption = None
) -> None:
    """Time evaluating every scheme, in-process and through the API (ASGI, no network)."""
    paths = RepoPaths.resolve(root)
    book = load_rulebook(paths.rules_dir)
    book = replace(book, ruleset=_as_if_verified(book.ruleset))
    service = EligibilityService(
        book=book,
        docs=load_manifest(paths.manifest).by_id(),
        max_questions=load_thresholds(paths.thresholds).limits.max_next_questions,
        thresholds_version=load_thresholds(paths.thresholds).version,
    )
    engine: list[float] = []
    for _ in range(n):
        start = time.perf_counter()
        evaluate_all(book.ruleset, BENCH_FACTS, as_of=today_ist())
        engine.append((time.perf_counter() - start) * 1000)
    rules = len(book.ruleset.rules)
    typer.echo(f"engine   {rules} rules, n={n}: {_quantiles(engine)}")
    typer.echo(
        f"endpoint {rules} rules, n={n}: {_quantiles(asyncio.run(_time_endpoint(service, n)))}"
    )
