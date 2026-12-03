"""Chunker: packing, table splitting, scheme matching, ids and a snapshot (docs/05 §5).

The snapshot ``fixtures/chunks.snapshot.json`` is regenerated with
``UPDATE_SNAPSHOT=1 uv run pytest packages/rag/tests/test_ingest_chunk.py`` after a deliberate
chunker change (review the diff before committing it).
"""

import json
import os
from datetime import date
from pathlib import Path

from brace_rag.ingest.chunk import (
    DocMeta,
    SchemeRef,
    build_chunks,
    chunk_id,
    contextual_header,
    match_schemes,
    split_sentences,
)
from brace_rag.ingest.config import ChunkConfig
from brace_rag.ingest.structure import Unit, load_sections
from brace_rag.ingest.tokens import whitespace_counter

ROOT = Path(__file__).resolve().parents[3]
SNAPSHOT = Path(__file__).with_name("fixtures") / "chunks.snapshot.json"
LEXICON = load_sections(ROOT / "config" / "sections.yaml")
CFG = ChunkConfig(target_min=20, target_max=30, hard_max=40, overlap=6, context_pages=1)
META = DocMeta("sample-doc-en", "en", "Sample Policy Note", date(2026, 3, 1))
SCHEMES = [
    SchemeRef(
        "sample-pension",
        "Sample Pension Scheme",
        "மாதிரி ஓய்வூதியத் திட்டம்",
        ("old age pension",),
        frozenset({3}),
    ),
    SchemeRef("sample-grant", "Sample Grant", None, (), frozenset({9})),
]


def units() -> list[Unit]:
    """Synthetic placeholder text (no real scheme facts)."""
    path = ("1. Sample Welfare", "1.1 Sample Pension Scheme")
    sentence = "The sample pension is paid every month to each eligible person."
    out = [
        Unit("heading", "1. Sample Welfare", 3, path[:1]),
        Unit("heading", "1.1 Sample Pension Scheme", 3, path),
        Unit("para", " ".join([sentence] * 3), 3, path),
        Unit("list_item", "• Eligibility: age 60 and above.", 3, path),
        Unit("list_item", "• Annual income below Rs.1,20,000.", 4, path),
    ]
    rows = (("Item", "Amount"), *((f"Row {i}", f"{i},000") for i in range(1, 13)))
    table = "\n".join(f"| {a} | {b} |" for a, b in rows)
    out.append(Unit("table", table, 4, path, rows))
    out.append(Unit("para", "Applications are received at the taluk office. " * 2, 5, path))
    return out


def build() -> list[dict[str, object]]:
    chunks = build_chunks(units(), META, SCHEMES, LEXICON, whitespace_counter, CFG)
    return [c.model_dump(mode="json") for c in chunks]


def test_snapshot() -> None:
    got = build()
    if os.environ.get("UPDATE_SNAPSHOT"):
        SNAPSHOT.write_text(json.dumps(got, ensure_ascii=False, indent=1) + "\n", "utf-8")
    assert got == json.loads(SNAPSHOT.read_text("utf-8"))


def test_deterministic_ids() -> None:
    first = [c["chunk_id"] for c in build()]
    assert first == [c["chunk_id"] for c in build()]
    assert len(set(first)) == len(first)


def test_budget_and_table_header_repeat() -> None:
    chunks = build_chunks(units(), META, SCHEMES, LEXICON, whitespace_counter, CFG)
    assert all(c.tokens <= CFG.hard_max for c in chunks)
    tables = [c for c in chunks if "| Row" in c.text]
    assert len(tables) >= 2  # the 13-row table was split by rows
    assert all("| Item | Amount |" in c.text for c in tables)


def test_embed_text_has_header_and_display_text_does_not() -> None:
    chunk = build_chunks(units(), META, SCHEMES, LEXICON, whitespace_counter, CFG)[0]
    assert chunk.embed_text.startswith("[திட்டம்/Scheme: ")
    assert chunk.embed_text.endswith(chunk.text)
    assert "[திட்டம்" not in chunk.text
    assert chunk.scheme_ids == ["sample-pension"]
    assert chunk.published_on == date(2026, 3, 1)


def test_chunk_id_normalizes_whitespace_and_nfc() -> None:
    assert chunk_id("d", 1, "a  b\nc") == chunk_id("d", 1, "a b c")
    assert chunk_id("d", 1, "கொ") == chunk_id("d", 1, "கொ")
    assert chunk_id("d", 1, "x") != chunk_id("d", 2, "x")
    assert len(chunk_id("d", 1, "x")) == 16


def test_match_schemes_by_name_alias_then_page() -> None:
    assert match_schemes("the OLD AGE PENSION rules", (1, 1), SCHEMES, 1) == ["sample-pension"]
    assert match_schemes("மாதிரி ஓய்வூதியத் திட்டம் விவரம்", (1, 1), SCHEMES, 1) == ["sample-pension"]
    assert match_schemes("no names here", (8, 8), SCHEMES, 1) == ["sample-grant"]
    assert match_schemes("no names here", (20, 20), SCHEMES, 1) == []


def test_contextual_header_format() -> None:
    header = contextual_header(["sample-pension"], SCHEMES, "eligibility", "T", (3, 4))
    assert header == (
        "[திட்டம்/Scheme: மாதிரி ஓய்வூதியத் திட்டம் / Sample Pension Scheme"
        " | Section: eligibility | T | p.3-4]"
    )


def test_split_sentences_keeps_numbers_together() -> None:
    # never split inside a number, nor before a digit (an enumerator stays with its sentence)
    assert split_sentences("Pay Rs.1.2 lakh. Then apply. 2. Next") == [
        "Pay Rs.1.2 lakh.",
        "Then apply. 2.",
        "Next",
    ]
