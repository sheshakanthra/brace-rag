"""Layout reading on the fixture PDF, rule grids, OCR geometry and the in-process pipeline."""

import shutil
from pathlib import Path

import pytest
from ingest_fakes import FIXTURE_PDF, layout, line

from brace_rag.corpus.manifest import Manifest
from brace_rag.corpus.registry import SchemeRegistry
from brace_rag.ingest.config import IngestConfig
from brace_rag.ingest.extract import grid_from_rules, open_pdf, read_layout
from brace_rag.ingest.ocr import lines_from_data, unrotate
from brace_rag.ingest.pipeline import load_chunks, load_pages, run_ingest
from brace_rag.ingest.structure import load_sections
from brace_rag.ingest.tokens import whitespace_counter

HERE = Path(__file__).parent
PDF = HERE / FIXTURE_PDF
ROOT = HERE.parents[2]


# --------------------------------------------------------------------------- fixture layout
def test_fixture_pdf_layout() -> None:
    with open_pdf(PDF) as doc:
        layouts = [read_layout(doc[i], i + 1) for i in range(len(doc))]
    assert len(layouts) == 4
    assert "1.1 Sample Assistance Scheme" in layouts[0].text
    assert any(s.bold for b in layouts[0].blocks for ln in b.lines for s in ln.spans)
    (tab,) = layouts[1].tables
    cells = [[c.text if c else None for c in row] for row in tab.rows]
    assert cells == [["Item", "Amount", "Unit"], ["Grant", "5,000", "Rs."], ["Kit", "2,000", "Rs."]]
    assert layouts[3].text == ""
    assert layouts[3].image_count == 1


# --------------------------------------------------------------------------- rule grids
def _h(y: float, x0: float, x1: float) -> tuple[float, float, float, float]:
    return (x0, y - 0.4, x1, y + 0.4)


def _v(x: float, y0: float, y1: float) -> tuple[float, float, float, float]:
    return (x - 0.4, y0, x + 0.4, y1)


def test_grid_from_rules_with_a_spanned_header_cell() -> None:
    rules = [_h(y, 0, 300) for y in (0, 20, 40)]
    rules += [
        _v(0, 0, 40),
        _v(300, 0, 40),
        _v(100, 0, 40),
        _v(200, 20, 40),
    ]  # no rule at 200 in row 1
    ((bbox, rows),) = grid_from_rules(rules)
    assert bbox == pytest.approx((0, 0, 300, 40))
    assert rows[0][0] == pytest.approx((0, 0, 100, 20))
    assert rows[0][1] == pytest.approx((100, 0, 300, 20))  # spans two columns
    assert rows[0][2] is None
    assert [len(r) for r in rows] == [3, 3]


def test_grid_needs_enough_rules() -> None:
    assert grid_from_rules([_h(0, 0, 100), _v(0, 0, 50)]) == []


# --------------------------------------------------------------------------- OCR geometry
@pytest.mark.parametrize("rotate", [0, 90, 270])
def test_unrotate_inverts_the_upright_turn(rotate: int) -> None:
    w, h = 40.0, 100.0  # unrotated crop size
    point = (7.0, 13.0)
    # forward turns as applied to the crop (PIL rotate -90 = clockwise, +90 = counter-clockwise)
    forward = {
        0: lambda x, y: (x, y),
        90: lambda x, y: (h - y, x),
        270: lambda x, y: (y, w - x),
    }[rotate]
    assert unrotate(rotate, w, h)(*forward(*point)) == pytest.approx(point)


def test_lines_from_data_groups_words_and_maps_to_points() -> None:
    data = {
        "text": ["மகளிர்", "உரிமை", "", "next"],
        "conf": [90, 80, -1, 70],
        "block_num": [1, 1, 1, 2],
        "par_num": [1, 1, 1, 1],
        "line_num": [1, 1, 1, 1],
        "left": [10, 60, 0, 10],
        "top": [10, 12, 0, 50],
        "width": [40, 40, 0, 30],
        "height": [20, 20, 0, 20],
    }
    res = lines_from_data(data, lambda u, v: (u / 2, v / 2))
    assert [ln.text for ln in res.lines] == ["மகளிர் உரிமை", "next"]
    assert res.lines[0].bbox == (5.0, 5.0, 50.0, 16.0)
    assert res.lines[0].confs == (90.0, 80.0)


def test_layout_rotation_needs_enough_rotated_text() -> None:
    upright = [line("x" * 50, 80)]
    rotated = [line("y" * 120, 100 + i, rotation=90) for i in range(2)]
    assert layout(upright).rotation() == 0
    assert layout(upright + rotated).rotation() == 90
    assert layout(upright + rotated[:1] + [line("z" * 900, 300)]).rotation() == 0


# --------------------------------------------------------------------------- pipeline
def test_run_ingest_on_the_fixture(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    shutil.copy(PDF, raw / "sample-note-en.pdf")
    manifest = Manifest.model_validate(
        {
            "version": 1,
            "documents": [
                {
                    "doc_id": "sample-note-en",
                    "scheme_ids": ["sample-scheme"],
                    "title": {"en": "Sample Policy Note"},
                    "lang": "en",
                    "doc_type": "policy_note",
                    "source_url": "https://www.tn.gov.in/sample.pdf",
                    "publisher": "Sample Department",
                    "pages": 4,
                    "ingest_pages": ["1-3"],  # page 4 (image-only) would need Tesseract
                }
            ],
        }
    )
    registry = SchemeRegistry.model_validate({"version": 1, "schemes": []})
    lexicon = load_sections(ROOT / "config" / "sections.yaml")
    out = tmp_path / "processed"

    def run() -> list[str]:
        run_ingest(
            manifest, registry, lexicon, IngestConfig(), whitespace_counter, raw, out, workers=1
        )
        return [c.chunk_id for c in load_chunks(out / "chunks.jsonl")]

    first = run()
    pages = load_pages(out, "sample-note-en")
    assert [p.page for p in pages] == [1, 2, 3]
    assert {p.extraction_method for p in pages} == {"text"}
    assert all("Sample Department Policy Note" not in p.text for p in pages)  # running header
    chunks = load_chunks(out / "chunks.jsonl")
    assert chunks
    assert any("| Grant | 5,000 | Rs. |" in c.text for c in chunks)
    assert first == run()  # second run (from the extraction cache) gives the same ids
