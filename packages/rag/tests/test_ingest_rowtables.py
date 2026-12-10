"""Row tables (ADR-036): one chunk per row, header repeated, tables stitched across page breaks."""

from datetime import date
from pathlib import Path

from brace_rag.ingest.chunk import DocMeta, build_chunks
from brace_rag.ingest.config import ChunkConfig, RowTableRule
from brace_rag.ingest.repair import table_markdown
from brace_rag.ingest.rowtables import apply_row_tables, row_chunks, unflow
from brace_rag.ingest.structure import Unit, load_sections
from brace_rag.ingest.tokens import whitespace_counter

ROOT = Path(__file__).resolve().parents[3]
LEXICON = load_sections(ROOT / "config" / "sections.yaml")
HEADER = ("Sl. No", "Scheme", "Eligibility")
RULE = RowTableRule(doc_id="doc-ta", first_page=28, last_page=32)


def table(page: int, *rows: tuple[str, ...]) -> Unit:
    return Unit(
        kind="table",
        text=table_markdown([list(r) for r in rows]),
        page=page,
        heading_path=("Eligibility",),
        rows=rows,
    )


def para(page: int, text: str) -> Unit:
    return Unit(kind="para", text=text, page=page, heading_path=("Eligibility",))


def test_every_row_gets_the_header_and_a_group_of_its_own() -> None:
    units = [table(28, HEADER, ("1.", "Pension A", "Age 60"), ("2.", "Pension B", "Age 18"))]
    out = row_chunks(units, RULE)
    assert [u.rows[0] for u in out] == [HEADER, HEADER]
    assert [u.rows[1][1] for u in out] == ["Pension A", "Pension B"]
    assert len({u.group for u in out}) == 2


def test_a_table_broken_by_a_page_end_is_stitched_and_keeps_its_header() -> None:
    units = [
        table(28, HEADER, ("1.", "Pension A", "Age 60"), ("3.", "Uzhavar", "Age 60 and")),
        para(28, "25"),  # page number
        table(29, ("", "t", "above. Landless."), ("4.", "Deserted wives", "Age 30")),
    ]
    out = row_chunks(units, RULE)
    groups: dict[str, list[Unit]] = {}
    for u in out:
        groups.setdefault(u.group, []).append(u)
    uzhavar = next(g for g in groups.values() if g[0].rows[-1][1] == "Uzhavar")
    assert [u.page for u in uzhavar] == [28, 29]  # the row runs on: one chunk over two pages
    assert "above. Landless." in uzhavar[1].text
    deserted = next(g for g in groups.values() if g[0].rows[-1][1] == "Deserted wives")
    assert deserted[0].rows[0] == HEADER  # the header travelled to the next page
    assert any(u.text == "25" for u in out)  # the page number is kept, after the rows


def test_a_different_table_or_text_in_between_starts_a_new_table() -> None:
    other = ("No", "Scheme", "Centre", "State")
    units = [
        table(28, HEADER, ("1.", "A", "x")),
        para(28, "Funding pattern"),
        table(29, other, ("1.", "A", "200", "1000")),
    ]
    out = row_chunks(units, RULE)
    assert [u.rows[0] for u in out if u.kind == "table"] == [HEADER, other]


def test_pages_outside_the_rule_are_left_alone() -> None:
    units = [table(27, HEADER, ("1.", "A", "x"), ("2.", "B", "y"))]
    assert row_chunks(units, RULE) == units
    assert apply_row_tables(units, "another-doc", [RULE]) == units


def test_a_table_extracted_as_text_is_split_at_its_serial_numbers() -> None:
    rule = RowTableRule(
        doc_id="doc-en",
        first_page=29,
        last_page=29,
        flowed_header=r"^(Sl\.\s*No\.?)\s+(Scheme)\s+(Eligibility Criteria)$",
    )
    units = [
        para(29, "Sl.\nNo Scheme Eligibility Criteria"),
        para(29, "1 Old Age Pension Eligibility: Destitute Age: 60 years and above"),
        para(
            29, "2 Widow Pension Age: 40 years and above 3 Disability Pension Age:18 years 4 Family"
        ),
        para(29, "The value of fixed assets may not be taken into account."),
    ]
    tables = [u for u in unflow(units, rule) if u.kind == "table"]
    rows = [r for t in tables for r in t.rows[1:]]
    assert [r[0] for r in rows] == ["1", "2", "3", "4"]
    assert rows[1][1] == "Widow Pension Age: 40 years and above"  # "40 years" is not row 40
    out = apply_row_tables(units, "doc-en", [rule])
    assert sum(1 for u in out if u.kind == "table") == 4
    assert out[-1].text.startswith("The value")


def test_build_chunks_gives_each_row_group_one_chunk() -> None:
    cfg = ChunkConfig(target_min=20, target_max=500, hard_max=700, overlap=0, row_tables=[RULE])
    units = [
        para(28, "Eligibility criteria are given below."),
        table(28, HEADER, ("1.", "A", "x"), ("3.", "C", "age 60 and")),
        table(29, ("", "", "above"), ("4.", "D", "y")),
    ]
    chunks = build_chunks(
        units, DocMeta("doc-ta", "ta", "PN", date(2026, 3, 1)), [], LEXICON, whitespace_counter, cfg
    )
    tables = [c for c in chunks if c.text.startswith("|")]
    assert len(tables) == 3
    c = next(c for c in tables if "| 3. |" in c.text)
    assert (c.page_start, c.page_end) == (28, 29)
    assert "\n\n" not in c.text  # the continuation line stays inside the table
