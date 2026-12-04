"""On-disk records of the ingestion pipeline (docs/02-ARCHITECTURE.md §4: ``Page`` and ``Chunk``).

``data/processed/<doc_id>.pages.jsonl`` holds one :class:`PageRecord` per ingested page and
``data/processed/chunks.jsonl`` one :class:`Chunk` per line.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ExtractionMethod = Literal["text", "text+reorder", "legacy_converted", "text+ocr_lines", "ocr"]
EXTRACTION_METHODS: tuple[ExtractionMethod, ...] = (
    "text",
    "text+reorder",
    "legacy_converted",
    "text+ocr_lines",
    "ocr",
)
Section = Literal["eligibility", "benefits", "documents", "process", "contact", "general"]
ItemKind = Literal["block", "table"]
NumberKind = Literal["amount", "percent", "count", "date"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Item(_Strict):
    """A text block (paragraph, heading or list) or a table, in reading order.

    ``text`` keeps line breaks (``\\n``) so list items stay separable. ``y0``/``y1`` are fractions
    of the page height (used for header/footer removal). ``rows`` is set for tables only; the first
    row is the header.
    """

    kind: ItemKind
    text: str
    size: float = 0.0
    bold: bool = False
    y0: float = Field(default=0.0, ge=0, le=1)
    y1: float = Field(default=0.0, ge=0, le=1)
    rows: list[list[str]] | None = None
    ocr: bool = False


class PageRecord(_Strict):
    """One ingested page: method, quality and detector values after the repair chain."""

    doc_id: str
    page: int = Field(ge=1, description="1-based PDF page index")
    lang: str
    extraction_method: ExtractionMethod
    quality: float = Field(ge=0, le=1)
    tamil_ratio: float | None
    invalid_seq_rate: float | None = Field(description="after repair, per 100 Tamil chars")
    invalid_seq_rate_raw: float | None = Field(description="text layer before repair")
    ocr_conf: float | None = Field(default=None, description="mean Tesseract word confidence")
    low_confidence: bool = False
    number_mismatches: int = Field(
        default=0, ge=0, description="OCR numbers whose digits are absent from the text layer"
    )
    number_corrections: int = Field(
        default=0, ge=0, description="OCR numbers replaced by the text layer's digits (misreads)"
    )
    extract_seconds: float = Field(default=0.0, ge=0, description="wall time for this page")
    detectors_fired: list[str] = Field(default_factory=list, description="on the raw text layer")
    legacy_fonts: list[str] = Field(default_factory=list)
    repair_log: list[str] = Field(default_factory=list)
    items: list[Item] = Field(default_factory=list)
    text: str = Field(default="", description="display text of the page (normalized)")


class NumberMention(_Strict):
    """A number found in a chunk, in canonical form for the numeric-grounding guard."""

    kind: NumberKind
    value: float | None = Field(description="numeric value (₹ for amounts); None for dates")
    canonical: str = Field(description="₹300000 · 60% · 18 · 2020-03-29")
    raw: str


class Chunk(_Strict):
    """A retrieval unit (docs/05 §5). ``embed_text`` = contextual header + ``text``."""

    chunk_id: str = Field(pattern=r"^[0-9a-f]{16}$")
    doc_id: str
    scheme_ids: list[str]
    section: Section
    lang: str
    page_start: int = Field(ge=1)
    page_end: int = Field(ge=1)
    heading_path: list[str]
    text: str
    embed_text: str
    numbers: list[NumberMention]
    tokens: int = Field(ge=0)
    extraction_methods: list[ExtractionMethod]
    min_quality: float = Field(ge=0, le=1)
    published_on: date | None = None
    doc_status: Literal["active", "superseded"] = "active"
