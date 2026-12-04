"""Regression test on the real Tamil Policy Note pages: OCR digit misreads (1 -> 4) are corrected
from the text layer (Phase 03). ``slow``: needs data/raw PDFs and Tesseract; skipped otherwise.

Expected values are the PDF text layer's (and the English edition's) figures for each page.
"""

import re
import shutil
from pathlib import Path

import pytest

from brace_rag.corpus.manifest import load_manifest
from brace_rag.ingest.config import load_ingest_config
from brace_rag.ingest.pipeline import PageTask, extract_page

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "data" / "raw"

# (doc_id, page, value that must appear, OCR misreading that must not)
CASES = [
    ("tn-pn-2026-27-swwe-ta", 25, "1,000", "4,000"),
    ("tn-pn-2026-27-wdap-ta", 77, "1,000", "4,000"),
    ("tn-pn-2026-27-bcmbc-ta", 14, "1.00", "4.00"),
    ("tn-pn-2026-27-fisheries-ta", 27, "1,500", "4500"),
    ("tn-pn-2026-27-rd-ta", 295, "12,000", "42,000"),
    ("tn-pn-2026-27-rd-ta", 295, "1.20", "ரூ.20 "),
    ("tn-pn-2026-27-hfw-ta", 24, "1,329", "4,329"),
]


def _numbers(text: str) -> list[str]:
    return re.findall(r"\d[\d,.]*\d|\d", text)


@pytest.mark.slow
@pytest.mark.parametrize(("doc_id", "page", "good", "bad"), CASES)
def test_real_page_numbers_match_the_pdf(doc_id: str, page: int, good: str, bad: str) -> None:
    pdf = RAW / f"{doc_id}.pdf"
    if not pdf.exists() or shutil.which("tesseract") is None:
        pytest.skip("needs data/raw PDFs and Tesseract")
    doc = load_manifest(REPO / "data" / "manifest.yaml").by_id()[doc_id]
    cfg = load_ingest_config(REPO / "config" / "ingest.yaml")
    rec = extract_page(PageTask(str(pdf), doc_id, doc.lang, page, cfg.model_dump_json()))
    assert good in _numbers(rec.text) or good in rec.text
    assert bad not in rec.text
    assert rec.number_corrections >= 1
