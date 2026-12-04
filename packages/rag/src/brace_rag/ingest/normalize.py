"""Text normalization and number extraction (docs/05-RAG-PIPELINE.md §4). Pure functions.

* :func:`normalize_text`: NFC, stray ZWJ/ZWNJ removal, whitespace collapse (line breaks kept),
  English hyphenation repair across line breaks.
* :func:`extract_numbers`: amounts, percentages, counts and dates in canonical form for the
  numeric-grounding guard. Tamil digits and currency spellings are unified here only; display
  text keeps the original.
"""

import re
import unicodedata

from brace_rag.ingest.models import NumberMention
from brace_rag.ingest.tamil import tamil_digits_to_ascii

ZWJ, ZWNJ = "\u200d", "\u200c"
PULLI = "\u0bcd"
_SPACES = re.compile("[ \t\u00a0\u2000-\u200a\u202f\u3000]+")
_HYPHEN_BREAK = re.compile(r"([a-z])-\n([a-z])")


def _strip_joiners(text: str) -> str:
    """Keep ZWJ/ZWNJ only where they change Tamil rendering: KA + pulli + joiner + SSA (the
    க்ஷ conjunct). Everywhere else (e.g. the ZWNJ Tesseract adds after every pulli) they go."""
    out: list[str] = []
    for i, ch in enumerate(text):
        if ch in (ZWJ, ZWNJ):
            prev2 = text[max(0, i - 2) : i]
            nxt = text[i + 1] if i + 1 < len(text) else ""
            keep = prev2 == "க" + PULLI and nxt == "ஷ"
            if keep:
                out.append(ch)
            continue
        out.append(ch)
    return "".join(out)


def normalize_text(text: str, lang: str = "en") -> str:
    """NFC, joiner cleanup, whitespace collapse per line, blank-line collapse; for English (or
    mixed) text also join ``eligi-\\nble`` → ``eligible``. Line breaks are kept."""
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    text = _strip_joiners(text).replace("­", "")  # soft hyphen
    if lang != "ta":
        text = _HYPHEN_BREAK.sub(r"\1\2", text)
    lines = [_SPACES.sub(" ", line).strip() for line in text.split("\n")]
    out: list[str] = []
    for line in lines:
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip()


def join_lines(text: str, lang: str = "en") -> str:
    """Join the lines of one paragraph with spaces (after hyphenation repair)."""
    return " ".join(part for part in normalize_text(text, lang).split("\n") if part)


# --------------------------------------------------------------------------- numbers
_CURRENCY = r"(?:₹|Rs\.?|INR|ரூபாய்|ரூ\.?)"
_NUM = r"(?:\d{1,3}(?:,\d{2})+,\d{3}|\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_SCALE_WORDS: tuple[tuple[re.Pattern[str], int], ...] = (
    (re.compile(r"^(?:lakhs?|lacs?|lakh|இலட்ச\S*|லட்ச\S*)$", re.I), 100_000),
    (re.compile(r"^(?:crores?|கோடி\S*)$", re.I), 10_000_000),
    (re.compile(r"^(?:thousands?|ஆயிர\S*)$", re.I), 1_000),
)
_SCALE = r"(?:lakhs?|lacs?|crores?|thousands?|இலட்ச\S*|லட்ச\S*|கோடி\S*|ஆயிர\S*)"
_PERCENT = r"(?:%|\s?per\s?cent\b|\s?percent\b|\s?சதவீத\S*|\s?சதவிகித\S*)"
_RANGE_SEP = "\\s*(?:-|\u2013|\u2014|to|முதல்)\\s*"

_DATE = re.compile(r"(?<![\d.])(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?![\d.])")
_SECTION_NO = re.compile(r"(?<![\d.])\d+(?:\.\d+){2,}(?![\d])")
_NUMBER = re.compile(
    rf"(?P<cur>{_CURRENCY}\s?)?(?P<a>{_NUM})"
    rf"(?:(?P<sep>{_RANGE_SEP})(?P<cur2>{_CURRENCY}\s?)?(?P<b>{_NUM}))?"
    rf"(?:\s?(?P<scale>{_SCALE}))?(?P<pct>{_PERCENT})?(?:\s?(?P<cur_after>ரூபாய்\S*|rupees))?",
    re.IGNORECASE,
)


def _scale(word: str | None) -> int:
    if not word:
        return 1
    for pattern, factor in _SCALE_WORDS:
        if pattern.match(word):
            return factor
    return 1


def _fmt(value: float) -> str:
    return str(int(value)) if value == int(value) else f"{value:.4f}".rstrip("0").rstrip(".")


def _mention(raw: str, value: float, money: bool, percent: bool) -> NumberMention:
    if percent:
        return NumberMention(kind="percent", value=value, canonical=f"{_fmt(value)}%", raw=raw)
    if money:
        return NumberMention(kind="amount", value=value, canonical=f"₹{_fmt(value)}", raw=raw)
    return NumberMention(kind="count", value=value, canonical=_fmt(value), raw=raw)


def extract_numbers(text: str) -> list[NumberMention]:
    """Numbers in ``text``: amounts (₹, Rs, INR, ரூ., ரூபாய்), percentages, plain counts, ranges
    (both ends) and dd.mm.yyyy dates. Lakh/crore/thousand and இலட்சம்/கோடி/ஆயிரம் scale the
    value. Section numbers such as ``2.11.2`` are skipped. Order of appearance, no duplicates."""
    work = tamil_digits_to_ascii(unicodedata.normalize("NFC", text))
    found: list[NumberMention] = []
    taken: list[tuple[int, int]] = []

    for m in _DATE.finditer(work):
        d, mo, y = (int(g) for g in m.groups())
        if 1 <= d <= 31 and 1 <= mo <= 12:
            iso = f"{y:04d}-{mo:02d}-{d:02d}"
            found.append(NumberMention(kind="date", value=None, canonical=iso, raw=m.group(0)))
            taken.append(m.span())
    taken += [m.span() for m in _SECTION_NO.finditer(work)]

    for m in _NUMBER.finditer(work):
        start = m.start()
        if any(s <= start < e for s, e in taken):
            continue
        if start > 0 and (work[start - 1].isalpha() and work[start - 1].isascii()):
            continue  # part of an identifier such as "G.O.(Ms)No" or "F1"
        factor = _scale(m.group("scale"))
        money = bool(m.group("cur") or m.group("cur2") or m.group("cur_after"))
        percent = bool(m.group("pct"))
        raw = m.group(0).strip()
        for g in ("a", "b"):
            num = m.group(g)
            if num is None:
                continue
            value = float(num.replace(",", "")) * factor
            found.append(_mention(raw, value, money, percent))

    seen: set[tuple[str, str]] = set()
    unique: list[NumberMention] = []
    for n in found:
        key = (n.kind, n.canonical)
        if key not in seen:
            seen.add(key)
            unique.append(n)
    return unique
