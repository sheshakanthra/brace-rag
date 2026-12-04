"""Cross-check Tamil page numbers against the English edition (Phase 03, after ADR-020's OCR).

The text layer fixes OCR digit misreads line by line (:mod:`brace_rag.ingest.reconcile`). This is
the second, independent check: every Tamil Policy Note has an English twin (``…-ta`` / ``…-en``).

1. Numbers are compared in canonical form (``extract_numbers``: ``ரூ.1.20 இலட்சம்`` and
   ``Rs.1.20 lakh`` are both ``₹120000``).
2. Each Tamil page is matched to the English page sharing the most *significant* numbers (amounts,
   percentages, dates, and counts ≥ 100 that are not years); at least two shared, or one when the
   Tamil page has only one.
3. A Tamil number is *confirmed* when its canonical value is on the matched English page or a
   neighbour (sections break at different places in the two editions). Everything else is listed
   for human review; nothing is changed here (the editions may legitimately differ).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from brace_rag.corpus.manifest import Manifest
from brace_rag.ingest.models import NumberMention, PageRecord
from brace_rag.ingest.normalize import extract_numbers

MIN_SHARED = 2
YEAR_RANGE = (1900, 2100)


def twin_doc_id(doc_id: str) -> str | None:
    """``…-ta`` -> ``…-en`` (None for other ids)."""
    return doc_id[:-3] + "-en" if doc_id.endswith("-ta") else None


def significant(n: NumberMention) -> bool:
    """Numbers specific enough to match pages on."""
    if n.kind != "count":
        return True
    v = n.value or 0
    if v != int(v):
        return True
    return v >= 100 and not (YEAR_RANGE[0] <= v <= YEAR_RANGE[1])


def value_key(n: NumberMention) -> str:
    """What two editions must agree on: the value, with or without a currency marker (OCR can
    garble ``ரூ.`` while the number is right)."""
    return n.canonical.removeprefix("₹")


def page_values(page: PageRecord) -> list[NumberMention]:
    """Canonical numbers on a page, without the printed page number (a bare number on the last
    line, which always differs between the two editions)."""
    lines = [ln.strip() for ln in page.text.splitlines() if ln.strip()]
    body = "\n".join(lines[:-1]) if lines and lines[-1].isdigit() else page.text
    return extract_numbers(body)


@dataclass(slots=True)
class DocCrossCheck:
    """Result for one Tamil document."""

    doc_id: str
    en_doc_id: str
    pages: int = 0
    matched: dict[int, int] = field(default_factory=dict)  # ta page -> en page
    numbers: int = 0
    confirmed: int = 0
    unconfirmed: list[tuple[int, str, str]] = field(default_factory=list)  # page, raw, canonical
    unmatched_numbers: int = 0  # numbers on Tamil pages with no English match


def match_page(ta_values: set[str], en_pages: Mapping[int, set[str]]) -> tuple[int | None, int]:
    """The English page sharing the most values, if enough are shared. Ties: lower page."""
    best, score = None, 0
    for q in sorted(en_pages):
        s = len(ta_values & en_pages[q])
        if s > score:
            best, score = q, s
    need = 1 if len(ta_values) == 1 else MIN_SHARED
    return (best, score) if score >= need else (None, score)


def crosscheck_doc(
    doc_id: str, en_doc_id: str, ta_pages: Sequence[PageRecord], en_pages: Sequence[PageRecord]
) -> DocCrossCheck:
    """Cross-check one Tamil document against its English twin."""
    out = DocCrossCheck(doc_id, en_doc_id, pages=len(ta_pages))
    en_all = {p.page: {value_key(n) for n in page_values(p)} for p in en_pages}
    en_sig = {p.page: {value_key(n) for n in page_values(p) if significant(n)} for p in en_pages}
    for page in sorted(ta_pages, key=lambda p: p.page):
        values = page_values(page)
        out.numbers += len(values)
        q, _ = match_page({value_key(n) for n in values if significant(n)}, en_sig)
        if q is None:
            out.unmatched_numbers += len(values)
            continue
        out.matched[page.page] = q
        near = set().union(*(en_all.get(x, set()) for x in (q - 1, q, q + 1)))
        for n in values:
            if value_key(n) in near:
                out.confirmed += 1
            else:
                out.unconfirmed.append((page.page, n.raw, n.canonical))
    return out


def crosscheck(
    manifest: Manifest, pages_by_doc: Mapping[str, Sequence[PageRecord]]
) -> list[DocCrossCheck]:
    """Every Tamil document whose English twin was ingested."""
    out: list[DocCrossCheck] = []
    for doc in manifest.documents:
        twin = twin_doc_id(doc.doc_id)
        if doc.lang != "ta" or twin is None:
            continue
        if doc.doc_id in pages_by_doc and twin in pages_by_doc:
            out.append(
                crosscheck_doc(doc.doc_id, twin, pages_by_doc[doc.doc_id], pages_by_doc[twin])
            )
    return out


def render_crosscheck(
    results: Sequence[DocCrossCheck], corrections: Mapping[str, int]
) -> list[str]:
    """Markdown section for INGESTION_SUMMARY.md."""
    lines = [
        "## Tamil numbers: text-layer corrections and English cross-check",
        "",
        "OCR numbers on Tamil pages are aligned with the text layer's digits line by line; "
        "plausible misreadings (mostly `1` read as `4`) take the layer's value. Each Tamil page "
        "is then matched to the English page sharing the most significant numbers, and every "
        "Tamil number is looked up there (± 1 page). Unconfirmed numbers are listed for review; "
        "the cross-check changes nothing.",
        "",
        "| Doc | TA pages | corrected from layer | numbers | EN-matched pages | EN-confirmed | "
        "unconfirmed | on unmatched pages |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r.doc_id} | {r.pages} | {corrections.get(r.doc_id, 0)} | {r.numbers} | "
            f"{len(r.matched)} | {r.confirmed} | {len(r.unconfirmed)} | {r.unmatched_numbers} |"
        )
    tot = (
        sum(corrections.get(r.doc_id, 0) for r in results),
        sum(r.numbers for r in results),
        sum(r.confirmed for r in results),
        sum(len(r.unconfirmed) for r in results),
        sum(r.unmatched_numbers for r in results),
    )
    lines.append(
        f"| **total** | {sum(r.pages for r in results)} | {tot[0]} | {tot[1]} | "
        f"{sum(len(r.matched) for r in results)} | {tot[2]} | {tot[3]} | {tot[4]} |"
    )
    lines += ["", "Unconfirmed numbers (Tamil page → matched English page):", ""]
    any_listed = False
    for r in results:
        for page, raw, canon in r.unconfirmed:
            any_listed = True
            lines.append(
                f"- {r.doc_id} p{page} → {r.en_doc_id} p{r.matched.get(page)}: `{raw}` ({canon})"
            )
    if not any_listed:
        lines.append("- none")
    return [*lines, ""]
