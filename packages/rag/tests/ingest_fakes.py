"""Builders for :class:`PageLayout` and a fake OCR engine for ingestion tests."""

from dataclasses import dataclass, field

from brace_rag.ingest.extract import BBox, Block, Cell, Line, PageLayout, Span, TableLayout
from brace_rag.ingest.ocr import OcrLine, OcrResult, RegionMode

FIXTURE_PDF = "fixtures/ingest_sample.pdf"


def line(
    text: str,
    y: float,
    font: str = "Helvetica",
    size: float = 11.0,
    x: float = 60.0,
    bold: bool = False,
    rotation: int = 0,
) -> Line:
    """A one-span line at height ``y``."""
    box = (x, y, x + 6.0 * max(1, len(text)), y + size)
    return Line(spans=(Span(text, font, size, bold, box),), bbox=box, rotation=rotation)


def layout(
    lines: list[Line],
    tables: tuple[TableLayout, ...] = (),
    images: int = 0,
    fonts: tuple[str, ...] = ("Helvetica",),
    number: int = 1,
) -> PageLayout:
    """One block per line (like many Policy Note PDFs)."""
    blocks = tuple(Block(lines=(ln,), bbox=ln.bbox) for ln in lines)
    return PageLayout(number, 420.0, 595.0, blocks, tables, images, fonts)


def table(rows: list[list[str]], x0: float = 60.0, y0: float = 200.0) -> TableLayout:
    """A grid of 100 x 20 pt cells."""
    out: list[tuple[Cell | None, ...]] = []
    for r, row in enumerate(rows):
        out.append(
            tuple(
                Cell((x0 + 100 * c, y0 + 20 * r, x0 + 100 * (c + 1), y0 + 20 * (r + 1)), t)
                for c, t in enumerate(row)
            )
        )
    width = max(len(r) for r in rows)
    return TableLayout((x0, y0, x0 + 100 * width, y0 + 20 * len(rows)), tuple(out))


@dataclass
class FakeOcr:
    """Returns canned text: ``page_lines`` for full-page OCR, ``regions`` by call order (or
    ``default``) for region OCR. Records calls."""

    page_lines: list[tuple[str, BBox]] = field(default_factory=list)
    regions: list[str] = field(default_factory=list)
    default: str = ""
    conf: float = 92.0
    calls: list[tuple[str, BBox, str, int]] = field(default_factory=list)

    def full(self, mask: list[BBox]) -> OcrResult:
        self.calls.append(("full", (0, 0, 0, 0), "page", 0))
        return OcrResult(
            tuple(
                OcrLine(t, box, (self.conf,) * max(1, len(t.split())), block=i, par=0)
                for i, (t, box) in enumerate(self.page_lines)
            )
        )

    def region(self, bbox: BBox, mode: RegionMode, rotate: int = 0, zoom: float = 1.0) -> OcrResult:
        self.calls.append(("region", bbox, mode, rotate))
        text = self.regions.pop(0) if self.regions else self.default
        if not text:
            return OcrResult()
        return OcrResult((OcrLine(text, bbox, (self.conf,) * len(text.split())),))

    def snap_cell(self, bbox: BBox) -> BBox:
        return bbox
