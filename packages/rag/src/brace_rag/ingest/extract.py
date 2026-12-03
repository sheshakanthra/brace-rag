"""PDF layout extraction (docs/05-RAG-PIPELINE.md §3).

:class:`PageLayout` is a pure snapshot of one page: blocks → lines → spans with font, size, bold
flag and bbox, plus tables from ``find_tables()`` (cell bboxes and text-layer cell text). The text
may be garbled (legacy fonts) but the *layout* is still right, so the repair chain uses it to OCR
the right regions and to keep headings and table rows.

Only :func:`read_layout` and :func:`open_pdf` touch PyMuPDF (``ingest`` extra, AGPL; imported
lazily).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import pymupdf

BBox = tuple[float, float, float, float]  # x0, y0, x1, y1 in PDF points

BOLD_FLAG = 16  # PyMuPDF span flag bit 4


@dataclass(frozen=True, slots=True)
class Span:
    """A run of text in one font."""

    text: str
    font: str
    size: float
    bold: bool
    bbox: BBox


@dataclass(frozen=True, slots=True)
class Line:
    """One text line."""

    spans: tuple[Span, ...]
    bbox: BBox
    rotation: int = 0  # 0 = horizontal; 90 = reads bottom-to-top; 270 = reads top-to-bottom

    @property
    def text(self) -> str:
        return "".join(s.text for s in self.spans)


@dataclass(frozen=True, slots=True)
class Block:
    """A text block (usually a paragraph or a heading)."""

    lines: tuple[Line, ...]
    bbox: BBox


@dataclass(frozen=True, slots=True)
class Cell:
    """A table cell: its bbox and the text the text layer gives for it."""

    bbox: BBox
    text: str


@dataclass(frozen=True, slots=True)
class TableLayout:
    """A table found by ``find_tables()``; ``rows[0]`` is the header row. Merged cells are None."""

    bbox: BBox
    rows: tuple[tuple[Cell | None, ...], ...]


@dataclass(frozen=True, slots=True)
class PageLayout:
    """Everything the repair chain needs from one page."""

    number: int  # 1-based
    width: float
    height: float
    blocks: tuple[Block, ...]
    tables: tuple[TableLayout, ...]
    image_count: int
    fonts: tuple[str, ...]

    def rotated_lines(self) -> list[Line]:
        """Lines whose text does not run left to right (a landscape table on a portrait page)."""
        return [ln for b in self.blocks for ln in b.lines if ln.rotation]

    def rotation(self, min_share: float = 0.2, min_chars: int = 100) -> int:
        """The dominant non-zero text rotation if rotated lines carry enough characters, else 0."""
        rotated = self.rotated_lines()
        chars = sum(len(ln.text) for b in self.blocks for ln in b.lines)
        rot_chars = sum(len(ln.text) for ln in rotated)
        if not rotated or rot_chars < min_chars or rot_chars < min_share * max(1, chars):
            return 0
        by_angle: dict[int, int] = {}
        for ln in rotated:
            by_angle[ln.rotation] = by_angle.get(ln.rotation, 0) + len(ln.text)
        return max(by_angle, key=lambda a: by_angle[a])

    @property
    def text(self) -> str:
        """Raw text-layer text: block lines, then table cells."""
        parts = ["\n".join(line.text for line in b.lines) for b in self.blocks]
        for t in self.tables:
            parts += [c.text for row in t.rows for c in row if c is not None]
        return "\n".join(parts)


# --------------------------------------------------------------------------- geometry helpers
def inside(inner: BBox, outer: BBox, tolerance: float = 0.6) -> bool:
    """True if at least ``tolerance`` of ``inner``'s area lies inside ``outer``."""
    area = max(0.0, inner[2] - inner[0]) * max(0.0, inner[3] - inner[1])
    if area == 0:
        cx, cy = (inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2
        return outer[0] <= cx <= outer[2] and outer[1] <= cy <= outer[3]
    ix = max(0.0, min(inner[2], outer[2]) - max(inner[0], outer[0]))
    iy = max(0.0, min(inner[3], outer[3]) - max(inner[1], outer[1]))
    return ix * iy / area >= tolerance


def vertical_overlap(a: BBox, b: BBox) -> float:
    """Overlap of the y-ranges of ``a`` and ``b`` as a share of the shorter one."""
    inter = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    shorter = min(a[3] - a[1], b[3] - b[1])
    return inter / shorter if shorter > 0 else 0.0


def union(boxes: list[BBox]) -> BBox:
    """Smallest bbox containing every box."""
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def _clusters(values: list[float], tol: float) -> list[float]:
    out: list[float] = []
    for v in sorted(values):
        if not out or v - out[-1] > tol:
            out.append(v)
    return out


def grid_from_rules(
    rules: list[BBox], tol: float = 2.0
) -> list[tuple[BBox, list[list[BBox | None]]]]:
    """Table grids from ruling rectangles (thin horizontal / vertical rects), for pages where
    ``find_tables()`` finds nothing. Returns (table bbox, rows of cell bboxes). Adjacent cells of a
    row merge where no vertical rule separates them; positions covered by a spanned cell are
    None, so every row keeps the full column count."""
    hs = [r for r in rules if r[3] - r[1] < tol and r[2] - r[0] > 3 * tol]
    vs = [r for r in rules if r[2] - r[0] < tol and r[3] - r[1] > 3 * tol]
    if len(hs) < 3 or len(vs) < 3:
        return []
    ys = _clusters([(r[1] + r[3]) / 2 for r in hs], tol)
    xs = _clusters([(r[0] + r[2]) / 2 for r in vs], tol)
    if len(ys) < 3 or len(xs) < 3:
        return []

    def vrule_at(x: float, y0: float, y1: float) -> bool:
        mid = (y0 + y1) / 2
        return any(
            abs((r[0] + r[2]) / 2 - x) <= tol and r[1] - tol <= mid <= r[3] + tol for r in vs
        )

    rows: list[list[BBox | None]] = []
    for y0, y1 in pairwise(ys):
        cells: list[BBox | None] = []
        start, span = xs[0], 0
        for x in xs[1:]:
            span += 1
            if vrule_at(x, y0, y1) or x == xs[-1]:
                cells.append((start, y0, x, y1))
                cells += [None] * (span - 1)  # positions covered by a spanned cell
                start, span = x, 0
        rows.append(cells)
    return [((xs[0], ys[0], xs[-1], ys[-1]), rows)]


# --------------------------------------------------------------------------- PyMuPDF adapter
@contextmanager
def open_pdf(path: Path) -> Iterator["pymupdf.Document"]:
    """Open a PDF with PyMuPDF (lazy import)."""
    import pymupdf  # ingest extra only (AGPL)

    doc = pymupdf.open(path)
    try:
        yield doc
    finally:
        doc.close()


def _bbox(raw: Any) -> BBox:
    x0, y0, x1, y1 = (float(v) for v in raw)
    return (x0, y0, x1, y1)


def _rotation(line: dict[str, Any]) -> int:
    """PyMuPDF ``dir`` (cos, sin) -> 0, 90 (bottom-to-top) or 270 (top-to-bottom)."""
    dx, dy = (float(v) for v in line.get("dir", (1.0, 0.0)))
    if abs(dy) > abs(dx):
        return 90 if dy < 0 else 270
    return 0


def _rule_tables(page: "pymupdf.Page") -> list[TableLayout]:
    """Fallback grid detection from drawn rules (a table with rotated cell text)."""
    rules = [_bbox(it[1]) for d in page.get_drawings() for it in d["items"] if it[0] == "re"]
    out: list[TableLayout] = []
    for bbox, rows in grid_from_rules(rules):
        cells = tuple(
            tuple(
                None if c is None else Cell(bbox=c, text=str(page.get_text("text", clip=c)).strip())
                for c in row
            )
            for row in rows
        )
        out.append(TableLayout(bbox=bbox, rows=cells))
    return out


def read_layout(page: "pymupdf.Page", number: int, tables: bool = True) -> PageLayout:
    """Snapshot one PyMuPDF page: ``get_text("dict", sort=True)`` blocks and ``find_tables()``."""
    data: dict[str, Any] = page.get_text("dict", sort=True)  # type: ignore[assignment]
    blocks: list[Block] = []
    for b in data.get("blocks", []):
        if b.get("type") != 0:
            continue
        lines: list[Line] = []
        for ln in b.get("lines", []):
            spans = tuple(
                Span(
                    text=str(s["text"]),
                    font=str(s["font"]),
                    size=float(s["size"]),
                    bold=bool(int(s["flags"]) & BOLD_FLAG) or "bold" in str(s["font"]).lower(),
                    bbox=_bbox(s["bbox"]),
                )
                for s in ln.get("spans", [])
                if str(s["text"])
            )
            if spans and "".join(s.text for s in spans).strip():
                lines.append(Line(spans=spans, bbox=_bbox(ln["bbox"]), rotation=_rotation(ln)))
        if lines:
            blocks.append(Block(lines=tuple(lines), bbox=_bbox(b["bbox"])))

    found: list[TableLayout] = []
    if tables:
        finder = page.find_tables()
        for t in finder.tables if finder is not None else []:
            texts = t.extract()
            rows: list[tuple[Cell | None, ...]] = []
            for r, row in enumerate(t.rows):
                cells: list[Cell | None] = []
                for c, cell in enumerate(row.cells):
                    if cell is None:
                        cells.append(None)
                        continue
                    text = texts[r][c] if r < len(texts) and c < len(texts[r]) else None
                    cells.append(Cell(bbox=_bbox(cell), text=str(text or "")))
                rows.append(tuple(cells))
            if rows:
                found.append(TableLayout(bbox=_bbox(t.bbox), rows=tuple(rows)))

    if tables and not found and any(ln.rotation for b in blocks for ln in b.lines):
        found = _rule_tables(page)
    rect = page.rect
    return PageLayout(
        number=number,
        width=float(rect.width),
        height=float(rect.height),
        blocks=tuple(blocks),
        tables=tuple(found),
        image_count=len(page.get_images()),
        fonts=tuple(str(f[3]) for f in page.get_fonts()),
    )
