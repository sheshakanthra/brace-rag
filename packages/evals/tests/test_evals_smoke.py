"""Smoke test: the evals package imports alongside its workspace dependencies."""

import brace_engine
import brace_evals
import brace_rag


def test_evals_imports_with_workspace_deps() -> None:
    assert brace_evals.__version__
    assert brace_engine.__version__
    assert brace_rag.__version__
