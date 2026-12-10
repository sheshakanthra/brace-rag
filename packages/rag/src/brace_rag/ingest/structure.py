"""Document structure (docs/05-RAG-PIPELINE.md §5): header/footer removal, headings and
``heading_path``, list items, and the bilingual section classifier. Pure functions.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from brace_rag.ingest.config import LayoutConfig
from brace_rag.ingest.models import ExtractionMethod, Item, PageRecord, Section
from brace_rag.ingest.normalize import join_lines
from brace_rag.yamlio import read_yaml

UnitKind = Literal["heading", "para", "list_item", "table"]
_DIGITS = re.compile(r"[0-9\u0be6-\u0bef]+")  # ASCII and Tamil digits
_NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+\S")
_ROMAN = re.compile(r"^[IVXL]{1,6}\.\s+\S")
_LIST_OPENER = re.compile(
    r"^(?:[•●▪■◦○➢➤►▶✓✔]|\(?[0-9]{1,3}[.)]\s|\(?[a-zA-Z][.)]\s|\([ivx]{1,4}\)\s)"
)


# --------------------------------------------------------------------------- header / footer
def _hf_key(text: str) -> str:
    return " ".join(_DIGITS.sub("#", text).casefold().split())


def remove_headers_footers(pages: list[PageRecord], cfg: LayoutConfig) -> list[PageRecord]:
    """Drop block items that sit in the top/bottom band of more than ``header_footer_page_share``
    of the document's ingested pages (digits are wildcards, so page numbers match). Documents with
    fewer than 3 ingested pages are left alone."""
    if len(pages) < 3:
        return pages
    band = cfg.header_footer_band

    def edge(it: Item) -> bool:
        return it.kind == "block" and (it.y1 <= band or it.y0 >= 1 - band)

    counts: Counter[str] = Counter()
    for p in pages:
        counts.update({_hf_key(it.text) for it in p.items if edge(it)})
    repeated = {k for k, n in counts.items() if n / len(pages) > cfg.header_footer_page_share}
    out: list[PageRecord] = []
    for p in pages:
        items = [it for it in p.items if not (edge(it) and _hf_key(it.text) in repeated)]
        if len(items) != len(p.items):
            text = "\n\n".join(it.text for it in items if it.text)
            log = [*p.repair_log, f"header/footer: removed {len(p.items) - len(items)} item(s)"]
            p = p.model_copy(update={"items": items, "text": text, "repair_log": log})
        out.append(p)
    return out


# --------------------------------------------------------------------------- headings
def body_size(pages: list[PageRecord]) -> float:
    """The document's body font size: the size carrying the most characters."""
    weights: Counter[float] = Counter()
    for p in pages:
        for it in p.items:
            if it.kind == "block" and it.size > 0:
                weights[round(it.size, 1)] += len(it.text)
    return weights.most_common(1)[0][0] if weights else 0.0


def heading_level(item: Item, body: float, cfg: LayoutConfig) -> int | None:
    """Heading level (1 = top) or None. docs/05 §5: size >= body + 1.5 pt, or bold + short line.
    Numbered headings (``2.11.2 …``) take their depth as level; ``III.`` is level 1."""
    if item.kind != "block":
        return None
    text = item.text.strip()
    if not text or len(text) > cfg.heading_max_chars or text.count("\n") > 2:
        return None
    big = body > 0 and item.size >= body + cfg.heading_size_delta
    if not (big or item.bold):
        return None
    if text.endswith((".", ",", ";")) and not big and not _NUMBERED.match(text):
        return None  # a bold sentence, not a heading
    if _ROMAN.match(text):
        return 1
    m = _NUMBERED.match(text)
    if m:
        return 1 + m.group(1).count(".")
    if big:
        return 1 if item.size >= body + 2 * cfg.heading_size_delta else 2
    return 4


@dataclass(frozen=True, slots=True)
class Unit:
    """An atomic piece for the chunker: never split, except when it alone exceeds the hard max."""

    kind: UnitKind
    text: str
    page: int
    heading_path: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...] = field(default=())
    quality: float = 1.0
    method: ExtractionMethod = "text"
    group: str = ""  # units sharing a group id form one chunk of their own (row tables)


def _unit(
    p: PageRecord,
    kind: UnitKind,
    text: str,
    path: tuple[str, ...],
    rows: tuple[tuple[str, ...], ...] = (),
) -> Unit:
    return Unit(
        kind=kind,
        text=text,
        page=p.page,
        heading_path=path,
        rows=rows,
        quality=p.quality,
        method=p.extraction_method,
    )


def to_units(pages: list[PageRecord], lang: str, cfg: LayoutConfig) -> list[Unit]:
    """Turn ingested pages (header/footer already removed) into chunker units with heading paths.
    The heading stack resets at a gap in the page sequence (scoped ranges are not contiguous)."""
    body = body_size(pages)
    stack: list[tuple[int, str]] = []
    units: list[Unit] = []
    prev_page: int | None = None
    for p in pages:
        if prev_page is not None and p.page > prev_page + 1:
            stack = []
        prev_page = p.page
        for it in p.items:
            path = tuple(h for _, h in stack)
            if it.kind == "table":
                rows = tuple(tuple(r) for r in (it.rows or []))
                units.append(_unit(p, "table", it.text, path, rows))
                continue
            level = heading_level(it, body, cfg)
            if level is not None:
                title = join_lines(it.text, lang)
                stack = [(lv, h) for lv, h in stack if lv < level] + [(level, title)]
                units.append(_unit(p, "heading", title, tuple(h for _, h in stack)))
                continue
            units += [_unit(p, k, t, path) for k, t in split_list_items(it.text, lang)]
    return units


def split_list_items(text: str, lang: str) -> list[tuple[UnitKind, str]]:
    """Split a block's lines into a leading paragraph and list items (one per bullet/enumerator);
    the lines of each part are joined with spaces."""
    parts: list[tuple[UnitKind, list[str]]] = []
    for line in text.split("\n"):
        if _LIST_OPENER.match(line.strip()) or not parts:
            kind: UnitKind = "list_item" if _LIST_OPENER.match(line.strip()) else "para"
            parts.append((kind, [line]))
        else:
            parts[-1][1].append(line)
    return [(k, join_lines("\n".join(ls), lang)) for k, ls in parts if "".join(ls).strip()]


# --------------------------------------------------------------------------- sections
class SectionCues(BaseModel):
    """Cue phrases for one section."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    en: list[str] = Field(default_factory=list)
    ta: list[str] = Field(default_factory=list)


class SectionLexicon(BaseModel):
    """Schema of ``config/sections.yaml``."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    version: int = Field(ge=1)
    default_section: str = "general"
    sections: dict[str, SectionCues]


def load_sections(path: Path) -> SectionLexicon:
    """Read ``config/sections.yaml``."""
    return SectionLexicon.model_validate(read_yaml(path))


def _matches(cue: str, text: str) -> int:
    """Occurrences of ``cue``: English as a whole word or phrase (simple inflections allowed:
    office/offices, but not officers); Tamil as a substring (agglutinative suffixes)."""
    if cue.isascii():
        pattern = rf"\b{re.escape(cue.casefold())}(?:s|es|ed|d|ing)?\b"
        return len(re.findall(pattern, text.casefold()))
    return text.count(cue)


# A capitalized English scheme name ("Dr. X Maternity Benefit Scheme", "... Yojana"): it says which
# scheme a passage is about, not which section, so its words do not vote.
_SCHEME_NAME = re.compile(r"(?:[A-Z][\w.'&-]*\s+){1,8}(?:Schemes?|Yojana)\b")


def classify_section(heading: str, body: str, lexicon: SectionLexicon) -> Section:
    """Deterministic lexicon vote on the heading (weight 3) and the first 200 characters of the
    body (weight 1), with English scheme names blanked out. Ties go to the section listed first;
    no cue at all -> the default section."""
    head, start = _SCHEME_NAME.sub(" ", heading), _SCHEME_NAME.sub(" ", body[:200])
    best: tuple[int, str] = (0, lexicon.default_section)
    for name, cues in lexicon.sections.items():
        score = 0
        for cue in [*cues.en, *cues.ta]:
            score += 3 * _matches(cue, head) + _matches(cue, start)
        if score > best[0]:
            best = (score, name)
    return cast(Section, best[1])
