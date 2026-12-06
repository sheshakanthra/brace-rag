"""Repository layout (docs/02-ARCHITECTURE.md §5) and small helpers shared by CLI commands."""

import tomllib
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import typer

from brace_rag.issues import Issue

IST = timezone(timedelta(hours=5, minutes=30), "IST")


def today_ist() -> date:
    """Today's date in India (fixed UTC+05:30; no tz database needed on Windows)."""
    return datetime.now(IST).date()


def find_root(start: Path) -> Path:
    """The nearest ancestor of ``start`` whose ``pyproject.toml`` declares the uv workspace."""
    for folder in [start, *start.parents]:
        candidate = folder / "pyproject.toml"
        if candidate.is_file():
            data = tomllib.loads(candidate.read_text(encoding="utf-8"))
            if "workspace" in data.get("tool", {}).get("uv", {}):
                return folder
    raise typer.BadParameter(
        f"no BRACE workspace (pyproject.toml with [tool.uv.workspace]) above {start}"
    )


@dataclass(frozen=True, slots=True)
class RepoPaths:
    """Every file the corpus, rules and golden commands read or write."""

    root: Path

    @classmethod
    def resolve(cls, root: Path | None) -> "RepoPaths":
        """Use ``root`` if given, else search upward from the current directory."""
        return cls((root or find_root(Path.cwd())).resolve())

    @property
    def manifest(self) -> Path:
        return self.root / "data" / "manifest.yaml"

    @property
    def selected(self) -> Path:
        return self.root / "data" / "schemes.selected.yaml"

    @property
    def raw_dir(self) -> Path:
        return self.root / "data" / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.root / "data" / "processed"

    @property
    def ingest_config(self) -> Path:
        return self.root / "config" / "ingest.yaml"

    @property
    def sections_config(self) -> Path:
        return self.root / "config" / "sections.yaml"

    @property
    def sections_sample(self) -> Path:
        return self.root / "data" / "labels" / "sections.sample.yaml"

    @property
    def ingestion_summary(self) -> Path:
        return self.root / "docs" / "reports" / "INGESTION_SUMMARY.md"

    @property
    def ingestion_samples(self) -> Path:
        return self.root / "docs" / "reports" / "INGESTION_SAMPLES.md"

    @property
    def manual_downloads(self) -> Path:
        return self.raw_dir / "MANUAL_DOWNLOADS.md"

    @property
    def audit_report(self) -> Path:
        return self.root / "docs" / "reports" / "CORPUS_AUDIT.md"

    @property
    def registry(self) -> Path:
        return self.root / "rules" / "registry.yaml"

    @property
    def rules_dir(self) -> Path:
        return self.root / "rules"

    @property
    def rules_schemes(self) -> Path:
        return self.root / "rules" / "schemes"

    @property
    def rules_tests(self) -> Path:
        return self.root / "rules" / "tests"

    @property
    def rules_draft_summary(self) -> Path:
        return self.root / "docs" / "reports" / "RULES_DRAFT_SUMMARY.md"

    @property
    def rules_rendered(self) -> Path:
        return self.root / "docs" / "reports" / "RULES_RENDERED.md"

    @property
    def facts(self) -> Path:
        return self.root / "rules" / "facts.yaml"

    @property
    def golden(self) -> Path:
        return self.root / "eval" / "golden" / "golden.yaml"

    @property
    def golden_template(self) -> Path:
        return self.root / "eval" / "golden" / "golden.template.yaml"

    @property
    def golden_stats(self) -> Path:
        return self.root / "eval" / "golden" / "STATS.md"

    @property
    def split_config(self) -> Path:
        return self.root / "eval" / "golden" / "split_config.yaml"

    @property
    def chunks(self) -> Path:
        return self.processed_dir / "chunks.jsonl"

    @property
    def thresholds(self) -> Path:
        return self.root / "config" / "thresholds.yaml"

    @property
    def index_dir(self) -> Path:
        return self.root / "data" / "index"

    @property
    def embedding_cache_dir(self) -> Path:
        return self.root / "data" / "index" / "cache"

    @property
    def qdrant_path(self) -> Path:
        return self.root / "var" / "qdrant"

    @property
    def eval_reports(self) -> Path:
        return self.root / "eval" / "reports"

    @property
    def retrieval_baseline(self) -> Path:
        return self.root / "eval" / "baselines" / "retrieval.json"

    def rel(self, path: Path) -> str:
        """``path`` relative to the repo root, with forward slashes."""
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return path.as_posix()


def report_issues(issues: list[Issue], ok_message: str) -> int:
    """Print issues (errors first) and a summary; return the exit code (1 if any error)."""
    for issue in sorted(issues, key=lambda i: i.level != "error"):
        typer.echo(str(issue), err=issue.level == "error")
    errors = sum(i.level == "error" for i in issues)
    warnings = len(issues) - errors
    summary = f"{errors} error(s), {warnings} warning(s)"
    typer.echo(f"{ok_message}: {summary}" if errors == 0 else f"FAILED: {summary}")
    return 1 if errors else 0
