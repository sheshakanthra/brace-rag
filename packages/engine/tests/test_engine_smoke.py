"""Smoke test: the engine package imports and exposes a version."""

import brace_engine


def test_engine_imports_with_version() -> None:
    assert isinstance(brace_engine.__version__, str)
    assert brace_engine.__version__
