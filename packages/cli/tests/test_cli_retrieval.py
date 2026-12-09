"""Retrieval and answer commands end to end in a scratch repo with fake models and embedded Qdrant:
index build / status / export / load / alias, search, eval retrieval / latency / bakeoff, and
(Phase 05) eval full / tanglish with a scripted LLM.

The golden file written here is an invented test fixture inside tmp_path, not the golden set.
"""

import json
import shutil
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from brace_cli import eval_cmd, runtime
from brace_cli.answer_eval_cmd import pick_items
from brace_cli.main import app
from brace_cli.paths import find_root
from brace_evals.bakeoff import BakeoffConfig
from brace_evals.golden import GoldenItem
from brace_rag.index.embed import FakeEmbedder
from brace_rag.ingest.models import Chunk
from brace_rag.llm import LLM, FakeProvider, Link
from brace_rag.retrieve.rerank import FakeReranker

runner = CliRunner()
REPO = find_root(Path(__file__).resolve().parent)
DOC = "sample-note-en"


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _chunk(page: int, text: str, section: str = "general") -> Chunk:
    return Chunk(
        chunk_id=f"{page:016x}",
        doc_id=DOC,
        scheme_ids=["sample-scheme"],
        section=section,  # type: ignore[arg-type]
        lang="en",
        page_start=page,
        page_end=page,
        heading_path=[],
        text=text,
        embed_text=text,
        numbers=[],
        tokens=len(text.split()),
        extraction_methods=["text"],
        min_quality=1.0,
    )


TEXTS = [
    "Sample Assistance Scheme gives seeds to farmers each season.",
    "Applicants must hold land records and live in the district.",
    "Apply at the village office with an identity proof.",
    "Fishermen receive boat repair loans under another programme.",
]


@pytest.fixture
def scratch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "pyproject.toml").write_text("[tool.uv.workspace]\nmembers = []\n")
    for rel in ["config/thresholds.yaml", "rules/facts.yaml", "eval/golden/split_config.yaml"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, tmp_path / rel)
    _write(
        tmp_path / "data" / "manifest.yaml",
        {
            "version": 1,
            "documents": [
                {
                    "doc_id": DOC,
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
                    "aliases": {"en": [], "ta": [], "tanglish": ["sample udhavi thittam"]},
                    "level": "state",
                    "department": {"en": "Sample Department", "ta": None},
                    "categories": ["pension"],
                    "beneficiary_tags": ["elderly"],
                    "doc_ids": [DOC],
                    "scheme_status": "active",
                    "status_evidence": [],
                    "eligibility_pages": [{"doc_id": DOC, "page": 2}],
                    "needs_review": False,
                    "notes": "",
                }
            ],
        },
    )
    chunks = tmp_path / "data" / "processed" / "chunks.jsonl"
    chunks.parent.mkdir(parents=True)
    chunks.write_text(
        "".join(_chunk(i + 1, t).model_dump_json() + "\n" for i, t in enumerate(TEXTS)),
        encoding="utf-8",
    )
    monkeypatch.setattr(runtime, "make_embedder", lambda _model="x": FakeEmbedder())
    monkeypatch.setattr(runtime, "make_reranker", lambda _model="x": FakeReranker())
    monkeypatch.delenv("QDRANT_URL", raising=False)
    monkeypatch.delenv("QDRANT_PATH", raising=False)
    return tmp_path


def run(root: Path, *args: str) -> tuple[int, str]:
    res = runner.invoke(app, [*args, "--root", str(root)])
    return res.exit_code, res.output


def test_index_build_status_export_load_alias(scratch: Path) -> None:
    code, out = run(scratch, "index", "build")
    assert code == 0, out
    assert "built chunks_" in out
    assert "4 embedded" in out
    name = out.split("built ")[1].split(":")[0]
    code, out = run(scratch, "index", "status")
    assert code == 0, out
    assert f"{name}" in out
    assert "<- chunks" in out
    code, out = run(scratch, "index", "export")
    assert code == 0, out
    assert "data/index/chunks.parquet" in out
    meta = json.loads((scratch / "data" / "index" / "meta.json").read_text(encoding="utf-8"))
    assert meta["count"] == 4
    code, out = run(
        scratch,
        "index",
        "load",
        "--qdrant-path",
        str(scratch / "var" / "q2"),
        "--collection",
        "copy",
    )
    assert code == 0, out
    assert "loaded copy: 4 points" in out
    code, out = run(scratch, "index", "alias", "--to", name)
    assert code == 0, out
    assert f"previous: {name}" in out
    code, out = run(scratch, "index", "alias", "--to", "missing")
    assert code == 1


def test_index_build_without_chunks_fails(scratch: Path) -> None:
    (scratch / "data" / "processed" / "chunks.jsonl").unlink()
    code, out = run(scratch, "index", "build")
    assert code == 1
    assert "make ingest" in out


def test_export_without_alias_fails(scratch: Path) -> None:
    code, out = run(scratch, "index", "export")
    assert code == 1
    assert "no `chunks` alias" in out


def test_search_prints_ranked_results(scratch: Path) -> None:
    assert run(scratch, "index", "build")[0] == 0
    code, out = run(scratch, "search", "Sample Assistance Scheme land records", "--explain")
    assert code == 0, out
    assert "scheme filter: sample-scheme" in out
    assert "#1 sample-note-en p" in out
    assert "rerank=-" in out  # off by default (ADR-025)
    code, out = run(scratch, "search", "Sample Assistance Scheme", "--explain", "--rerank")
    assert code == 0, out
    assert "rerank=0." in out
    code, out = run(scratch, "search", "boat loans", "--k", "1", "--no-rerank", "--lang", "en")
    assert code == 0, out
    assert out.count("#") == 1
    assert run(scratch, "search", "x", "--lang", "fr")[0] != 0


def _golden(root: Path, verified: bool) -> None:
    _write(
        root / "eval" / "golden" / "golden.yaml",
        [
            {
                "id": f"t{i:03d}",
                "question": "Who can apply for the Sample Assistance Scheme?",
                "lang": "en",
                "script": "latin",
                "category": "scheme_info",
                "scheme_ids": ["sample-scheme"],
                "expected_behavior": "answer",
                "gold_evidence": [{"doc_id": DOC, "page": 2, "quote": TEXTS[1]}],
                "author": "T",
                "created_on": "2026-12-03",
                "verified": verified,
            }
            for i in range(1, 9)
        ],
    )


def test_eval_retrieval_with_no_verified_items_reports_na(scratch: Path) -> None:
    _golden(scratch, verified=False)
    assert run(scratch, "index", "build")[0] == 0
    code, out = run(scratch, "eval", "retrieval", "--split", "dev")
    assert code == 0, out
    assert "N=0" in out
    assert "recall@5=n/a" in out
    md = next((scratch / "eval" / "reports").glob("*-dev/retrieval.md")).read_text(encoding="utf-8")
    assert "every metric is **n/a**" in md


def test_eval_retrieval_scores_and_gates(scratch: Path) -> None:
    _golden(scratch, verified=True)
    assert run(scratch, "index", "build")[0] == 0
    code, out = run(scratch, "eval", "retrieval", "--split", "test", "--write-baseline")
    assert code == 0, out
    assert "recall@5=1.000" in out
    out_json = next((scratch / "eval" / "reports").glob("*-test/retrieval.json"))
    assert json.loads(out_json.read_text("utf-8"))["provenance"]["reranker"] == "none"
    base = json.loads((scratch / "eval" / "baselines" / "retrieval.json").read_text("utf-8"))
    assert base["metrics"]["recall@5"] == 1.0
    code, out = run(scratch, "eval", "retrieval", "--split", "test", "--ci")
    assert code == 0, out
    base["metrics"]["recall@5"] = 2.0  # an impossible floor forces a regression
    (scratch / "eval" / "baselines" / "retrieval.json").write_text(json.dumps(base), "utf-8")
    code, out = run(scratch, "eval", "retrieval", "--split", "test", "--ci")
    assert code == 1
    assert "REGRESSION recall@5" in out


def test_eval_retrieval_rejects_bad_options(scratch: Path) -> None:
    assert run(scratch, "eval", "retrieval", "--split", "x")[0] != 0
    assert run(scratch, "eval", "retrieval", "--split", "dev", "--write-baseline")[0] != 0


def test_eval_latency_writes_percentiles(scratch: Path) -> None:
    assert run(scratch, "index", "build")[0] == 0
    code, out = run(scratch, "eval", "latency", "--n", "5", "--warmup", "1")
    assert code == 0, out
    assert "| total |" in out
    data = json.loads(
        next((scratch / "eval" / "reports").glob("*-latency/latency.json")).read_text("utf-8")
    )
    assert data["n"] == 5


def test_eval_bakeoff_with_fake_models(scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        eval_cmd,
        "DEFAULT_CONFIGS",
        (
            BakeoffConfig("baseline"),
            BakeoffConfig("no-rerank", reranker="none"),
            BakeoffConfig("dense-only", sparse=False),
        ),
    )
    code, out = run(scratch, "eval", "bakeoff", "--only", "baseline,no-rerank,dense-only")
    assert code == 0, out
    md = next((scratch / "eval" / "reports").glob("*-bakeoff/bakeoff.md")).read_text("utf-8")
    assert "registry probe" in md
    assert md.count("| baseline |") == 1


# --------------------------------------------------------------------------- eval full / tanglish
def _item(item_id: str, lang: str, category: str) -> GoldenItem:
    return GoldenItem.model_construct(id=item_id, lang=lang, category=category)


def test_pick_items_mixes_languages_and_categories() -> None:
    items = [
        _item("a1", "en", "scheme_info"),
        _item("a2", "en", "scheme_info"),
        _item("a3", "en", "documents"),
        _item("a4", "ta", "scheme_info"),
        _item("a5", "mixed", "scheme_info"),
    ]
    picked = [i.id for i in pick_items(items, 5)]
    assert picked == ["a4", "a1", "a5", "a3", "a2"]  # ta, en, mixed; a new category first
    assert [i.id for i in pick_items(list(reversed(items)), 3)] == picked[:3]


UNDERSTOOD = {
    "lang": "en",
    "intent": "scheme_info",
    "scheme_mentions": ["Sample Assistance Scheme"],
    "proposed_facts": {},
    "query_en": "Sample Assistance Scheme land records",
    "query_ta": "உதவித் திட்டம்",
    "needs_eligibility": False,
    "confidence": 0.9,
}


def _script_llms(
    monkeypatch: pytest.MonkeyPatch, answer: str | None, understood: int = 1
) -> dict[str, FakeProvider]:
    """Replace the real chains; ``answer=None`` means that every provider is down."""
    replies = {
        "understand": FakeProvider(*[json.dumps(UNDERSTOOD, ensure_ascii=False)] * understood),
        "generate": FakeProvider(
            *([json.dumps({"answer_md": answer, "citations": [1]})] if answer else [])
        ),
        "judge": FakeProvider('{"leaks": []}'),
    }

    def make_llm(task: str, _paths: object, *, on_call: object = None, **_: object) -> LLM:
        link = Link("fake", "fake-1", replies[task])
        return LLM((link,), sleep=lambda _: None, on_call=on_call)  # type: ignore[arg-type]

    monkeypatch.setattr(runtime, "make_llm", make_llm)
    return replies


@pytest.fixture
def answer_repo(scratch: Path) -> Path:
    """The scratch repo plus what the answer pipeline loads: lexicons, rules and a golden item."""
    for path in (REPO / "config").glob("*_lexicon.yaml"):
        shutil.copy(path, scratch / "config" / path.name)
    (scratch / "rules" / "schemes").mkdir(exist_ok=True)
    thresholds = scratch / "config" / "thresholds.yaml"
    text = thresholds.read_text(encoding="utf-8")
    assert "tau_retrieval: 0.30" in text  # the fake embedder's cosines mean nothing
    thresholds.write_text(
        text.replace("tau_retrieval: 0.30", "tau_retrieval: 0.0"), encoding="utf-8"
    )
    _golden(scratch, verified=False)
    assert run(scratch, "index", "build")[0] == 0
    return scratch


def test_eval_full_writes_an_unscored_report(
    answer_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _script_llms(monkeypatch, "Applicants must hold land records [1].")
    code, out = run(answer_repo, "eval", "full", "--limit", "1")
    assert code == 0, out
    report = next((answer_repo / "eval" / "reports").glob("*-dev-smoke"))
    data = json.loads((report / "full.json").read_text(encoding="utf-8"))
    assert data["scored"] is False
    assert len(data["items"]) == 1
    md = (report / "full.md").read_text(encoding="utf-8")
    assert "not a measurement" in md
    assert "understand@" in md
    assert "| Verdict leaks (judge, every answer) | = 0 | 0 of 1 | ✅ | ✅ |" in md
    assert data["verdict_leaks"]["passed"] is True


def test_eval_full_with_the_llm_down_never_answers(
    answer_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _script_llms(monkeypatch, None, understood=0)
    code, out = run(answer_repo, "eval", "full", "--limit", "1")
    assert code == 0, out
    report = next((answer_repo / "eval" / "reports").glob("*-dev-smoke"))
    item = json.loads((report / "full.json").read_text(encoding="utf-8"))["items"][0]
    assert item["response"]["mode"] != "answer"


def test_eval_full_keeps_the_test_split_unseen(answer_repo: Path) -> None:
    assert run(answer_repo, "eval", "full", "--split", "test")[0] != 0
    assert run(answer_repo, "eval", "full", "--ids", "nope")[0] == 1


def test_eval_tanglish_compares_with_and_without_the_variants(
    answer_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fakes = _script_llms(monkeypatch, None, understood=2)
    code, out = run(answer_repo, "eval", "tanglish")
    assert code == 0, out
    assert "| tanglish | 1 |" in out
    assert "fallbacks: 0" in out
    assert len(fakes["understand"].calls) == 2
