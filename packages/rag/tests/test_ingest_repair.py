"""The per-page repair chain with a fake OCR engine (docs/05 §3, ADR-020)."""

from ingest_fakes import FakeOcr, layout, line, table

from brace_rag.ingest.config import IngestConfig
from brace_rag.ingest.repair import Styled, group_paragraphs, process_page, starts_list_item

CFG = IngestConfig()
TAU = "AAAZCN+TAU-Marutham"


def test_clean_english_page_keeps_the_text_layer() -> None:
    ocr = FakeOcr()
    lay = layout(
        [
            line("1.2 Benefits", 60, size=14, bold=True),
            line("The sample scheme gives assistance to families.", 80),
            line("It is paid once a year.", 93),
        ]
    )
    rec = process_page("doc", lay, "en", CFG, ocr)
    assert rec.extraction_method == "text"
    assert rec.quality == 1.0
    assert ocr.calls == []
    assert [it.text for it in rec.items] == [
        "1.2 Benefits",
        "The sample scheme gives assistance to families.\nIt is paid once a year.",
    ]


def test_visual_order_unicode_tamil_is_reordered_without_ocr() -> None:
    ocr = FakeOcr()
    lay = layout([line("ெபண்கள் ேமம்பாடு திட்டம் வழங்கப்படும்", 80, font="Latha")], fonts=("Latha",))
    rec = process_page("doc", lay, "ta", CFG, ocr)
    assert rec.extraction_method == "text+reorder"
    assert rec.text == "பெண்கள் மேம்பாடு திட்டம் வழங்கப்படும்"
    assert rec.invalid_seq_rate == 0
    assert ocr.calls == []


def test_legacy_font_page_is_ocrd_and_reconciled_with_the_layer() -> None:
    lay = layout(
        [line("• ஆÙ©க¤ Ä.2.5 இலØச", 80, font=TAU), line("வய« ெதா¬க", 95, font=TAU)],
        fonts=(TAU,),
    )
    first, second = lay.blocks[0].lines[0].bbox, lay.blocks[1].lines[0].bbox
    ocr = FakeOcr(page_lines=[("உ ஆண்டுக்கு ரூ.25 இலட்சம்", first), ("வயது தொகை", second)])
    rec = process_page("doc", lay, "ta", CFG, ocr)
    assert rec.extraction_method == "ocr"
    assert "legacy_font" in rec.detectors_fired
    assert rec.legacy_fonts == ["TAU-Marutham"]
    # decimal point and bullet restored from the text layer
    assert rec.text.startswith("• ஆண்டுக்கு ரூ.2.5 இலட்சம்")
    assert rec.ocr_conf == 92.0
    assert rec.quality == 0.92
    assert not rec.low_confidence


def test_low_confidence_ocr_is_flagged() -> None:
    lay = layout([line("ஆÙ©க¤ இலØச", 80, font=TAU)], fonts=(TAU,))
    ocr = FakeOcr(page_lines=[("ஆண்டுக்கு இலட்சம்", lay.blocks[0].lines[0].bbox)], conf=50.0)
    rec = process_page("doc", lay, "ta", CFG, ocr)
    assert rec.low_confidence


def test_bad_lines_only_are_ocrd_on_a_mostly_good_page() -> None:
    good = "இந்தத் திட்டத்தின் கீழ் மகளிருக்கு உதவித்தொகை வழங்கப்படுகிறது " * 3
    lay = layout(
        [line(good, 80, font="Latha"), line("மகளிர் ÞÜä", 95, font="Latha")],
        fonts=("Latha",),
    )
    ocr = FakeOcr(regions=["மகளிர் உரிமை"])
    rec = process_page("doc", lay, "ta", CFG, ocr)
    assert rec.extraction_method == "text+ocr_lines"
    assert [c[2] for c in ocr.calls] == ["line"]
    assert "மகளிர் உரிமை" in rec.text


def test_table_cells_of_a_legacy_page_are_ocrd_cell_by_cell() -> None:
    tab = table([["வ. எண்", "திட்டம்"], ["1.", "ÞÜä"]])
    lay = layout([line("ஆÙ©க¤ இலØச", 80, font=TAU)], tables=(tab,), fonts=(TAU,))
    ocr = FakeOcr(
        page_lines=[("ஆண்டுக்கு இலட்சம்", lay.blocks[0].lines[0].bbox)],
        regions=["வ. எண்", "திட்டம்", "மகளிர்"],  # "1." is a SAFE_CELL: layer kept,
    )
    rec = process_page("doc", lay, "ta", CFG, ocr)
    tables = [it for it in rec.items if it.kind == "table"]
    assert tables[0].rows == [["வ. எண்", "திட்டம்"], ["1.", "மகளிர்"]]
    assert [c[2] for c in ocr.calls if c[0] == "region"] == ["block"] * 3


def test_without_an_ocr_engine_bad_text_is_dropped_not_kept() -> None:
    lay = layout([line("ஆÙ©க¤ இலØச", 80, font=TAU)], fonts=(TAU,))
    rec = process_page("doc", lay, "ta", CFG, None)
    assert rec.text == ""
    assert "step 4 skipped: no OCR engine" in rec.repair_log


def test_empty_page_with_image_goes_to_ocr() -> None:
    ocr = FakeOcr(page_lines=[("Scanned annexure page", (40, 80, 300, 96))])
    rec = process_page("doc", layout([], images=1), "en", CFG, ocr)
    assert rec.extraction_method == "ocr"
    assert "empty_text" in rec.detectors_fired
    assert rec.text == "Scanned annexure page"


def test_paragraph_grouping_and_list_items() -> None:
    lines = [
        Styled("Criteria:", (60, 80, 200, 91), 11, False, False),
        Styled("• Age 18.", (60, 93, 200, 104), 11, False, False),
        Styled("• Income limit applies", (60, 106, 200, 117), 11, False, False),
        Styled("to the family.", (60, 119, 200, 130), 11, False, False),
        Styled("Next paragraph after a gap.", (60, 160, 200, 171), 11, False, False),
    ]
    items = group_paragraphs(lines, 595.0, "en", 1.5)
    assert [it.text for it in items] == [
        "Criteria:",
        "• Age 18.",
        "• Income limit applies\nto the family.",
        "Next paragraph after a gap.",
    ]
    assert starts_list_item("• x")
    assert starts_list_item("(a) x")
    assert not starts_list_item("x")
