"""The per-page repair chain (docs/05-RAG-PIPELINE.md §3), on a :class:`PageLayout`.

Every text-layer line and table cell runs, in order and re-checked after each step:

1. **as is**: accepted if no detector fires and no span uses a legacy font;
2. **pre-base reorder** + NFC (non-legacy spans only);
3. **legacy conversion** with ``open-tamil``, only for legacy font families that have a faithful
   converter, accepted at validity >= ``min_validity``;
4. **OCR**: if bad lines hold >= ``ocr_page_share`` of the page's letters (or the page has no
   usable text layer), the whole page is OCR'd (tables cell by cell); otherwise only the bad lines
   and cells are (``text+ocr_lines``, ADR-020). OCR output is reconciled with the text layer's
   digits, bullets and enumerators (:mod:`brace_rag.ingest.reconcile`).

The result is a :class:`PageRecord` with ``extraction_method``, ``quality`` and detector values.
Pure apart from the injected :class:`PageOcr`.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from statistics import median
from typing import Literal

from brace_rag.ingest.config import DetectorConfig, IngestConfig
from brace_rag.ingest.extract import BBox, Line, PageLayout, TableLayout, union, vertical_overlap
from brace_rag.ingest.models import ExtractionMethod, Item, PageRecord
from brace_rag.ingest.normalize import normalize_text
from brace_rag.ingest.ocr import OcrLine, OcrResult, PageOcr, RegionMode, mean_conf
from brace_rag.ingest.reconcile import BULLETS, ENUMERATOR, SAFE_CELL, reconcile_detail
from brace_rag.ingest.tamil import (
    Converter,
    assess,
    base_font,
    convert_legacy,
    garbage_chars,
    has_tamil,
    invalid_seq_rate,
    invalid_sequences,
    is_empty_text,
    is_legacy_font,
    is_legacy_span,
    legacy_converters,
    letter_counts,
    open_tamil_converter,
    reorder_prebase,
    tamil_ratio,
    word_validity,
)

Status = Literal["ok", "reorder", "converted", "bad", "ocr"]
_SECTION_NO_HEAD = re.compile(r"^\d+(?:\.\d+)+\.?$")


@dataclass(slots=True)
class Piece:
    """A line or table cell moving through the chain."""

    raw: str
    bbox: BBox
    size: float
    bold: bool
    mode: RegionMode
    text: str = ""
    status: Status = "ok"
    confs: tuple[float, ...] = ()

    @property
    def letters(self) -> int:
        return letter_counts(self.raw)[1]


def _needs_check(text: str) -> bool:
    return has_tamil(text) or garbage_chars(text) > 0


def fix_spans(
    spans: Sequence[tuple[str, str]],
    cfg: DetectorConfig,
    load: Callable[[str], Converter] = open_tamil_converter,
) -> tuple[str, Status]:
    """Steps 1-3 for one line given as (text, font) spans. Returns (text, status)."""
    raw = "".join(t for t, _ in spans)
    legacy = [(t, f) for t, f in spans if is_legacy_span(t, f)]
    if not _needs_check(raw) and not legacy:
        return raw, "ok"
    if legacy:
        names: list[str] = []
        for _, font in legacy:
            conv = legacy_converters(font)
            if not conv:
                return raw, "bad"  # no faithful converter (TAU-*, LT-TM-*): OCR
            names += [n for n in conv if n not in names]
        parts: list[str] = []
        for text, font in spans:
            if is_legacy_span(text, font):
                best = convert_legacy(text, names, load)
                parts.append(best[0] if best else text)
            else:
                parts.append(text)
        converted = reorder_prebase("".join(parts))
        validity = word_validity(converted)
        if not assess(converted).problems(cfg) and (validity or 0.0) >= cfg.min_validity:
            return converted, "converted"
        return raw, "bad"
    if not assess(raw).problems(cfg):
        return raw, "ok"
    reordered = reorder_prebase(raw)
    if not assess(reordered).problems(cfg):
        return reordered, "reorder"
    return raw, "bad"


def _line_style(line: Line) -> tuple[float, bool]:
    weights: dict[float, int] = {}
    bold = total = 0
    for s in line.spans:
        n = len(s.text.strip())
        weights[round(s.size, 1)] = weights.get(round(s.size, 1), 0) + n
        bold += n if s.bold else 0
        total += n
    size = max(weights, key=lambda k: weights[k]) if weights else 0.0
    return size, total > 0 and bold * 2 > total


def table_markdown(rows: list[list[str]]) -> str:
    """Markdown for a table; ``rows[0]`` is the header row."""

    def cell(t: str) -> str:
        return " ".join(t.split()).replace("|", "\\|")

    if not rows:
        return ""
    width = max(len(r) for r in rows)
    padded = [[cell(c) for c in r] + [""] * (width - len(r)) for r in rows]
    out = ["| " + " | ".join(padded[0]) + " |", "|" + "---|" * width]
    out += ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n".join(out)


def _frac(y: float, height: float) -> float:
    return min(1.0, max(0.0, y / height)) if height > 0 else 0.0


def table_item(rows: list[list[str]], bbox: BBox, height: float, ocr: bool) -> Item:
    """An Item for a table; ``rows[0]`` is the header."""
    return Item(
        kind="table",
        text=table_markdown(rows),
        rows=rows,
        y0=_frac(bbox[1], height),
        y1=_frac(bbox[3], height),
        ocr=ocr,
    )


# --------------------------------------------------------------------------- paragraphs
@dataclass(slots=True)
class Styled:
    """A line with its position and style, before grouping into paragraphs."""

    text: str
    bbox: BBox
    size: float
    bold: bool
    ocr: bool = False


def starts_list_item(text: str) -> bool:
    """True if a line opens a list item (bullet or enumerator such as ``1.``, ``(a)``, ``III.``)."""
    t = text.lstrip()
    if not t:
        return False
    if t[0] in BULLETS and t[0] not in "-*":
        return True
    first = t.split()[0]
    return bool(ENUMERATOR.match(first)) or bool(_SECTION_NO_HEAD.match(first))


def group_paragraphs(lines: list[Styled], height: float, lang: str, delta: float) -> list[Item]:
    """Group lines (in reading order) into block Items.

    Lines on the same baseline are joined with a space (justified text that the text layer splits
    word by word). A new paragraph starts on a style change (size >= ``delta`` apart or bold
    flips), a vertical gap wider than 0.7 x the median line height, or a list-item opener.
    """
    if not lines:
        return []
    heights = [ln.bbox[3] - ln.bbox[1] for ln in lines if ln.bbox[3] > ln.bbox[1]]
    line_h = median(heights) if heights else 10.0
    items: list[Item] = []
    rows: list[Styled] = []  # merged visual lines of the current paragraph

    def flush() -> None:
        if not rows:
            return
        text = normalize_text("\n".join(r.text for r in rows), lang)
        if text:
            box = union([r.bbox for r in rows])
            items.append(
                Item(
                    kind="block",
                    text=text,
                    size=rows[0].size,
                    bold=rows[0].bold,
                    y0=_frac(box[1], height),
                    y1=_frac(box[3], height),
                    ocr=any(r.ocr for r in rows),
                )
            )
        rows.clear()

    for ln in lines:
        if rows:
            prev = rows[-1]
            if vertical_overlap(ln.bbox, prev.bbox) >= 0.5 and ln.bbox[0] >= prev.bbox[2] - 1:
                rows[-1] = Styled(
                    f"{prev.text} {ln.text}",
                    union([prev.bbox, ln.bbox]),
                    prev.size,
                    prev.bold,
                    prev.ocr or ln.ocr,
                )
                continue
            gap = ln.bbox[1] - prev.bbox[3]
            if (
                abs(ln.size - prev.size) >= delta
                or ln.bold != prev.bold
                or gap > 0.7 * line_h
                or starts_list_item(ln.text)
            ):
                flush()
        rows.append(ln)
    flush()
    return items


def _order(items: list[tuple[float, float, Item]]) -> list[Item]:
    return [it for _, _, it in sorted(items, key=lambda t: (round(t[0], 3), t[1]))]


def _center_in(box: BBox, outer: BBox) -> bool:
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return outer[0] <= cx <= outer[2] and outer[1] <= cy <= outer[3]


def _overlap_1d(a0: float, a1: float, b0: float, b1: float) -> float:
    inter = max(0.0, min(a1, b1) - max(a0, b0))
    shorter = min(a1 - a0, b1 - b0)
    return inter / shorter if shorter > 0 else 0.0


def layer_text_at(
    layout: PageLayout, bbox: BBox, rotation: int = 0
) -> tuple[str, float, bool] | None:
    """Text-layer text on the same visual line as ``bbox`` (fragments joined in reading order),
    with the dominant style; None if nothing overlaps. For rotated text the "line" runs along
    the y axis, so the overlap test and the order turn with it."""
    hits: list[tuple[float, Line]] = []
    for block in layout.blocks:
        for tl in block.lines:
            if tl.rotation != rotation:
                continue
            if rotation == 0:
                across = vertical_overlap(bbox, tl.bbox)
                along = min(bbox[2], tl.bbox[2]) - max(bbox[0], tl.bbox[0])
                key = tl.bbox[0]
            else:
                across = _overlap_1d(bbox[0], bbox[2], tl.bbox[0], tl.bbox[2])
                along = min(bbox[3], tl.bbox[3]) - max(bbox[1], tl.bbox[1])
                key = -tl.bbox[3] if rotation == 90 else tl.bbox[1]
            if across >= 0.5 and along > 0:
                hits.append((key, tl))
    if not hits:
        return None
    hits.sort(key=lambda h: h[0])
    size, bold = _line_style(max((h[1] for h in hits), key=lambda tl: len(tl.text)))
    return " ".join(h[1].text for h in hits), size, bold


@dataclass(slots=True)
class _Ocrd:
    confs: list[float] = field(default_factory=list)
    mismatches: int = 0
    corrections: list[tuple[str, str]] = field(default_factory=list)

    def take(self, ocr_text: str, layer_text: str) -> str:
        """Reconcile OCR text with the layer text at the same place; keep the counts."""
        res = reconcile_detail(ocr_text, layer_text)
        self.mismatches += res.mismatches
        self.corrections += res.corrections
        return res.text


# --------------------------------------------------------------------------- page paths
def _text_path(
    layout: PageLayout,
    lang: str,
    cfg: IngestConfig,
    ocr: PageOcr | None,
    line_pieces: list[Piece],
    table_pieces: list[list[list[Piece | None]]],
    acc: _Ocrd,
) -> tuple[list[Item], list[Piece]]:
    """Keep the text layer; OCR only the bad lines and cells."""
    every = line_pieces + [p for t in table_pieces for row in t for p in row if p is not None]
    for p in every:
        if p.status != "bad":
            continue
        p.status = "ocr"
        if ocr is None:
            p.text = ""
            continue
        res = ocr.region(p.bbox, p.mode)
        p.text = acc.take(" ".join(res.text.split()), p.raw)
        p.confs = res.confs
        acc.confs += res.confs
    styled = [Styled(p.text, p.bbox, p.size, p.bold, p.status == "ocr") for p in line_pieces]
    delta = cfg.layout.heading_size_delta
    positioned = [(it.y0, 0.0, it) for it in group_paragraphs(styled, layout.height, lang, delta)]
    for table, pieces in zip(layout.tables, table_pieces, strict=True):
        rows = [[normalize_text(p.text, lang) if p else "" for p in row] for row in pieces]
        any_ocr = any(p is not None and p.status == "ocr" for row in pieces for p in row)
        item = table_item(rows, table.bbox, layout.height, any_ocr)
        positioned.append((item.y0, table.bbox[0], item))
    return _order(positioned), every


def _cell_rotation(layout: PageLayout, bbox: BBox) -> int:
    """The rotation of most text-layer characters inside a cell (0 if none)."""
    weights: dict[int, int] = {}
    for b in layout.blocks:
        for ln in b.lines:
            if _center_in(ln.bbox, bbox):
                weights[ln.rotation] = weights.get(ln.rotation, 0) + len(ln.text)
    return max(weights, key=lambda k: weights[k]) if weights else 0


def _ocr_table(table: TableLayout, layout: PageLayout, ocr: PageOcr, acc: _Ocrd) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in table.rows:
        out: list[str] = []
        for cell in row:
            if cell is None:
                out.append("")
                continue
            if cell.text.strip() and SAFE_CELL.match(cell.text.strip()):
                out.append(cell.text.strip())  # digits/punctuation: the text layer is right
                continue
            box = ocr.snap_cell(cell.bbox)
            res = ocr.region(box, "block", _cell_rotation(layout, cell.bbox))
            out.append(acc.take(" ".join(res.text.split()).strip("| "), cell.text))
            acc.confs += res.confs
        rows.append(out)
    return rows


RECHECK_ZOOMS = (1.0, 4 / 3)  # 300 dpi, then 400 dpi


def _recheck(line: OcrLine, ocr: PageOcr, rotation: int) -> OcrLine:
    """Re-check step after OCR: a line that still holds invalid Tamil sequences is OCR'd again
    on its own (single-line mode, at 300 then 400 dpi); a reading replaces the line only if it
    has fewer invalid sequences. Nothing is deleted: a line nobody reads better stays as is."""
    best, bad = line, invalid_sequences(line.text)[0]
    if bad == 0 or rotation:
        return line
    for zoom in RECHECK_ZOOMS:
        again = ocr.region(line.bbox, "line", 0, zoom)
        text = " ".join(again.text.split())
        n = invalid_sequences(text)[0] if text else bad
        if text and n < bad:
            best, bad = OcrLine(text, line.bbox, again.confs or line.confs, line.block, line.par), n
        if bad == 0:
            break
    return best


def _ocr_lines(
    lines: Sequence[OcrLine],
    layout: PageLayout,
    ocr: PageOcr,
    acc: _Ocrd,
    body: float,
    rotation: int,
) -> list[Styled]:
    styled: list[Styled] = []
    for raw in lines:
        if rotation == 0 and any(_center_in(raw.bbox, t.bbox) for t in layout.tables):
            continue
        line = _recheck(raw, ocr, rotation)
        acc.confs += line.confs
        layer = layer_text_at(layout, line.bbox, rotation)
        text, size, bold = line.text, body, False
        if layer is not None:
            text = acc.take(line.text, layer[0])
            size, bold = (layer[1], layer[2]) if rotation == 0 else (body, False)
        styled.append(Styled(text, line.bbox, size, bold, True))
    return styled


def _ocr_path(
    layout: PageLayout, lang: str, cfg: IngestConfig, ocr: PageOcr, acc: _Ocrd
) -> list[Item]:
    """OCR the page; tables are masked and OCR'd cell by cell; a rotated block (a landscape table
    on a portrait page) is OCR'd upright on its own; style and digits come from the text layer at
    the same position."""
    rotation = layout.rotation()
    loose = [
        ln
        for ln in layout.rotated_lines()
        if not any(_center_in(ln.bbox, t.bbox) for t in layout.tables)
    ]
    rotated_box = union([ln.bbox for ln in loose]) if rotation and loose else None
    mask = [t.bbox for t in layout.tables] + ([rotated_box] if rotated_box else [])
    result: OcrResult = ocr.full(mask)
    sizes = [_line_style(tl)[0] for b in layout.blocks for tl in b.lines]
    body = max(set(sizes), key=sizes.count) if sizes else 0.0
    delta = cfg.layout.heading_size_delta
    styled = _ocr_lines(result.lines, layout, ocr, acc, body, 0)
    positioned = [(it.y0, 0.0, it) for it in group_paragraphs(styled, layout.height, lang, delta)]
    if rotated_box is not None:
        turned = ocr.region(rotated_box, "page", rotation)
        rot_styled = _ocr_lines(turned.lines, layout, ocr, acc, body, rotation)
        # Reading order of the turned block is Tesseract's; keep it, placed at the block's top.
        y = _frac(rotated_box[1], layout.height)
        for k, line in enumerate(rot_styled):
            text = normalize_text(line.text, lang)
            if text:
                item = Item(kind="block", text=text, size=body, y0=y, y1=y, ocr=True)
                positioned.append((y, float(k), item))
    for table in layout.tables:
        rows = [[normalize_text(c, lang) for c in r] for r in _ocr_table(table, layout, ocr, acc)]
        item = table_item(rows, table.bbox, layout.height, True)
        positioned.append((item.y0, table.bbox[0], item))
    return _order(positioned)


# --------------------------------------------------------------------------- entry point
def _pieces(
    layout: PageLayout, det: DetectorConfig, load: Callable[[str], Converter]
) -> tuple[list[Piece], list[list[list[Piece | None]]]]:
    """Steps 1-3 on every text-layer line (outside tables) and every table cell."""
    lines: list[Piece] = []
    for block in layout.blocks:
        for line in block.lines:
            if any(_center_in(line.bbox, t.bbox) for t in layout.tables):
                continue
            size, bold = _line_style(line)
            text, status = fix_spans([(s.text, s.font) for s in line.spans], det, load)
            lines.append(Piece(line.text, line.bbox, size, bold, "line", text, status))
    tables: list[list[list[Piece | None]]] = []
    for table in layout.tables:
        rows: list[list[Piece | None]] = []
        for row in table.rows:
            cells: list[Piece | None] = []
            for cell in row:
                if cell is None:
                    cells.append(None)
                    continue
                fonts = _cell_fonts(layout, cell.bbox)
                text, status = (
                    (cell.text, "ok")
                    if not cell.text.strip()
                    else fix_spans([(cell.text, fonts[0] if fonts else "")], det, load)
                )
                cells.append(Piece(cell.text, cell.bbox, 0.0, False, "block", text, status))
            rows.append(cells)
        tables.append(rows)
    return lines, tables


def process_page(
    doc_id: str,
    layout: PageLayout,
    lang: str,
    cfg: IngestConfig,
    ocr: PageOcr | None,
    load: Callable[[str], Converter] = open_tamil_converter,
) -> PageRecord:
    """Run the repair chain on one page and return its record (header/footer not yet removed)."""
    det = cfg.detectors
    expect_tamil = lang in ("ta", "bi")
    raw_text = layout.text
    raw_check = assess(raw_text)
    fired = raw_check.problems(det, expect_tamil)
    legacy = sorted({base_font(f) for f in layout.fonts if is_legacy_font(f)})
    if legacy:
        fired.append("legacy_font")
    empty = is_empty_text(raw_text, layout.image_count, det.min_page_chars)
    if empty:
        fired.append("empty_text")
    log = [f"detectors: {', '.join(fired) or 'none'}"]

    line_pieces, table_pieces = _pieces(layout, det, load)
    pieces = line_pieces + [p for t in table_pieces for row in t for p in row if p is not None]
    letters = sum(p.letters for p in pieces)
    bad_letters = sum(p.letters for p in pieces if p.status == "bad")
    counts = {s: sum(p.status == s for p in pieces) for s in ("ok", "reorder", "converted", "bad")}
    log.append("steps 1-3: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    fixed_ratio = tamil_ratio("\n".join(p.text for p in pieces if p.status != "bad"))
    whole_page = (
        empty
        or not pieces
        or (letters > 0 and bad_letters / letters >= det.ocr_page_share)
        or (expect_tamil and letters > 0 and (fixed_ratio or 0.0) < det.tamil_ratio_min)
    )

    acc = _Ocrd()
    method: ExtractionMethod
    if whole_page and ocr is not None:
        items = _ocr_path(layout, lang, cfg, ocr, acc)
        method = "ocr"
        quality = (mean_conf(acc.confs) or 0.0) / 100
        log.append(f"step 4: whole-page OCR ({len(acc.confs)} words)")
    else:
        items, pieces = _text_path(layout, lang, cfg, ocr, line_pieces, table_pieces, acc)
        statuses = {p.status for p in pieces}
        if "ocr" in statuses:
            method = "text+ocr_lines"
            log.append(f"step 4: OCR of {sum(p.status == 'ocr' for p in pieces)} line(s)/cell(s)")
        elif "converted" in statuses:
            method = "legacy_converted"
        elif "reorder" in statuses:
            method = "text+reorder"
        else:
            method = "text"
        quality = _quality(pieces)
        if whole_page:
            log.append("step 4 skipped: no OCR engine")
    ocr_conf = mean_conf(acc.confs)
    if acc.mismatches:
        log.append(f"number mismatches vs text layer: {acc.mismatches}")
    for ocr_num, layer_num in acc.corrections:
        log.append(f"number from text layer: OCR {ocr_num} -> {layer_num}")

    text = "\n\n".join(it.text for it in items if it.text)
    return PageRecord(
        doc_id=doc_id,
        page=layout.number,
        lang=lang,
        extraction_method=method,
        quality=round(min(1.0, max(0.0, quality)), 4),
        tamil_ratio=_round(tamil_ratio(text)),
        invalid_seq_rate=_round(invalid_seq_rate(text)),
        invalid_seq_rate_raw=_round(raw_check.invalid_seq_rate),
        ocr_conf=_round(ocr_conf, 2),
        low_confidence=ocr_conf is not None and ocr_conf < cfg.ocr.min_conf,
        number_mismatches=acc.mismatches,
        number_corrections=len(acc.corrections),
        detectors_fired=fired,
        legacy_fonts=legacy,
        repair_log=log,
        items=items,
        text=text,
    )


def _cell_fonts(layout: PageLayout, bbox: BBox) -> list[str]:
    return [
        s.font
        for b in layout.blocks
        for ln in b.lines
        for s in ln.spans
        if _center_in(s.bbox, bbox) and is_legacy_span(s.text, s.font)
    ]


def _quality(pieces: list[Piece]) -> float:
    total = weight = 0.0
    for p in pieces:
        n = max(1, len(p.text.strip()))
        if p.status == "ocr":
            value = (mean_conf(p.confs) or 0.0) / 100
        else:
            v = word_validity(p.text)
            value = 1.0 if v is None else v
            value *= 1 - min(1.0, garbage_chars(p.text) / max(1, len(p.text)))
        total += value * n
        weight += n
    return total / weight if weight else 1.0


def _round(x: float | None, digits: int = 4) -> float | None:
    return None if x is None else round(x, digits)
