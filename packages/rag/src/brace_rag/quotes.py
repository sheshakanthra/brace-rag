"""Is a quote really on the page it cites? Shared by the golden-set and rule validators."""

import json
import re
import unicodedata
from collections.abc import Callable
from pathlib import Path

from rapidfuzz import fuzz

PageText = Callable[[str, int], str | None]  # (doc_id, page) -> text, None if not available

_DIGITS = re.compile(r"\d+")


def normalize_for_match(text: str) -> str:
    """NFC, collapsed whitespace, casefolded: the form quotes and pages are compared in."""
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def quote_score(quote: str, text: str) -> float:
    """Best fuzzy match (0-100) of ``quote`` anywhere in ``text``."""
    return fuzz.partial_ratio(normalize_for_match(quote), normalize_for_match(text))


def missing_digits(quote: str, text: str) -> list[str]:
    """Digit runs in ``quote`` that ``text`` does not contain.

    Fuzzy matching forgives one wrong character in a long quote, but a wrong digit changes an age or
    an amount, so digits must match exactly.
    """
    have = set(_DIGITS.findall(text))
    return [d for d in _DIGITS.findall(quote) if d not in have]


def processed_page_text(processed_dir: Path) -> PageText:
    """Page text from ``data/processed/<doc_id>.pages.jsonl`` (Phase 02 output; lines carry ``page``
    and ``text``). Returns None when the file or page is absent."""
    cache: dict[str, dict[int, str]] = {}

    def lookup(doc_id: str, page: int) -> str | None:
        if doc_id not in cache:
            path = processed_dir / f"{doc_id}.pages.jsonl"
            pages: dict[int, str] = {}
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        row = json.loads(line)
                        pages[int(row["page"])] = str(row["text"])
            cache[doc_id] = pages
        return cache[doc_id].get(page)

    return lookup
