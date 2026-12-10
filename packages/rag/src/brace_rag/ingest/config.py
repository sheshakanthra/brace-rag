"""Typed loader for ``config/ingest.yaml`` (detector thresholds, OCR, layout and chunker knobs)."""

import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from brace_rag.yamlio import read_yaml


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DetectorConfig(_Strict):
    """Per-page Tamil detectors (docs/05 §3)."""

    tamil_ratio_min: float = Field(default=0.30, ge=0, le=1)
    invalid_seq_max: float = Field(default=0.5, ge=0)
    min_page_chars: int = Field(default=50, ge=0)
    garbage_max: float = Field(default=0.01, ge=0, le=1)
    min_validity: float = Field(default=0.95, ge=0, le=1)
    integrity_max: float = Field(default=0.1, ge=0)
    ocr_page_share: float = Field(default=0.30, ge=0, le=1)


class OcrConfig(_Strict):
    """Tesseract settings."""

    dpi: int = Field(default=300, ge=72)
    lang: str = "tam+eng"
    min_conf: float = Field(default=70, ge=0, le=100)
    workers: int = Field(default=0, ge=0)


class LayoutConfig(_Strict):
    """Header/footer removal and heading detection."""

    header_footer_page_share: float = Field(default=0.6, gt=0, le=1)
    header_footer_band: float = Field(default=0.1, ge=0, le=0.5)
    heading_size_delta: float = Field(default=1.5, ge=0)
    heading_max_chars: int = Field(default=120, ge=1)


class RowTableRule(_Strict):
    """Pages whose tables are chunked one row per chunk, header repeated (ADR-036).

    For scheme tables (one scheme per row) that a long multi-row chunk dilutes, and that break
    across pages so later rows lose their header. ``flowed_header`` is a regex for the header line
    of a table extracted as plain text: the numbered paragraphs after it become its rows."""

    doc_id: str
    first_page: int = Field(ge=1)
    last_page: int = Field(ge=1)
    flowed_header: str | None = None


class ChunkConfig(_Strict):
    """Token-aware chunking (docs/05 §5)."""

    tokenizer: str = "BAAI/bge-m3"
    target_min: int = Field(default=350, ge=1)
    target_max: int = Field(default=500, ge=1)
    hard_max: int = Field(default=700, ge=1)
    overlap: int = Field(default=60, ge=0)
    context_pages: int = Field(default=3, ge=0)
    row_tables: list[RowTableRule] = Field(default_factory=lambda: list[RowTableRule]())


class IngestConfig(_Strict):
    """Schema of ``config/ingest.yaml``."""

    version: int = Field(default=1, ge=1)
    detectors: DetectorConfig = DetectorConfig()
    ocr: OcrConfig = OcrConfig()
    layout: LayoutConfig = LayoutConfig()
    chunk: ChunkConfig = ChunkConfig()

    def extract_key(self) -> str:
        """Hash of the settings that change extracted page text (cache key for pages.jsonl)."""
        relevant = {
            "version": self.version,
            "detectors": self.detectors.model_dump(),
            "ocr": self.ocr.model_dump(exclude={"workers"}),
        }
        blob = json.dumps(relevant, sort_keys=True).encode()
        return hashlib.sha1(blob, usedforsecurity=False).hexdigest()[:12]


def load_ingest_config(path: Path) -> IngestConfig:
    """Read and validate ``config/ingest.yaml``; a missing file means the defaults."""
    if not path.exists():
        return IngestConfig()
    return IngestConfig.model_validate(read_yaml(path) or {})
