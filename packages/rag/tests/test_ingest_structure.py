"""Header/footer removal, headings, list items and the section classifier (docs/05 §5)."""

from pathlib import Path

from brace_rag.ingest.config import LayoutConfig
from brace_rag.ingest.models import Item, PageRecord
from brace_rag.ingest.structure import (
    classify_section,
    heading_level,
    load_sections,
    remove_headers_footers,
    split_list_items,
    to_units,
)

ROOT = Path(__file__).resolve().parents[3]
LEXICON = load_sections(ROOT / "config" / "sections.yaml")
CFG = LayoutConfig()


def block(text: str, y0: float, size: float = 11.0, bold: bool = False) -> Item:
    return Item(kind="block", text=text, size=size, bold=bold, y0=y0, y1=y0 + 0.02)


def page(n: int, items: list[Item]) -> PageRecord:
    return PageRecord(
        doc_id="doc",
        page=n,
        lang="en",
        extraction_method="text",
        quality=1.0,
        tamil_ratio=None,
        invalid_seq_rate=None,
        invalid_seq_rate_raw=None,
        items=items,
    )


def test_running_header_and_page_number_are_removed() -> None:
    pages = [
        page(
            n,
            [
                block("Policy Note 2026-27", 0.03),
                block(f"Body text {n}", 0.5),
                block(str(20 + n), 0.97),
            ],
        )
        for n in range(1, 6)
    ]
    cleaned = remove_headers_footers(pages, CFG)
    assert [[it.text for it in p.items] for p in cleaned] == [
        [f"Body text {n}"] for n in range(1, 6)
    ]


def test_body_text_in_the_middle_is_kept_even_if_repeated() -> None:
    pages = [page(n, [block("Repeated sentence", 0.5)]) for n in range(1, 6)]
    assert all(p.items for p in remove_headers_footers(pages, CFG))


def test_heading_levels() -> None:
    assert heading_level(block("1.2 Benefits", 0.1, bold=True), 11.0, CFG) == 2
    assert heading_level(block("2.11.2 Assistance", 0.1, bold=True), 11.0, CFG) == 3
    assert heading_level(block("III. SCHEMES", 0.1, bold=True), 11.0, CFG) == 1
    assert heading_level(block("Women Welfare", 0.1, size=16.0), 11.0, CFG) == 1
    assert heading_level(block("A plain body sentence.", 0.1), 11.0, CFG) is None


def test_units_carry_heading_paths_and_reset_at_page_gaps() -> None:
    pages = [
        page(
            1,
            [
                block("1. Social Welfare", 0.1, size=16.0, bold=True),
                block("1.1 Pension", 0.2, bold=True),
                block("Text one.", 0.3),
            ],
        ),
        page(2, [block("Text two.", 0.3)]),
        page(9, [block("Text far away.", 0.3)]),
    ]
    units = to_units(pages, "en", CFG)
    paths = {u.text: u.heading_path for u in units if u.kind != "heading"}
    assert paths["Text one."] == ("1. Social Welfare", "1.1 Pension")
    assert paths["Text two."] == ("1. Social Welfare", "1.1 Pension")
    assert paths["Text far away."] == ()


def test_list_items_split() -> None:
    parts = split_list_items("Criteria:\n• Age 18.\n• Income limit.", "en")
    assert [k for k, _ in parts] == ["para", "list_item", "list_item"]


def test_section_classifier_en_and_ta() -> None:
    assert classify_section("Eligibility criteria", "", LEXICON) == "eligibility"
    assert classify_section("தகுதிகள்", "", LEXICON) == "eligibility"
    assert classify_section("", "How to apply: apply online.", LEXICON) == "process"
    assert classify_section("Introduction", "The department was formed.", LEXICON) == "general"


def test_scheme_names_and_word_parts_do_not_vote() -> None:
    # "Benefit" inside a scheme name says which scheme, not which section
    assert classify_section("6.6.1 Sample Maternity Benefit Scheme", "", LEXICON) == "general"
    # "office" must not match inside "Officers"
    assert classify_section("Technical Officers", "", LEXICON) == "general"
    assert classify_section("Contact the district offices", "", LEXICON) == "contact"
