"""Smoke tests: every planned group and stub subcommand is wired and exits cleanly."""

import io

import pytest
from typer.testing import CliRunner

from brace_cli.main import STUB_GROUPS, app, force_utf8

runner = CliRunner()

EXPECTED_GROUPS = ["corpus", "ingest", "index", "search", "rules", "golden", "eval", "export"]


def test_help_lists_every_group() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for group in EXPECTED_GROUPS:
        assert group in result.output


@pytest.mark.parametrize(
    ("group", "name"),
    [(group, stub.name) for group, (_, stubs) in STUB_GROUPS.items() for stub in stubs],
)
def test_stub_subcommands_print_todo_and_exit_zero(group: str, name: str) -> None:
    result = runner.invoke(app, [group, name])
    assert result.exit_code == 0, result.output
    assert "TODO: Phase" in result.output


def test_search_help_lists_planned_options() -> None:
    result = runner.invoke(app, ["search", "--help"])
    assert result.exit_code == 0, result.output
    for option in ("--lang", "--en", "--ta", "--k", "--explain"):
        assert option in result.output


def test_version() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.output.strip()


def test_force_utf8_fixes_windows_ansi_codepage_streams() -> None:
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    force_utf8(stream)
    stream.write("நலத்திட்டம்")
    stream.flush()
    assert raw.getvalue().decode("utf-8") == "நலத்திட்டம்"


def test_force_utf8_ignores_non_reconfigurable_streams() -> None:
    buffer = io.StringIO()
    force_utf8(buffer)  # must not raise
    buffer.write("நலத்திட்டம்")
    assert buffer.getvalue() == "நலத்திட்டம்"
