"""OCR fallback (docs/05-RAG-PIPELINE.md §3 step 3): Tesseract ``tam+eng`` at 300 DPI, grayscale.

:class:`PageOcr` is the seam the repair chain uses; :class:`TesseractPageOcr` renders the page once
and OCRs the full page (with table regions masked) or single regions (a line or a table cell).
Tests use a fake. Mean word confidence is recorded so low-confidence pages can be flagged.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal, Protocol

from brace_rag.ingest.extract import BBox

if TYPE_CHECKING:
    import pymupdf
    from PIL.Image import Image

RegionMode = Literal["line", "block", "page"]
PSM: dict[str, int] = {"page": 3, "block": 6, "line": 7}
PAD_PT = 2.0


@dataclass(frozen=True, slots=True)
class OcrLine:
    """One recognized line: text, bbox in PDF points, word confidences."""

    text: str
    bbox: BBox
    confs: tuple[float, ...]
    block: int = 0
    par: int = 0


@dataclass(frozen=True, slots=True)
class OcrResult:
    """Lines in reading order."""

    lines: tuple[OcrLine, ...] = field(default=())

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)

    @property
    def confs(self) -> tuple[float, ...]:
        return tuple(c for line in self.lines for c in line.confs)


def mean_conf(confs: tuple[float, ...] | list[float]) -> float | None:
    """Mean word confidence (0-100), None when no words were recognized."""
    return sum(confs) / len(confs) if confs else None


class PageOcr(Protocol):
    """OCR for one page."""

    def full(self, mask: list[BBox]) -> OcrResult:
        """OCR the whole page with ``mask`` regions painted white (tables are OCR'd per cell)."""
        ...

    def region(self, bbox: BBox, mode: RegionMode, rotate: int = 0, zoom: float = 1.0) -> OcrResult:
        """OCR one region (a line, a table cell, or a rotated block). ``rotate`` is the text's
        rotation (90 = reads bottom-to-top, 270 = top-to-bottom); the crop is turned upright
        and the returned boxes are in page coordinates. ``zoom`` > 1 re-renders the region at
        a higher resolution (a second opinion for a doubtful line)."""
        ...

    def snap_cell(self, bbox: BBox) -> BBox:
        """Move a cell's left/right edges to the nearest visible vertical rule (fixes cells whose
        detected edge is an invisible line inside the text)."""
        ...


PxMap = Callable[[float, float], tuple[float, float]]


def lines_from_data(data: dict[str, list[Any]], to_page: PxMap) -> OcrResult:
    """Group ``image_to_data`` words into lines; map pixel corners to PDF points with
    ``to_page`` (which also undoes any rotation)."""
    groups: dict[tuple[int, int, int], list[int]] = {}
    for i, word in enumerate(data["text"]):
        if str(word).strip() and float(data["conf"][i]) >= 0:
            key = (int(data["block_num"][i]), int(data["par_num"][i]), int(data["line_num"][i]))
            groups.setdefault(key, []).append(i)
    lines: list[OcrLine] = []
    for (block, par, _), idx in groups.items():
        x0 = min(int(data["left"][i]) for i in idx)
        y0 = min(int(data["top"][i]) for i in idx)
        x1 = max(int(data["left"][i]) + int(data["width"][i]) for i in idx)
        y1 = max(int(data["top"][i]) + int(data["height"][i]) for i in idx)
        (ax, ay), (bx, by) = to_page(x0, y0), to_page(x1, y1)
        lines.append(
            OcrLine(
                text=" ".join(str(data["text"][i]).strip() for i in idx),
                bbox=(min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)),
                confs=tuple(float(data["conf"][i]) for i in idx),
                block=block,
                par=par,
            )
        )
    return OcrResult(lines=tuple(lines))


def unrotate(rotate: int, w: float, h: float) -> Callable[[float, float], tuple[float, float]]:
    """Map a pixel in the upright (rotated) crop back to the unrotated crop of size ``w`` x ``h``.

    Text reading bottom-to-top (90) is turned upright by a clockwise quarter turn; text reading
    top-to-bottom (270) by a counter-clockwise one.
    """
    if rotate == 90:  # clockwise turn: (x, y) -> (h - y, x); inverse below
        return lambda u, v: (v, h - u)
    if rotate == 270:  # counter-clockwise turn: (x, y) -> (y, w - x)
        return lambda u, v: (w - v, u)
    return lambda u, v: (u, v)


class TesseractPageOcr:
    """Tesseract via ``pytesseract``; the page is rendered lazily, once, at ``dpi``."""

    def __init__(self, page: "pymupdf.Page", dpi: int = 300, lang: str = "tam+eng") -> None:
        self._page = page
        self._dpi = dpi
        self._lang = lang
        self._image: Image | None = None

    @property
    def scale(self) -> float:
        """Pixels per PDF point."""
        return self._dpi / 72

    def _render(self) -> "Image":
        if self._image is None:
            import pymupdf
            from PIL import Image

            pix = self._page.get_pixmap(dpi=self._dpi, colorspace=pymupdf.csGRAY)
            self._image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        return self._image

    def _data(self, image: "Image", psm: int) -> dict[str, list[Any]]:
        import pytesseract

        data: dict[str, list[Any]] = pytesseract.image_to_data(
            image, lang=self._lang, config=f"--psm {psm}", output_type=pytesseract.Output.DICT
        )
        return data

    def full(self, mask: list[BBox]) -> OcrResult:
        """OCR the page; ``mask`` boxes (tables, rotated blocks) are painted white first."""
        from PIL import ImageDraw

        image = self._render()
        s = self.scale
        if mask:
            image = image.copy()
            draw = ImageDraw.Draw(image)
            for x0, y0, x1, y1 in mask:
                draw.rectangle((x0 * s - 2, y0 * s - 2, x1 * s + 2, y1 * s + 2), fill=255)
        return lines_from_data(self._data(image, PSM["page"]), lambda u, v: (u / s, v / s))

    def _dark_column(self, x: float, y0: float, y1: float, reach: float) -> float | None:
        """x (in points) of the darkest pixel column within ``reach`` of ``x`` that is dark over
        at least 90% of [y0, y1]; None if there is no such visible rule."""
        image = self._render()
        s = self.scale
        top, bottom = int(y0 * s) + 2, int(y1 * s) - 2
        if bottom - top < 4:
            return None
        lo, hi = max(0, int((x - reach) * s)), min(image.width - 1, int((x + reach) * s))
        band = image.crop((lo, top, hi + 1, bottom))
        width, height = band.size
        px = band.load()
        if px is None:
            return None
        best: tuple[float, int] | None = None
        for cx in range(width):
            dark = sum(1 for cy in range(height) if int(px[cx, cy]) < 128)  # type: ignore[arg-type]
            share = dark / height
            if share >= 0.9 and (best is None or abs(lo + cx - x * s) < abs(best[1] - x * s)):
                best = (share, lo + cx)
        return None if best is None else best[1] / s

    def snap_cell(self, bbox: BBox) -> BBox:
        """Snap the cell's vertical edges to visible rules within 25 pt (see :class:`PageOcr`)."""
        x0, y0, x1, y1 = bbox
        left = self._dark_column(x0, y0, y1, 25.0)
        right = self._dark_column(x1, y0, y1, 25.0)
        nx0 = left if left is not None else x0
        nx1 = right if right is not None else x1
        return (nx0, y0, nx1, y1) if nx1 - nx0 > 4 else bbox

    def _zoomed(self, box: BBox, zoom: float) -> "Image":
        import pymupdf
        from PIL import Image

        pix = self._page.get_pixmap(
            dpi=round(self._dpi * zoom), clip=pymupdf.Rect(*box), colorspace=pymupdf.csGRAY
        )
        return Image.frombytes("L", (pix.width, pix.height), pix.samples)

    def region(self, bbox: BBox, mode: RegionMode, rotate: int = 0, zoom: float = 1.0) -> OcrResult:
        """OCR a padded crop of ``bbox``, turned upright when ``rotate`` is 90 or 270."""
        image = self._render()
        base = self.scale
        x0, y0 = max(0.0, bbox[0] - PAD_PT), max(0.0, bbox[1] - PAD_PT)
        x1 = min(image.width / base, bbox[2] + PAD_PT)
        y1 = min(image.height / base, bbox[3] + PAD_PT)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return OcrResult()
        if zoom == 1.0:
            s = base
            crop = image.crop((int(x0 * s), int(y0 * s), int(x1 * s), int(y1 * s)))
        else:
            crop = self._zoomed((x0, y0, x1, y1), zoom)
            s = crop.width / (x1 - x0)
            x0, y0 = int(x0 * s) / s, int(y0 * s) / s  # so the offset below maps back exactly
        extrema = crop.getextrema()
        if isinstance(extrema, tuple) and len(extrema) == 2 and extrema[0] == extrema[1]:
            return OcrResult()  # blank region (e.g. an empty table cell)
        back = unrotate(rotate, crop.width, crop.height)
        if rotate == 90:
            crop = crop.rotate(-90, expand=True)
        elif rotate == 270:
            crop = crop.rotate(90, expand=True)

        def to_page(u: float, v: float) -> tuple[float, float]:
            cx, cy = back(u, v)
            return (int(x0 * s) + cx) / s, (int(y0 * s) + cy) / s

        return lines_from_data(self._data(crop, PSM[mode]), to_page)
