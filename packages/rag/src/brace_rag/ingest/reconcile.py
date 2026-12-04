"""Reconcile OCR output with the text layer at the same position (ADR-020). Pure functions.

Legacy-font pages garble *Tamil letters*, but ASCII digits, bullets and enumerators in the text
layer are still right, and OCR is weakest exactly there (``ரூ.2.5`` read as ``ரூ.25``, ``•`` read as
``உ``, ``III.`` read as ``IIL.``). For every OCR'd line or table cell:

* OCR and text-layer number tokens of the same line are **aligned in reading order** (an LCS-style
  dynamic programme). An aligned pair with equal digits takes the text-layer spelling (restores a
  dropped ``.`` / ``,``). An aligned pair with *different* digits takes the text-layer value when
  it is a plausible OCR misreading: both have ≥ ``MIN_FIX_DIGITS`` digits and the digit edit
  distance is ≤ max(1, len // 4). Tesseract's ``tam`` model misreads ``1`` as ``4`` on the
  TAU-Marutham Policy Notes (``₹1,000`` → ``₹4,000``, ``1.20`` → ``20``); the layer's ASCII digits
  are right. Short numbers (1-2 digits) are never overwritten (the garbled layer also yields stray
  single digits from Tamil glyphs), except when the layer token is exactly ``<int>.<ocr>``: OCR
  dropped the integer part (``20`` for ``1.20``). Tamil digits in OCR output (``202௪``) are
  compared as ASCII.
* an OCR number left unaligned whose digits appear nowhere in the text layer (while the text layer
  has numbers) counts as a *number mismatch*; pages with mismatches are flagged for human review;
* a leading bullet or enumerator comes from the text layer.
"""

import re
from dataclasses import dataclass, field

from rapidfuzz.distance import Levenshtein

from brace_rag.ingest.tamil import has_tamil

NUMBER_TOKEN = re.compile(r"\d[\d,.]*\d|\d")
TAMIL_DIGITS = str.maketrans("௦௧௨௩௪௫௬௭௮௯", "0123456789")
MIN_FIX_DIGITS = 3
_EQUAL, _SIMILAR = 3, 1  # alignment scores
BULLETS = "•●▪■◦○➢➤►▶✓✔-*"
# What Tesseract makes of a bullet glyph at the start of a Tamil line.
BULLET_LOOKALIKES = ("உ", "e", "o", "°", "«", "»", "¢", "©", "®", "=", "+", "*", "-", "•")
ENUMERATOR = re.compile(
    r"^(?:[IVXLCivxlc]{1,6}\.|\(?[0-9]{1,3}[.)]|\(?[a-zA-Z][.)]|\([ivx]{1,4}\))$"
)
# Table cells whose text-layer content is safe to keep even on legacy-font pages.
SAFE_CELL = re.compile(r"^[\d\s.,()%/:\-]+$")


def _digits(token: str) -> str:
    return token.translate(TAMIL_DIGITS).replace(",", "").replace(".", "")


def dropped_integer_part(ocr_token: str, layer_token: str) -> bool:
    """OCR lost ``<int>.`` before a decimal fraction: ``20`` for ``1.20`` (``₹1.20 lakh``)."""
    whole, dot, frac = layer_token.translate(TAMIL_DIGITS).rpartition(".")
    return bool(dot and whole.isdigit() and frac == ocr_token.translate(TAMIL_DIGITS))


def plausible_misread(ocr_digits: str, layer_digits: str) -> bool:
    """Could OCR have produced ``ocr_digits`` from ``layer_digits``? (see module docstring)"""
    if ocr_digits == layer_digits:
        return True
    if min(len(ocr_digits), len(layer_digits)) < MIN_FIX_DIGITS:
        return False
    limit = max(1, len(layer_digits) // 4)
    return Levenshtein.distance(ocr_digits, layer_digits) <= limit


def _pair_score(ocr_token: str, layer_token: str) -> int:
    od, ld = _digits(ocr_token), _digits(layer_token)
    if od == ld:
        return _EQUAL
    if plausible_misread(od, ld) or dropped_integer_part(ocr_token, layer_token):
        return _SIMILAR
    return 0


def _align(ocr: list[str], layer: list[str]) -> dict[int, int]:
    """Order-preserving alignment ``ocr index -> layer index`` maximizing equal pairs first."""
    n, m = len(ocr), len(layer)
    score = [[_pair_score(o, la) for la in layer] for o in ocr]
    best = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            pair = score[i][j]
            take = best[i + 1][j + 1] + pair if pair else -1
            best[i][j] = max(take, best[i + 1][j], best[i][j + 1])
    out: dict[int, int] = {}
    i = j = 0
    while i < n and j < m:
        pair = score[i][j]
        if pair and best[i][j] == best[i + 1][j + 1] + pair:
            out[i] = j
            i, j = i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            i += 1
        else:
            j += 1
    return out


@dataclass(slots=True)
class NumberReconciliation:
    """Result of :func:`reconcile_numbers_detail`. ``corrections`` holds (ocr, layer) pairs whose
    digits differed and were replaced by the text layer's value."""

    text: str
    mismatches: int = 0
    corrections: list[tuple[str, str]] = field(default_factory=list)


def reconcile_numbers_detail(ocr_text: str, layer_text: str) -> NumberReconciliation:
    """Align OCR numbers with the text layer's (same line) and take the layer's digits."""
    layer_tokens = NUMBER_TOKEN.findall(layer_text)
    if not layer_tokens:
        return NumberReconciliation(ocr_text)
    ocr_tokens = NUMBER_TOKEN.findall(ocr_text)
    pairs = _align(ocr_tokens, layer_tokens)
    result = NumberReconciliation(ocr_text)
    counter = iter(range(len(ocr_tokens)))

    def fix(m: re.Match[str]) -> str:
        i = next(counter)
        tok = m.group(0)
        if i in pairs:
            layer = layer_tokens[pairs[i]]
            if _digits(tok) != _digits(layer):
                result.corrections.append((tok, layer))
            return layer
        if not any(_digits(tok) in _digits(t) for t in layer_tokens):
            result.mismatches += 1
        return tok

    result.text = NUMBER_TOKEN.sub(fix, ocr_text)
    return result


def reconcile_numbers(ocr_text: str, layer_text: str) -> tuple[str, int]:
    """Numbers from the text layer; return (text, mismatch count)."""
    res = reconcile_numbers_detail(ocr_text, layer_text)
    return res.text, res.mismatches


def reconcile_lead(ocr_text: str, layer_text: str) -> str:
    """Take a leading bullet or enumerator (``•``, ``III.``, ``(a)``) from the text layer."""
    layer = layer_text.strip()
    text = ocr_text.strip()
    if not layer or not text:
        return ocr_text
    if layer[0] in BULLETS and layer[0] not in "-*":
        if text[0] == layer[0]:
            return text
        if text.startswith(BULLET_LOOKALIKES):
            return f"{layer[0]} {text[1:].lstrip()}"
        return text
    layer_first = layer.split()[0]
    parts = text.split(maxsplit=1)
    if (
        ENUMERATOR.match(layer_first)
        and parts
        and parts[0] != layer_first
        and len(parts[0]) == len(layer_first)
        and not has_tamil(parts[0])  # the layer's letters are only trusted against Latin OCR
    ):
        return " ".join([layer_first, *parts[1:]])
    return text


def reconcile_detail(ocr_text: str, layer_text: str) -> NumberReconciliation:
    """Numbers and the leading bullet/enumerator; mismatches and value corrections included."""
    res = reconcile_numbers_detail(ocr_text, layer_text)
    res.text = reconcile_lead(res.text, layer_text)
    return res


def reconcile(ocr_text: str, layer_text: str) -> tuple[str, int]:
    """Both reconciliations; returns (text, number mismatches)."""
    res = reconcile_detail(ocr_text, layer_text)
    return res.text, res.mismatches
