"""Token-aware, section-aware, deterministic chunking (docs/05-RAG-PIPELINE.md §5). Pure.

* Units (paragraphs, list items, table rows) are never split, unless one alone exceeds
  ``hard_max``: long paragraphs split at sentence ends, large tables by rows with the header row
  repeated.
* Chunks aim at ``target_min``-``target_max`` tokens. A heading closes the current chunk once it
  has ``target_min`` tokens; smaller pieces keep the heading as a line inside the chunk.
* When a chunk closes for size inside one section, the next one starts with up to ``overlap``
  tokens of trailing sentences.
* ``chunk_id = sha1(doc_id|page_start|normalized_text)[:16]``; ``embed_text`` = contextual header
  + text; ``text`` has no header.
"""

import hashlib
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from itertools import pairwise
from typing import Literal

from brace_rag.ingest.config import ChunkConfig
from brace_rag.ingest.models import Chunk, ExtractionMethod
from brace_rag.ingest.normalize import extract_numbers
from brace_rag.ingest.repair import table_markdown
from brace_rag.ingest.rowtables import apply_row_tables
from brace_rag.ingest.structure import SectionLexicon, Unit, classify_section
from brace_rag.ingest.tokens import TokenCounter

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[^\s\d])")


@dataclass(frozen=True, slots=True)
class DocMeta:
    """What the chunker needs to know about the document."""

    doc_id: str
    lang: str
    title: str
    published_on: date | None = None
    status: Literal["active", "superseded"] = "active"


@dataclass(frozen=True, slots=True)
class SchemeRef:
    """A scheme this document covers: names for matching and headers, cited pages in this doc."""

    scheme_id: str
    name_en: str
    name_ta: str | None
    aliases: tuple[str, ...] = ()
    pages: frozenset[int] = field(default_factory=frozenset)


def chunk_id(doc_id: str, page_start: int, text: str) -> str:
    """Deterministic id: sha1 of ``doc_id|page_start|normalized_text``, first 16 hex chars."""
    normalized = " ".join(unicodedata.normalize("NFC", text).split())
    blob = f"{doc_id}|{page_start}|{normalized}".encode()
    return hashlib.sha1(blob, usedforsecurity=False).hexdigest()[:16]


def split_sentences(text: str) -> list[str]:
    """Split at ``.``/``!``/``?`` followed by space and a non-digit (keeps ``Rs. 5`` together)."""
    return [s for s in _SENTENCE_END.split(text) if s.strip()]


# --------------------------------------------------------------------------- splitting big units
def _split_table(unit: Unit, count: TokenCounter, budget: int) -> list[Unit]:
    rows = [list(r) for r in unit.rows]
    if len(rows) < 2:
        return [unit]
    header, body = rows[0], rows[1:]
    parts: list[list[list[str]]] = []
    current: list[list[str]] = []
    for row in body:
        trial = table_markdown([header, *current, row])
        if current and count(trial) > budget:
            parts.append(current)
            current = []
        current.append(row)
    if current:
        parts.append(current)
    return [
        replace(
            unit, text=table_markdown([header, *rs]), rows=tuple(tuple(r) for r in [header, *rs])
        )
        for rs in parts
    ]


def _split_text(unit: Unit, count: TokenCounter, budget: int) -> list[Unit]:
    pieces: list[str] = []
    current = ""
    for sentence in split_sentences(unit.text):
        while count(sentence) > budget:  # a single giant sentence: cut by words
            words = sentence.split()
            half = max(1, len(words) // 2)
            head, sentence = " ".join(words[:half]), " ".join(words[half:])
            if current:
                pieces.append(current)
                current = ""
            pieces.append(head)
        trial = f"{current} {sentence}".strip()
        if current and count(trial) > budget:
            pieces.append(current)
            current = sentence
        else:
            current = trial
    if current:
        pieces.append(current)
    return [replace(unit, text=p) for p in pieces]


def explode(unit: Unit, count: TokenCounter, cfg: ChunkConfig) -> list[Unit]:
    """A unit within ``hard_max`` stays whole; a bigger one is split to ``target_max`` pieces."""
    if count(unit.text) <= cfg.hard_max:
        return [unit]
    if unit.kind == "table":
        return _split_table(unit, count, cfg.target_max)
    return _split_text(unit, count, cfg.target_max)


# --------------------------------------------------------------------------- packing
def _overlap(units: list[Unit], count: TokenCounter, budget: int) -> list[Unit]:
    """Trailing sentences of the last text unit, up to ``budget`` tokens."""
    if budget <= 0:
        return []
    last = next((u for u in reversed(units) if u.kind in ("para", "list_item")), None)
    if last is None:
        return []
    tail: list[str] = []
    for sentence in reversed(split_sentences(last.text)):
        if count(" ".join([sentence, *tail])) > budget:
            break
        tail.insert(0, sentence)
    if not tail or (" ".join(tail) == last.text and len(units) == 1):
        return []
    return [replace(last, text=" ".join(tail))]


def pack(units: Sequence[Unit], count: TokenCounter, cfg: ChunkConfig) -> list[list[Unit]]:
    """Group units into chunk-sized lists (see module docstring)."""
    groups: list[list[Unit]] = []
    current: list[Unit] = []
    tokens = 0

    def content(us: list[Unit]) -> bool:
        return any(u.kind != "heading" for u in us)

    def close(with_overlap: bool) -> None:
        nonlocal current, tokens
        if not content(current):
            return  # only headings so far: they open the next chunk
        groups.append(current)
        carry = _overlap(current, count, cfg.overlap) if with_overlap else []
        current = carry
        tokens = sum(count(u.text) for u in carry)

    group = ""
    for unit in units:
        prev = current[-1] if current else None
        if unit.group != group:  # a row group starts or ends: it is a chunk of its own
            close(with_overlap=False)
            if group:
                current, tokens = [], 0
            group = unit.group
        elif prev is not None and unit.page > prev.page + 1 and not unit.group:
            close(with_overlap=False)
            current, tokens = [], 0
        if unit.group:
            current.append(unit)
            tokens += count(unit.text)
            continue
        if unit.kind == "heading":
            if tokens >= cfg.target_min:
                close(with_overlap=False)
                current, tokens = [], 0
            current.append(unit)
            tokens += count(unit.text)
            continue
        for part in explode(unit, count, cfg):
            n = count(part.text)
            if content(current) and tokens + n > cfg.target_max:
                same_section = current[-1].heading_path == part.heading_path
                close(with_overlap=same_section and part.kind != "table")
                if not same_section:
                    current, tokens = [], 0
            current.append(part)
            tokens += n
    close(with_overlap=False)
    return groups


# --------------------------------------------------------------------------- chunks
def _word_in(needle: str, hay: str) -> bool:
    if needle.isascii():
        return (
            re.search(rf"(?<![A-Za-z0-9]){re.escape(needle.casefold())}(?![A-Za-z0-9])", hay)
            is not None
        )
    return needle in hay


def match_schemes(
    text: str, pages: tuple[int, int], schemes: Sequence[SchemeRef], context: int
) -> list[str]:
    """Schemes named in the text; if none, those cited within ``context`` pages of the chunk."""
    folded = text.casefold()
    named = [
        s.scheme_id
        for s in schemes
        if any(
            _word_in(n, folded if n.isascii() else text)
            for n in (s.name_en, s.name_ta, *s.aliases)
            if n and len(n) >= 3
        )
    ]
    if named:
        return named
    lo, hi = pages
    return [s.scheme_id for s in schemes if any(lo - context <= p <= hi + context for p in s.pages)]


def contextual_header(
    scheme_ids: list[str],
    schemes: Sequence[SchemeRef],
    section: str,
    title: str,
    pages: tuple[int, int],
) -> str:
    """``[திட்டம்/Scheme: {ta} / {en} | Section: {section} | {doc title} | p.{page}]``."""
    by_id = {s.scheme_id: s for s in schemes}
    names = [
        f"{by_id[i].name_ta} / {by_id[i].name_en}" if by_id[i].name_ta else by_id[i].name_en
        for i in scheme_ids[:3]
        if i in by_id
    ]
    if len(scheme_ids) > 3:
        names.append(f"+{len(scheme_ids) - 3}")
    page = f"p.{pages[0]}" if pages[0] == pages[1] else f"p.{pages[0]}-{pages[1]}"
    scheme = "; ".join(names) or "-"
    return f"[திட்டம்/Scheme: {scheme} | Section: {section} | {title} | {page}]"


def _join(group: Sequence[Unit]) -> str:
    """Units joined by blank lines; lines of one row group stay one table."""
    out = group[0].text
    for prev, u in pairwise(group):
        out += ("\n" if u.group and u.group == prev.group else "\n\n") + u.text
    return out


def build_chunks(
    units: Sequence[Unit],
    meta: DocMeta,
    schemes: Sequence[SchemeRef],
    lexicon: SectionLexicon,
    count: TokenCounter,
    cfg: ChunkConfig,
) -> list[Chunk]:
    """Pack units and turn every group into a :class:`Chunk`."""
    chunks: list[Chunk] = []
    seen: set[str] = set()
    units = apply_row_tables(units, meta.doc_id, cfg.row_tables)
    for group in pack(units, count, cfg):
        text = _join(group)
        first = next(u for u in group if u.kind != "heading")
        pages = (min(u.page for u in group), max(u.page for u in group))
        heading = first.heading_path[-1] if first.heading_path else ""
        local = [u.text for u in group if u.kind == "heading"]
        body = " ".join(u.text for u in group if u.kind != "heading")
        section = classify_section(" ".join([heading, *local]), body, lexicon)
        names_text = " ".join([*first.heading_path, text])
        scheme_ids = match_schemes(names_text, pages, schemes, cfg.context_pages)
        cid = chunk_id(meta.doc_id, pages[0], text)
        if cid in seen:
            continue
        seen.add(cid)
        header = contextual_header(scheme_ids, schemes, section, meta.title, pages)
        methods: list[ExtractionMethod] = sorted({u.method for u in group})
        chunks.append(
            Chunk(
                chunk_id=cid,
                doc_id=meta.doc_id,
                scheme_ids=scheme_ids,
                section=section,
                lang=meta.lang,
                page_start=pages[0],
                page_end=pages[1],
                heading_path=list(first.heading_path),
                text=text,
                embed_text=f"{header}\n{text}",
                numbers=extract_numbers(text),
                tokens=count(text),
                extraction_methods=methods,
                min_quality=min(u.quality for u in group),
                published_on=meta.published_on,
                doc_status=meta.status,
            )
        )
    return chunks
