"""Corpus audit (``brace corpus audit``) → ``docs/reports/CORPUS_AUDIT.md``.

Per document: pages, text-layer coverage, ``tamil_ratio``, ``invalid_seq_rate``, legacy font names,
image-only pages, tables found and whether ``published_on`` is known, then a "risks for Phase 02"
summary. Detector definitions and thresholds follow docs/05-RAG-PIPELINE.md §3.

The statistics are pure functions over :class:`PageInfo`; only :func:`read_pdf_pages` touches
PyMuPDF.
"""

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Literal

from brace_rag.corpus.manifest import Document, Manifest

TablesMode = Literal["full", "sample", "off"]

# docs/05 §3 thresholds.
TAMIL_RATIO_MIN = 0.30
INVALID_SEQ_MAX = 0.5  # per 100 Tamil characters
MIN_PAGE_CHARS = 50
GARBAGE_MAX = 0.01

TAMIL_BLOCK = (0x0B80, 0x0BFF)
TAMIL_CONSONANTS = (0x0B95, 0x0BB9)
TAMIL_DEPENDENT_SIGNS = (0x0BBE, 0x0BCD)

# Known legacy (non-Unicode) Tamil font families, matched case-insensitively against the base font
# name
# (subset prefixes like "ABCDEF+" are stripped first). TAU-* (e.g. TAU-Marutham) is the TN Govt TAU
# encoding; TSCu/TAM/TAB are TSCII-era; the rest are common publisher encodings.
LEGACY_FONT_PATTERN = re.compile(
    r"^(TAU[-_]|TSC|TAM[-_]|TAB[-_]|Bamini|Vanavil|Elango|Shree|LT[-_]?TM|Kalaimagal|Amudham|Mylai|"
    r"Senthamil|Sun[-_]?Tommy|Kavi|Valluvar|Tamil[-_]?Bible|Murasoli|Diamond)",
    re.IGNORECASE,
)
SUBSET_PREFIX = re.compile(r"^(?:[A-Z]{6}\+)+")  # re-subsetted PDFs stack prefixes
NAME_ESCAPE = re.compile(r"#([0-9A-Fa-f]{2})")  # PDF name escapes, e.g. #20 = space


@dataclass(frozen=True, slots=True)
class PageInfo:
    """What the audit needs from one PDF page. ``tables`` is None when the page was not checked."""

    number: int  # 1-based
    text: str
    image_count: int
    fonts: tuple[str, ...]
    tables: int | None = None


@dataclass(frozen=True, slots=True)
class DocAudit:
    """Audit numbers for one document."""

    doc_id: str
    lang: str
    pages: int
    text_pages: int
    image_only_pages: tuple[int, ...]
    tamil_ratio: float | None  # None when the document has no letters at all
    invalid_seq_rate: float | None  # None when the document has no Tamil characters
    garbage_rate: float
    legacy_fonts: tuple[str, ...]
    top_fonts: tuple[tuple[str, int], ...]
    tables_found: int
    tables_pages_checked: int
    published_on_known: bool
    risks: tuple[str, ...] = field(default=())

    @property
    def text_coverage(self) -> float:
        """Share of pages with a usable text layer (≥ 50 non-space characters)."""
        return self.text_pages / self.pages if self.pages else 0.0


# --------------------------------------------------------------------------- pure detectors
def _in(cp: int, bounds: tuple[int, int]) -> bool:
    return bounds[0] <= cp <= bounds[1]


def letter_counts(text: str) -> tuple[int, int]:
    """(Tamil letters incl. vowel signs, all letters incl. marks)."""
    tamil = total = 0
    for ch in text:
        if unicodedata.category(ch)[0] in "LM":
            total += 1
            if _in(ord(ch), TAMIL_BLOCK):
                tamil += 1
    return tamil, total


def invalid_sequences(text: str) -> tuple[int, int]:
    """(dependent vowel signs not preceded by a consonant, Tamil characters).

    docs/05 §3: a dependent sign U+0BBE..U+0BCD must follow a consonant U+0B95..U+0BB9. Valid
    Unicode Tamil never breaks this; visual-order or legacy-mapped text does.
    """
    bad = tamil = 0
    prev = ""
    for ch in text:
        cp = ord(ch)
        if _in(cp, TAMIL_BLOCK):
            tamil += 1
            if _in(cp, TAMIL_DEPENDENT_SIGNS) and not (prev and _in(ord(prev), TAMIL_CONSONANTS)):
                bad += 1
        prev = ch
    return bad, tamil


def garbage_chars(text: str) -> int:
    """U+FFFD replacement characters and control characters other than whitespace."""
    return sum(
        1 for ch in text if ch == "�" or (unicodedata.category(ch) == "Cc" and ch not in "\n\r\t")
    )


def base_font(name: str) -> str:
    """Strip PDF subset prefixes (``ABCDEF+``, possibly repeated); decode ``#xx`` name escapes."""
    decoded = NAME_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), name)
    return SUBSET_PREFIX.sub("", decoded)


def is_legacy_font(name: str) -> bool:
    """True if the font belongs to a known legacy Tamil encoding family."""
    return bool(LEGACY_FONT_PATTERN.match(base_font(name)))


def has_text(page: PageInfo) -> bool:
    """True if the page has a usable text layer."""
    return len("".join(page.text.split())) >= MIN_PAGE_CHARS


def sample_pages(page_count: int, n: int) -> list[int]:
    """Up to ``n`` evenly spaced 1-based page numbers (deterministic)."""
    if page_count <= 0 or n <= 0:
        return []
    if n >= page_count:
        return list(range(1, page_count + 1))
    step = page_count / n
    return sorted({int(i * step) + 1 for i in range(n)})


def audit_pages(doc: Document, pages: Sequence[PageInfo]) -> DocAudit:
    """Compute the audit for one document from its pages."""
    tamil = letters = bad = tamil_chars = garbage = chars = 0
    fonts: Counter[str] = Counter()
    image_only: list[int] = []
    text_pages = tables = checked = 0
    for p in pages:
        t, a = letter_counts(p.text)
        tamil += t
        letters += a
        b, tc = invalid_sequences(p.text)
        bad += b
        tamil_chars += tc
        garbage += garbage_chars(p.text)
        chars += len(p.text)
        fonts.update(base_font(f) for f in set(p.fonts))
        if has_text(p):
            text_pages += 1
        elif p.image_count > 0:
            image_only.append(p.number)
        if p.tables is not None:
            checked += 1
            tables += p.tables
    legacy = tuple(sorted(f for f in fonts if is_legacy_font(f)))
    audit = DocAudit(
        doc_id=doc.doc_id,
        lang=doc.lang,
        pages=len(pages),
        text_pages=text_pages,
        image_only_pages=tuple(image_only),
        tamil_ratio=tamil / letters if letters else None,
        invalid_seq_rate=100 * bad / tamil_chars if tamil_chars else None,
        garbage_rate=garbage / chars if chars else 0.0,
        legacy_fonts=legacy,
        top_fonts=tuple(fonts.most_common(5)),
        tables_found=tables,
        tables_pages_checked=checked,
        published_on_known=doc.published_on is not None,
    )
    return _with_risks(audit)


def _with_risks(a: DocAudit) -> DocAudit:
    risks: list[str] = []
    expects_tamil = a.lang in ("ta", "bi")
    if expects_tamil and (a.tamil_ratio is None or a.tamil_ratio < TAMIL_RATIO_MIN):
        risks.append("tamil_ratio below 0.30: legacy encoding or image text")
    if a.invalid_seq_rate is not None and a.invalid_seq_rate > INVALID_SEQ_MAX:
        risks.append(f"invalid Tamil sequences ({a.invalid_seq_rate:.1f}/100): repair chain or OCR")
    if a.legacy_fonts:
        risks.append(f"legacy Tamil fonts: {', '.join(a.legacy_fonts)}")
    if a.image_only_pages:
        risks.append(f"{len(a.image_only_pages)} image-only page(s): OCR")
    if a.pages and a.text_coverage < 0.9:
        risks.append(f"text layer on only {a.text_coverage:.0%} of pages")
    if a.garbage_rate > GARBAGE_MAX:
        risks.append(f"garbage characters {a.garbage_rate:.1%}: OCR")
    if not a.published_on_known:
        risks.append("published_on unknown")
    return replace(a, risks=tuple(risks))


# --------------------------------------------------------------------------- PDF adapter
def read_pdf_pages(
    path: Path, tables: TablesMode = "sample", sample_size: int = 12
) -> list[PageInfo]:
    """Read every page's text, image count and fonts with PyMuPDF; tables per ``tables`` mode.

    ``find_tables()`` costs ~2 s per page on these PDFs, so ``sample`` checks ``sample_size`` evenly
    spaced pages and ``full`` checks every page.
    """
    import pymupdf  # ingest extra only (AGPL)

    out: list[PageInfo] = []
    with pymupdf.open(path) as doc:
        check: set[int]
        if tables == "full":
            check = set(range(1, doc.page_count + 1))
        elif tables == "sample":
            check = set(sample_pages(doc.page_count, sample_size))
        else:
            check = set()
        for i in range(1, doc.page_count + 1):
            page = doc[i - 1]
            n_tables: int | None = None
            if i in check:
                found = page.find_tables()
                n_tables = len(found.tables) if found is not None else 0
            out.append(
                PageInfo(
                    number=i,
                    text=str(page.get_text("text")),
                    image_count=len(page.get_images()),
                    fonts=tuple(str(f[3]) for f in page.get_fonts()),
                    tables=n_tables,
                )
            )
    return out


# --------------------------------------------------------------------------- report
def _pct(x: float | None, digits: int = 0) -> str:
    return "—" if x is None else f"{x:.{digits}%}"


def _num(x: float | None, digits: int = 2) -> str:
    return "—" if x is None else f"{x:.{digits}f}"


def render_report(
    manifest: Manifest,
    audits: Iterable[DocAudit],
    missing: Iterable[str],
    today: date,
    tables_mode: TablesMode,
) -> str:
    """Markdown for ``docs/reports/CORPUS_AUDIT.md``."""
    audits = list(audits)
    missing = list(missing)
    docs = manifest.by_id()
    lines = [
        "# Corpus audit",
        "",
        f"Generated by `uv run brace corpus audit` on {today.isoformat()} "
        f"(manifest version {manifest.version}, {len(manifest.documents)} documents; "
        f"tables mode: `{tables_mode}`).",
        "Detector definitions and thresholds: `docs/05-RAG-PIPELINE.md` §3.",
        "",
        "| doc_id | lang | pages | text layer | tamil_ratio | invalid seq /100 | legacy fonts | "
        "image-only pages | tables (pages checked) | published_on |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for a in audits:
        lines.append(
            f"| `{a.doc_id}` | {a.lang} | {a.pages} | {_pct(a.text_coverage)} | "
            f"{_num(a.tamil_ratio)} | "
            f"{_num(a.invalid_seq_rate, 1)} | {', '.join(a.legacy_fonts) or '—'} | "
            f"{len(a.image_only_pages)} | {a.tables_found} ({a.tables_pages_checked}) | "
            f"{docs[a.doc_id].published_on or 'unknown'} |"
        )
    for doc_id in missing:
        lines.append(f"| `{doc_id}` | {docs[doc_id].lang} | **not downloaded** | | | | | | | |")

    lines += ["", "## Per document", ""]
    for a in audits:
        lines.append(f"### `{a.doc_id}`")
        fonts = ", ".join(f"{name} ({n} pages)" for name, n in a.top_fonts) or "none"
        lines.append(f"- Fonts (top 5): {fonts}")
        if a.image_only_pages:
            shown = ", ".join(str(p) for p in a.image_only_pages[:20])
            more = " …" if len(a.image_only_pages) > 20 else ""
            lines.append(f"- Image-only pages: {shown}{more}")
        lines.append(f"- Risks: {'; '.join(a.risks) if a.risks else 'none found'}")
        lines.append("")

    lines += _risk_summary(audits, missing, tables_mode)
    return "\n".join(lines).rstrip() + "\n"


def _risk_summary(audits: list[DocAudit], missing: list[str], tables_mode: TablesMode) -> list[str]:
    tamil_docs = [a for a in audits if a.lang in ("ta", "bi")]
    broken = [
        a
        for a in tamil_docs
        if a.invalid_seq_rate is not None and a.invalid_seq_rate > INVALID_SEQ_MAX
    ]
    legacy = [a for a in audits if a.legacy_fonts]
    ocr = [a for a in audits if a.image_only_pages]
    undated = [a for a in audits if not a.published_on_known]
    tabled = [a for a in audits if a.tables_found]
    lines = ["## Risks for Phase 02", ""]
    n = 1
    if missing:
        lines.append(
            f"{n}. **Missing documents ({len(missing)})**: {', '.join(missing)}. "
            "See `data/raw/MANUAL_DOWNLOADS.md`."
        )
        n += 1
    ta_ids = sorted({a.doc_id for a in broken + legacy if a.lang in ("ta", "bi")})
    en_ids = sorted({a.doc_id for a in legacy if a.lang == "en"})
    if ta_ids:
        lines.append(
            f"{n}. **Tamil text repair needed in {len(ta_ids)} Tamil document(s)**: "
            f"{', '.join(ta_ids)}. Invalid sequences and/or legacy fonts: run the docs/05 §3 "
            "repair chain (reorder → legacy conversion → OCR) and keep the per-page "
            "`extraction_method`."
        )
        n += 1
    if en_ids:
        lines.append(
            f"{n}. **Legacy-font Tamil words inside {len(en_ids)} English document(s)**: "
            f"{', '.join(en_ids)}. Only the Tamil fragments (names, headings) need the repair "
            "chain; the English text is usable as is."
        )
        n += 1
    if ocr:
        total = sum(len(a.image_only_pages) for a in ocr)
        lines.append(
            f"{n}. **OCR**: {total} image-only page(s) in {len(ocr)} document(s); Tesseract `tam` "
            "must be installed."
        )
        n += 1
    if tabled:
        lines.append(
            f"{n}. **Tables**: found in {len(tabled)} document(s) "
            f"({'sampled pages only' if tables_mode == 'sample' else tables_mode}). Eligibility "
            f"tables need "
            "table-aware chunking so rows stay intact."
        )
        n += 1
    if undated:
        lines.append(
            f"{n}. **Dates**: `published_on` unknown for {len(undated)} document(s). Freshness and "
            "conflict handling (docs/05 §11) need these dates."
        )
        n += 1
    if n == 1:
        lines.append("No risks found.")
    return lines
