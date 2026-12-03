"""Tamil text detectors and repairs (docs/05-RAG-PIPELINE.md §3). Pure functions, no I/O.

Detectors: ``tamil_ratio``, ``invalid_seq_rate``, ``legacy_font``, ``empty_text`` and ``garbage``.
Repairs: pre-base vowel reorder (+ NFC) and legacy-encoding conversion via ``open-tamil``, scored
by word *validity*. OCR, the last step of the chain, lives in :mod:`brace_rag.ingest.ocr`.

Validity cannot detect a *wrong but well-formed* mapping (TAU-Marutham glyphs copied as other
valid letters, ADR-020), so legacy conversion only runs for font families with a known table.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from brace_rag.ingest.config import DetectorConfig

TAMIL_BLOCK = (0x0B80, 0x0BFF)
TAMIL_CONSONANTS = (0x0B95, 0x0BB9)
TAMIL_DEPENDENT_SIGNS = (0x0BBE, 0x0BCD)  # vowel signs U+0BBE..U+0BCC and pulli U+0BCD
TAMIL_AU_LENGTH = 0x0BD7
PRE_BASE_SIGNS = (0x0BC6, 0x0BC8)  # ெ ே ை: written before the consonant visually
TAMIL_DIGITS = (0x0BE6, 0x0BEF)

# Known legacy (non-Unicode) Tamil font families, matched against the base font name (subset
# prefixes stripped). TAU-* is the TN Govt font family; TSC/TAM/TAB are TSCII-era encodings.
LEGACY_FONT_PATTERN = re.compile(
    r"^(TAU[-_]|TSC|TAM[-_]|TAB[-_]|Bamini|Vanavil|Elango|Shree|LT[-_]?TM|Kalaimagal|Amudham|Mylai|"
    r"Senthamil|Sun[-_]?Tommy|Kavi|Valluvar|Tamil[-_]?Bible|Murasoli|Diamond)",
    re.IGNORECASE,
)
SUBSET_PREFIX = re.compile(r"^(?:[A-Z]{6}\+)+")  # re-subsetted PDFs stack prefixes
NAME_ESCAPE = re.compile(r"#([0-9A-Fa-f]{2})")  # PDF name escapes, e.g. #20 = space

# Legacy family -> open-tamil converter names, tried in order (best validity wins). Families that
# are absent (TAU-*, LT-TM-*) have no faithful converter: their text goes to OCR (ADR-020).
LEGACY_CONVERTERS: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (re.compile(r"^Bamini", re.I), ("bamini2unicode",)),
    (re.compile(r"^TSC", re.I), ("tscii2unicode",)),
    (re.compile(r"^Vanavil", re.I), ("vanavil2unicode",)),
    (re.compile(r"^TAB[-_]", re.I), ("tab2unicode",)),
    (re.compile(r"^TAM[-_]", re.I), ("tam2unicode",)),
    (re.compile(r"^Shree", re.I), ("shreelipi2unicode", "shreelipiavid2unicode")),
    (re.compile(r"^Mylai", re.I), ("mylai2unicode",)),
    (re.compile(r"^Murasoli", re.I), ("murasoli2unicode",)),
    (re.compile(r"^Kavi", re.I), ("kavipriya2unicode",)),
)


def _in(cp: int, bounds: tuple[int, int]) -> bool:
    return bounds[0] <= cp <= bounds[1]


def is_tamil(ch: str) -> bool:
    """True for any character in the Tamil Unicode block."""
    return _in(ord(ch), TAMIL_BLOCK)


def is_consonant(ch: str) -> bool:
    """True for a Tamil consonant U+0B95..U+0BB9."""
    return _in(ord(ch), TAMIL_CONSONANTS)


def has_tamil(text: str) -> bool:
    """True if ``text`` contains at least one Tamil character."""
    return any(is_tamil(ch) for ch in text)


# --------------------------------------------------------------------------- detectors
def letter_counts(text: str) -> tuple[int, int]:
    """(Tamil letters incl. vowel signs, all letters incl. marks)."""
    tamil = total = 0
    for ch in text:
        if unicodedata.category(ch)[0] in "LM":
            total += 1
            if is_tamil(ch):
                tamil += 1
    return tamil, total


def tamil_ratio(text: str) -> float | None:
    """Tamil letters / all letters; None when the text has no letters."""
    tamil, total = letter_counts(text)
    return tamil / total if total else None


def invalid_sequences(text: str) -> tuple[int, int]:
    """(dependent vowel signs not preceded by a consonant, Tamil characters).

    A dependent sign U+0BBE..U+0BCD must follow a consonant U+0B95..U+0BB9. Valid Unicode Tamil
    never breaks this; visual-order or legacy-mapped text does.
    """
    bad = tamil = 0
    prev = ""
    for ch in text:
        cp = ord(ch)
        if _in(cp, TAMIL_BLOCK):
            tamil += 1
            if _in(cp, TAMIL_DEPENDENT_SIGNS) and not (prev and is_consonant(prev)):
                bad += 1
        prev = ch
    return bad, tamil


def invalid_seq_rate(text: str) -> float | None:
    """Invalid sequences per 100 Tamil characters; None when there is no Tamil."""
    bad, tamil = invalid_sequences(text)
    return 100 * bad / tamil if tamil else None


def _is_glyph_code(ch: str) -> bool:
    """Latin-1 supplement / C1 characters: how unmapped legacy glyph ids surface in copied text."""
    cp = ord(ch)
    return 0x80 <= cp <= 0xFF and cp != 0xA0  # NBSP is ordinary whitespace


def garbage_chars(text: str) -> int:
    """U+FFFD, control (other than whitespace) and private-use characters, plus Latin-1 glyph codes
    that touch a Tamil character (``ேவைலவாÞÜப``: unmapped ligatures)."""
    n = 0
    for i, ch in enumerate(text):
        cat = unicodedata.category(ch)
        if ch == "�" or cat == "Co" or (cat == "Cc" and ch not in "\n\r\t"):
            n += 1
        elif _is_glyph_code(ch):
            near = text[max(0, i - 1) : i] + text[i + 1 : i + 2]
            if any(is_tamil(c) or _is_glyph_code(c) for c in near):
                n += 1
    return n


def garbage_rate(text: str) -> float:
    """Garbage characters / all non-space characters."""
    chars = sum(1 for ch in text if not ch.isspace())
    return garbage_chars(text) / chars if chars else 0.0


def base_font(name: str) -> str:
    """Strip PDF subset prefixes (``ABCDEF+``, possibly repeated); decode ``#xx`` name escapes."""
    decoded = NAME_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), name)
    return SUBSET_PREFIX.sub("", decoded)


def is_legacy_font(name: str) -> bool:
    """True if the font belongs to a known legacy Tamil encoding family."""
    return bool(LEGACY_FONT_PATTERN.match(base_font(name)))


def legacy_converters(font: str) -> tuple[str, ...]:
    """open-tamil converter names for a legacy font; empty if there is no faithful converter."""
    name = base_font(font)
    for pattern, names in LEGACY_CONVERTERS:
        if pattern.match(name):
            return names
    return ()


def is_legacy_span(text: str, font: str) -> bool:
    """True if a span's text must not be trusted as is: a legacy font holding non-ASCII text, or
    any text in a family whose encoding reuses ASCII codes (Bamini, Vanavil … have converters)."""
    if not is_legacy_font(font):
        return False
    return not text.isascii() or bool(legacy_converters(font))


def is_empty_text(text: str, image_count: int, min_chars: int) -> bool:
    """``empty_text``: fewer than ``min_chars`` non-space characters on a page that has images."""
    return image_count > 0 and len("".join(text.split())) < min_chars


# --------------------------------------------------------------------------- validity
_OTHER_SIGNS = frozenset({chr(TAMIL_AU_LENGTH)})


def is_wellformed_word(word: str) -> bool:
    """A whitespace token is well-formed if every Tamil sign follows a consonant (no two signs in a
    row after NFC) and it holds no glyph codes, control or private-use characters."""
    prev = ""
    for ch in word:
        cp = ord(ch)
        if _in(cp, TAMIL_BLOCK):
            if (_in(cp, TAMIL_DEPENDENT_SIGNS) or ch in _OTHER_SIGNS) and not (
                prev and is_consonant(prev)
            ):
                return False
        else:
            cat = unicodedata.category(ch)
            if ch == "�" or cat in ("Cc", "Co", "Cn") or _is_glyph_code(ch):
                return False
            if cat[0] == "L" and not ch.isascii():
                return False
        prev = ch
    return True


def word_validity(text: str) -> float | None:
    """Share of Tamil-bearing words that are well-formed; None if there are no Tamil words."""
    words = [w for w in text.split() if has_tamil(w)]
    if not words:
        return None
    return sum(map(is_wellformed_word, words)) / len(words)


# --------------------------------------------------------------------------- assessment
@dataclass(frozen=True, slots=True)
class TamilCheck:
    """Detector values for one piece of text."""

    tamil_ratio: float | None
    invalid_seq_rate: float | None
    garbage_rate: float
    validity: float | None

    def problems(self, cfg: DetectorConfig, expect_tamil: bool = False) -> list[str]:
        """Detector names that fire (empty list = acceptable as is)."""
        out: list[str] = []
        if expect_tamil and (self.tamil_ratio is None or self.tamil_ratio < cfg.tamil_ratio_min):
            out.append("tamil_ratio")
        if self.invalid_seq_rate is not None and self.invalid_seq_rate > cfg.invalid_seq_max:
            out.append("invalid_seq")
        if self.garbage_rate > cfg.garbage_max:
            out.append("garbage")
        if self.validity is not None and self.validity < cfg.min_validity:
            out.append("validity")
        return out


def assess(text: str) -> TamilCheck:
    """Run every text detector on ``text``."""
    return TamilCheck(
        tamil_ratio=tamil_ratio(text),
        invalid_seq_rate=invalid_seq_rate(text),
        garbage_rate=garbage_rate(text),
        validity=word_validity(text),
    )


# --------------------------------------------------------------------------- repairs
def reorder_prebase(text: str) -> str:
    """Move a pre-base sign (ெ ே ை) that precedes its consonant to after it, then NFC.

    This is the docs/05 §3 rule ``(?<![க-ஹ])([ெ-ை])([க-ஹ]) → \\2\\1`` evaluated left to right
    with the look-behind on the *output*, so chained visual-order syllables (``ேவைல`` → ``வேலை``)
    are fixed too. Valid text never matches, so the step is a no-op on healthy pages; NFC then
    recomposes ொ / ோ / ௌ.
    """
    out: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if (
            _in(ord(ch), PRE_BASE_SIGNS)
            and nxt
            and is_consonant(nxt)
            and not (out and is_consonant(out[-1]))
        ):
            out += [nxt, ch]
            i += 2
            continue
        out.append(ch)
        i += 1
    return unicodedata.normalize("NFC", "".join(out))


Converter = Callable[[str], str]


def open_tamil_converter(name: str) -> Converter:
    """Look up an ``open-tamil`` ``txt2unicode`` converter by name (lazy import)."""
    from tamil import txt2unicode  # ingest extra only

    fn: Converter = getattr(txt2unicode, name)
    return fn


def convert_legacy(
    text: str, names: Iterable[str], load: Callable[[str], Converter] = open_tamil_converter
) -> tuple[str, float, str] | None:
    """Try each converter; return (text, validity, converter) for the best one, or None.

    The output is reordered and NFC-normalized before scoring. The caller accepts it only if the
    validity reaches ``DetectorConfig.min_validity`` (docs/05 §3 step 2).
    """
    best: tuple[str, float, str] | None = None
    for name in names:
        converted = reorder_prebase(load(name)(text))
        validity = word_validity(converted)
        score = 0.0 if validity is None else validity
        if best is None or score > best[1]:
            best = (converted, score, name)
    return best


def tamil_digits_to_ascii(text: str) -> str:
    """Tamil digits U+0BE6..U+0BEF -> 0-9 (numbers index only; display text keeps the original)."""
    return "".join(
        chr(ord(ch) - TAMIL_DIGITS[0] + ord("0")) if _in(ord(ch), TAMIL_DIGITS) else ch
        for ch in text
    )
