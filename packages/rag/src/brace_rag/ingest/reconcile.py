"""Reconcile OCR output with the text layer at the same position (ADR-020). Pure functions.

Legacy-font pages garble *Tamil letters*, but ASCII digits, bullets and enumerators in the text
layer are still right, and OCR is weakest exactly there (``ரூ.2.5`` read as ``ரூ.25``, ``•`` read as
``உ``, ``III.`` read as ``IIL.``). For every OCR'd line or table cell:

* a numeric token whose digit sequence equals a text-layer token's takes the text-layer spelling
  (restores dropped ``.`` / ``,``);
* a numeric token whose digits appear nowhere in the text layer (while the text layer has numbers)
  counts as a *number mismatch*; pages with mismatches are flagged for human review;
* a leading bullet or enumerator comes from the text layer.
"""

import re

from brace_rag.ingest.tamil import has_tamil

NUMBER_TOKEN = re.compile(r"\d[\d,.]*\d|\d")
BULLETS = "•●▪■◦○➢➤►▶✓✔-*"
# What Tesseract makes of a bullet glyph at the start of a Tamil line.
BULLET_LOOKALIKES = ("உ", "e", "o", "°", "«", "»", "¢", "©", "®", "=", "+", "*", "-", "•")
ENUMERATOR = re.compile(
    r"^(?:[IVXLCivxlc]{1,6}\.|\(?[0-9]{1,3}[.)]|\(?[a-zA-Z][.)]|\([ivx]{1,4}\))$"
)
# Table cells whose text-layer content is safe to keep even on legacy-font pages.
SAFE_CELL = re.compile(r"^[\d\s.,()%/:\-]+$")


def _digits(token: str) -> str:
    return token.replace(",", "").replace(".", "")


def reconcile_numbers(ocr_text: str, layer_text: str) -> tuple[str, int]:
    """Restore number punctuation from the text layer; return (text, mismatch count)."""
    layer_tokens = NUMBER_TOKEN.findall(layer_text)
    if not layer_tokens:
        return ocr_text, 0
    by_digits: dict[str, list[str]] = {}
    for tok in layer_tokens:
        by_digits.setdefault(_digits(tok), []).append(tok)
    mismatches = 0

    def fix(m: re.Match[str]) -> str:
        nonlocal mismatches
        tok = m.group(0)
        candidates = by_digits.get(_digits(tok))
        if candidates:
            return candidates.pop(0) if len(candidates) > 1 else candidates[0]
        if not any(_digits(tok) in _digits(t) for t in layer_tokens):
            mismatches += 1
        return tok

    return NUMBER_TOKEN.sub(fix, ocr_text), mismatches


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


def reconcile(ocr_text: str, layer_text: str) -> tuple[str, int]:
    """Both reconciliations; returns (text, number mismatches)."""
    text, mismatches = reconcile_numbers(ocr_text, layer_text)
    return reconcile_lead(text, layer_text), mismatches
