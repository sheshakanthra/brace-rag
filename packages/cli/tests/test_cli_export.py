"""`brace export openapi` (Phase 07): the committed API schema that web types are generated from."""

import json
import shutil
from pathlib import Path

from typer.testing import CliRunner

from brace_cli.export_cmd import openapi_schema
from brace_cli.main import app
from brace_cli.paths import RepoPaths, find_root

runner = CliRunner()
REPO = find_root(Path(__file__).resolve().parent)


def test_openapi_export_writes_every_v1_route(tmp_path: Path) -> None:
    for part in ("rules", "config"):
        shutil.copytree(REPO / part, tmp_path / part)
    (tmp_path / "data").mkdir()
    shutil.copy(REPO / "data" / "manifest.yaml", tmp_path / "data" / "manifest.yaml")
    shutil.copy(REPO / "pyproject.toml", tmp_path / "pyproject.toml")

    result = runner.invoke(app, ["export", "openapi", "--root", str(tmp_path)])

    assert result.exit_code == 0, result.output
    schema = json.loads((tmp_path / "apps" / "api" / "openapi.json").read_text("utf-8"))
    for path in ("/v1/ask", "/v1/ask/stream", "/v1/eligibility/evaluate", "/v1/sources/{chunk_id}"):
        assert path in schema["paths"]
    assert "AskResponse" in schema["components"]["schemas"]


def test_committed_openapi_matches_the_app() -> None:
    """Drift check: run `brace export openapi`, then `pnpm run gen:api`, when this fails."""
    committed = json.loads((REPO / "apps" / "api" / "openapi.json").read_text("utf-8"))
    assert committed == openapi_schema(RepoPaths.resolve(REPO))
