"""Audit detectors (docs/05 §3), report rendering and the PyMuPDF adapter."""

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from corpus_factories import doc_dict, manifest_dict

from brace_rag.corpus.audit import (
    PageInfo,
    audit_pages,
    base_font,
    garbage_chars,
    has_text,
    invalid_sequences,
    is_legacy_font,
    letter_counts,
    read_pdf_pages,
    render_report,
    sample_pages,
)
from brace_rag.corpus.manifest import Document, Manifest

VALID_TA = "பெண்களின் வாழ்வாதாரத்தை மேம்படுத்தி"  # well-formed Unicode Tamil
# Same phrase as stored by the TAU-Marutham text layer seen in the 2026-27 Tamil Policy Notes.
BROKEN_TA = "சபண்களின் வாழ்வாோரத்லே தமம்படுத்தி"
VISUAL_ORDER = "ெபண்"  # pre-base vowel sign stored before its consonant


def doc(**over: Any) -> Document:
    return Document.model_validate(doc_dict(**over))


def page(
    n: int, text: str, images: int = 0, fonts: tuple[str, ...] = (), tables: int | None = None
) -> PageInfo:
    return PageInfo(number=n, text=text, image_count=images, fonts=fonts, tables=tables)


def test_letter_counts_include_vowel_signs_and_ignore_digits() -> None:
    assert letter_counts("ab கா 12 !") == (2, 4)


def test_invalid_sequences_zero_on_valid_tamil() -> None:
    bad, tamil = invalid_sequences(VALID_TA)
    assert bad == 0
    assert tamil > 20


@pytest.mark.parametrize("text", [VISUAL_ORDER, "ா", "கிீ"])
def test_invalid_sequences_flag_orphan_signs(text: str) -> None:
    assert invalid_sequences(text)[0] >= 1


def test_broken_tau_text_is_detected() -> None:
    assert invalid_sequences(BROKEN_TA)[0] >= 1


def test_garbage_chars() -> None:
    assert garbage_chars("ok\n\t\r") == 0
    assert garbage_chars("a�b\x07") == 2


@pytest.mark.parametrize(
    ("name", "legacy"),
    [
        ("LCDIWH+TAU-Marutham", True),
        ("TSCu_Paranar", True),
        ("Bamini", True),
        ("ArialMT", False),
        ("NotoSansTamil-Regular", False),
        ("Latha", False),
    ],
)
def test_legacy_fonts(name: str, legacy: bool) -> None:
    assert is_legacy_font(name) is legacy


def test_base_font_strips_subset_prefix() -> None:
    assert base_font("ABCDEF+Verdana") == "Verdana"
    assert base_font("Verdana") == "Verdana"
    # Seen in the 2026-27 Agriculture TA note (re-subsetted) and SWWE TA note (#20 = space).
    assert base_font("AAAZCN+DNNKZS+TAU-Marutham") == "TAU-Marutham"
    assert base_font("TAU-Marutham#20Bold") == "TAU-Marutham Bold"
    assert base_font("ABCDEF") == "ABCDEF"  # no '+': not a prefix


def test_has_text_threshold() -> None:
    assert has_text(page(1, "x" * 50))
    assert not has_text(page(1, " x " * 49))


@pytest.mark.parametrize(
    ("count", "n", "expected"),
    [(0, 5, []), (5, 0, []), (3, 12, [1, 2, 3]), (100, 4, [1, 26, 51, 76])],
)
def test_sample_pages(count: int, n: int, expected: list[int]) -> None:
    assert sample_pages(count, n) == expected


def test_audit_of_a_clean_english_doc() -> None:
    pages = [
        page(i, "Eligibility: age 60 years and above. " * 3, fonts=("ArialMT",)) for i in (1, 2)
    ]
    a = audit_pages(doc(published_on="2026-03-01"), pages)
    assert (a.pages, a.text_pages, a.text_coverage) == (2, 2, 1.0)
    assert a.tamil_ratio == 0.0
    assert a.invalid_seq_rate is None
    assert a.risks == ()


def test_audit_of_a_broken_tamil_doc_lists_every_risk() -> None:
    pages = [
        page(1, "", images=1),  # image-only cover
        page(2, BROKEN_TA * 3, fonts=("LCDIWH+TAU-Marutham", "ArialMT"), tables=2),
        page(3, "�" * 60, fonts=("ArialMT",), tables=0),
    ]
    a = audit_pages(doc(lang="ta"), pages)
    assert a.image_only_pages == (1,)
    assert a.legacy_fonts == ("TAU-Marutham",)
    assert (a.tables_found, a.tables_pages_checked) == (2, 2)
    joined = " | ".join(a.risks)
    for needle in (
        "invalid Tamil sequences",
        "legacy Tamil fonts",
        "image-only",
        "text layer",
        "garbage",
        "published_on unknown",
    ):
        assert needle in joined


def test_tamil_doc_without_tamil_letters_is_flagged() -> None:
    a = audit_pages(doc(lang="ta"), [page(1, "Only English text here, " * 4)])
    assert any("tamil_ratio" in r for r in a.risks)


def test_render_report_has_table_details_and_risk_summary() -> None:
    m = Manifest.model_validate(manifest_dict(doc_dict("a-ta", lang="ta"), doc_dict("b-en")))
    broken = audit_pages(
        m.documents[0],
        [page(1, "", images=1), page(2, BROKEN_TA * 3, fonts=("X+TAU-Marutham",), tables=1)],
    )
    report = render_report(m, [broken], ["b-en"], today=date(2026, 12, 3), tables_mode="sample")
    assert report.startswith("# Corpus audit")
    assert "| `a-ta` | ta | 2 |" in report
    assert "| `b-en` | en | **not downloaded** |" in report
    assert "## Risks for Phase 02" in report
    assert "Missing documents (1)" in report
    assert "Tamil text repair needed in 1 Tamil document(s)" in report
    assert "OCR" in report
    assert "sampled pages only" in report
    assert "Image-only pages: 1" in report


def test_render_report_without_risks() -> None:
    m = Manifest.model_validate(manifest_dict(doc_dict("a", published_on="2026-03-01")))
    clean = audit_pages(m.documents[0], [page(1, "Plain English text. " * 5)])
    report = render_report(m, [clean], [], today=date(2026, 12, 3), tables_mode="off")
    assert "No risks found." in report
    assert "Risks: none found" in report


def test_read_pdf_pages_adapter(tmp_path: Path) -> None:
    pymupdf = pytest.importorskip("pymupdf")
    pdf = pymupdf.open()
    for i in range(3):
        p = pdf.new_page()
        p.insert_text((72, 72), f"Page {i + 1}: eligibility criteria for the pension scheme.")
    path = tmp_path / "doc.pdf"
    pdf.save(path)
    pages = read_pdf_pages(path, tables="sample", sample_size=2)
    assert [p.number for p in pages] == [1, 2, 3]
    assert "eligibility criteria" in pages[0].text
    assert [p.tables is not None for p in pages] == [True, True, False]
    assert all(p.tables is None for p in read_pdf_pages(path, tables="off"))
    assert all(p.tables is not None for p in read_pdf_pages(path, tables="full"))


def test_english_docs_with_legacy_tamil_words_are_listed_separately() -> None:
    m = Manifest.model_validate(manifest_dict(doc_dict("a-en", published_on="2026-03-01")))
    en = audit_pages(
        m.documents[0], [page(1, "English text. " * 5, fonts=("ABCDEF+TAU-Marutham",))]
    )
    report = render_report(m, [en], [], today=date(2026, 12, 3), tables_mode="off")
    assert "Legacy-font Tamil words inside 1 English document(s)**: a-en" in report
    assert "Tamil document(s)" not in report
