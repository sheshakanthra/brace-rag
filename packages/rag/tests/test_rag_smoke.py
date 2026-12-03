"""Smoke tests: package import, the ``ingest`` extra, and the versioned config files."""

import importlib.util
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

import brace_rag
from brace_rag.config import Thresholds, load_thresholds

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG = REPO_ROOT / "config"


def test_rag_imports_with_version() -> None:
    assert brace_rag.__version__


@pytest.mark.parametrize("module", ["pymupdf", "pytesseract", "tamil", "PIL"])
def test_ingest_extra_is_installed_in_dev(module: str) -> None:
    # The dev environment installs brace-rag[ingest] through brace-cli. The API image must not.
    assert importlib.util.find_spec(module) is not None, module


def test_thresholds_file_matches_schema_and_plan_defaults() -> None:
    t = load_thresholds(CONFIG / "thresholds.yaml")
    assert t.version >= 1
    # Defaults from docs/05-RAG-PIPELINE.md §14 (calibrated values replace them in Phase 06).
    assert t.retrieval.final_k <= t.retrieval.fused_k
    assert 0 < t.abstention.tau_retrieval < 1
    assert t.limits.max_next_questions == 3


def test_thresholds_rejects_unknown_keys(tmp_path: Path) -> None:
    raw = yaml.safe_load((CONFIG / "thresholds.yaml").read_text(encoding="utf-8"))
    raw["retrieval"]["typo_k"] = 5
    bad = tmp_path / "thresholds.yaml"
    bad.write_text(yaml.safe_dump(raw), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_thresholds(bad)


def test_thresholds_model_is_frozen() -> None:
    t = load_thresholds(CONFIG / "thresholds.yaml")
    with pytest.raises(ValidationError):
        t.version = 99
    assert isinstance(t, Thresholds)


@pytest.mark.parametrize("name", ["sections.yaml", "fact_lexicon.yaml"])
def test_stub_configs_parse_and_are_versioned(name: str) -> None:
    data = yaml.safe_load((CONFIG / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert data["version"] >= 1
