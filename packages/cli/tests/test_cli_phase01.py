"""Phase 01 commands end to end: the committed files validate, schemas are current, and the commands
work in a scratch repo."""

import shutil
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from brace_cli.main import app
from brace_cli.paths import find_root
from brace_cli.schemas import stale_schemas

runner = CliRunner()
REPO = find_root(Path(__file__).resolve().parent)
COPY = [
    "data/manifest.yaml",
    "data/schemes.selected.yaml",
    "rules/registry.yaml",
    "rules/facts.yaml",
    "eval/golden/golden.template.yaml",
]


def invoke(*args: str) -> tuple[int, str]:
    result = runner.invoke(app, list(args))
    return result.exit_code, result.output


@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text("[tool.uv.workspace]\nmembers = []\n")
    for rel in COPY:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, tmp_path / rel)
    return tmp_path


@pytest.mark.parametrize(
    ("group", "ok"),
    [
        ("corpus", "data/manifest.yaml is valid"),
        ("rules", "rules/registry.yaml and rules/facts.yaml are valid"),
        ("golden", " item(s) valid: 0 error(s)"),
    ],
)
def test_committed_files_validate(group: str, ok: str) -> None:
    code, out = invoke(group, "validate", "--root", str(REPO))
    assert code == 0, out
    assert ok in out
    assert "ERROR" not in out


def test_committed_json_schemas_are_current() -> None:
    assert stale_schemas(REPO) == [], "run `uv run brace schemas` and commit the result"
    code, out = invoke("schemas", "--check", "--root", str(REPO))
    assert code == 0, out


def test_schemas_check_fails_when_stale(scratch: Path) -> None:
    code, _ = invoke("schemas", "--check", "--root", str(scratch))
    assert code != 0
    code, _ = invoke("schemas", "--root", str(scratch))
    assert code == 0
    assert stale_schemas(scratch) == []


def test_golden_stats_writes_report(scratch: Path) -> None:
    code, out = invoke("golden", "stats", "--root", str(scratch))
    assert code == 0, out
    report = (scratch / "eval/golden/STATS.md").read_text(encoding="utf-8")
    assert "Excluded: 3 `example: true` item(s)" in report
    assert "`pm-kisan`" in report


def test_golden_validate_reports_errors(scratch: Path) -> None:
    golden = scratch / "eval/golden/golden.yaml"
    items = yaml.safe_load((scratch / "eval/golden/golden.template.yaml").read_text("utf-8"))
    items[0]["scheme_ids"] = ["no-such-scheme"]
    golden.write_text(yaml.safe_dump(items, allow_unicode=True), encoding="utf-8")
    code, out = invoke("golden", "validate", "--root", str(scratch))
    assert code == 1
    assert "eval/golden/golden.yaml#ex001" in out
    assert "unknown scheme_id 'no-such-scheme'" in out


def test_rules_validate_reports_bad_facts(scratch: Path) -> None:
    facts = scratch / "rules/facts.yaml"
    data = yaml.safe_load(facts.read_text("utf-8"))
    data["facts"]["age_years"]["used_by"][0]["scheme_id"] = "ghost-scheme"
    facts.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    code, out = invoke("rules", "validate", "--root", str(scratch))
    assert code == 1
    assert "ghost-scheme" in out
