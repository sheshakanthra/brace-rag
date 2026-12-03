"""Phase 02 commands end to end in a scratch repo: corpus scope, ingest run (fixture PDF, fake
Tesseract check, whitespace tokens), sections-sample and sections-score."""

import shutil
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from brace_cli import ingest_cmd
from brace_cli.main import app
from brace_cli.paths import find_root
from brace_rag.ingest.pipeline import OcrUnavailableError

runner = CliRunner()
REPO = find_root(Path(__file__).resolve().parent)
FIXTURE = REPO / "packages" / "rag" / "tests" / "fixtures" / "ingest_sample.pdf"
DOC_ID = "sample-note-en"


def invoke(*args: str) -> tuple[int, str]:
    result = runner.invoke(app, list(args))
    return result.exit_code, result.output


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


@pytest.fixture
def scratch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "pyproject.toml").write_text("[tool.uv.workspace]\nmembers = []\n")
    for rel in ["config/ingest.yaml", "config/sections.yaml", "rules/facts.yaml"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, tmp_path / rel)
    _write(
        tmp_path / "data" / "manifest.yaml",
        {
            "version": 1,
            "documents": [
                {
                    "doc_id": DOC_ID,
                    "scheme_ids": ["sample-scheme"],
                    "title": {"en": "Sample Policy Note", "ta": None},
                    "lang": "en",
                    "doc_type": "policy_note",
                    "source_url": "https://cms.tn.gov.in/docs/sample.pdf",
                    "publisher": "Sample Department",
                    "pages": 4,
                }
            ],
        },
    )
    _write(
        tmp_path / "rules" / "registry.yaml",
        {
            "version": 1,
            "schemes": [
                {
                    "scheme_id": "sample-scheme",
                    "names": {"en": "Sample Assistance Scheme", "ta": None},
                    "aliases": {"en": [], "ta": [], "tanglish": []},
                    "level": "state",
                    "department": {"en": "Sample Department", "ta": None},
                    "categories": ["pension"],
                    "beneficiary_tags": ["elderly"],
                    "doc_ids": [DOC_ID],
                    "scheme_status": "active",
                    "status_evidence": [],
                    "eligibility_pages": [{"doc_id": DOC_ID, "page": 1}],
                    "needs_review": False,
                    "notes": "",
                }
            ],
        },
    )
    (tmp_path / "data" / "raw").mkdir(parents=True)
    shutil.copy(FIXTURE, tmp_path / "data" / "raw" / f"{DOC_ID}.pdf")
    monkeypatch.setattr(ingest_cmd, "check_tesseract", lambda _lang: "tesseract (fake)")
    return tmp_path


def test_scope_then_run_then_sections(scratch: Path) -> None:
    root = str(scratch)
    code, out = invoke("corpus", "scope", "--context", "2", "--write", "--root", root)
    assert code == 0, out
    assert "1-3" in out
    manifest = yaml.safe_load((scratch / "data" / "manifest.yaml").read_text(encoding="utf-8"))
    assert manifest["documents"][0]["ingest_pages"] == ["1-3"]  # p4 (image-only) out of scope

    code, out = invoke("ingest", "run", "--workers", "1", "--fast-tokens", "--root", root)
    assert code == 0, out
    assert "1/1 docs, 3 pages" in out
    summary = (scratch / "docs" / "reports" / "INGESTION_SUMMARY.md").read_text(encoding="utf-8")
    assert DOC_ID in summary
    assert "Method mix" in summary
    samples = (scratch / "docs" / "reports" / "INGESTION_SAMPLES.md").read_text(encoding="utf-8")
    assert "Sample Assistance Scheme" in samples

    code, out = invoke("ingest", "sections-sample", "--n", "3", "--root", root)
    assert code == 0, out
    sample_path = scratch / "data" / "labels" / "sections.sample.yaml"
    sample = yaml.safe_load(sample_path.read_text(encoding="utf-8"))
    assert all(it["label"] is None for it in sample["items"])
    assert "predicted" not in sample_path.read_text(encoding="utf-8")

    code, out = invoke("ingest", "sections-sample", "--root", root)
    assert code == 1  # refuses to overwrite labels

    for it in sample["items"]:
        it["label"] = "general"
    _write(sample_path, sample)
    code, out = invoke("ingest", "sections-score", "--root", root)
    assert code == 0, out
    assert "section accuracy:" in out


def test_run_stops_without_tesseract(scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(lang: str) -> str:
        raise OcrUnavailableError("tesseract not found")

    monkeypatch.setattr(ingest_cmd, "check_tesseract", missing)
    code, out = invoke("ingest", "run", "--root", str(scratch))
    assert code == 2
    assert "Install Tesseract" in out
