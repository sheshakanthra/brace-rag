"""Numbers in an answer or a source, in a form that can be compared (numeric-grounding guard).

Digits come from :func:`brace_rag.ingest.normalize.extract_numbers`. Number words ("three", மூன்று,
"two lakh", ஐயாயிரம்) are read here, because a model may spell out what it cannot ground.
"""

import math
import re
import unicodedata
from dataclasses import dataclass

from brace_rag.ingest.normalize import extract_numbers
from brace_rag.ingest.tamil import tamil_digits_to_ascii

_WORD = re.compile(r"[A-Za-z஀-௿]+|[^\sA-Za-z஀-௿-]")  # a word, or what separates two numbers
_SCALED_DIGITS = re.compile(
    r"\d[\d,.]*\s?(?:lakhs?|lacs?|crores?|thousands?|hundreds?|இ?லட்ச\S*|கோடி\S*|ஆயிர\S*|நூறு\S*)",
    re.IGNORECASE,
)
_DOTTED = re.compile(r"(?<![\d.])\d+(?:\.\d+){2,}(?!\d)")
_DATE = re.compile(r"\d{1,2}\.\d{1,2}\.\d{4}")

_ENGLISH: dict[str, float] = {
    word: float(n)
    for n, word in enumerate(
        [
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
            "twenty",
        ],
        start=2,
    )
} | {
    word: float(n)
    for n, word in zip(
        range(30, 100, 10),
        ["thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"],
        strict=True,
    )
}
HUNDRED = 100.0
_ENGLISH_SCALES: dict[str, float] = {
    "hundred": HUNDRED,
    "thousand": 1e3,
    "lakh": 1e5,
    "lakhs": 1e5,
    "lac": 1e5,
    "lacs": 1e5,
    "crore": 1e7,
    "crores": 1e7,
}
# Tamil words take endings (மூன்றாம், ஐந்தாண்டு), so most entries are stems, longest first. The short
# ones that begin ordinary words (ஆறுதல் "comfort", எட்டும் "will reach") must match whole.
_TAMIL_STEMS: tuple[tuple[str, float], ...] = (
    ("தொண்ணூ", 90),
    ("பன்னிர", 12),
    ("பதினை", 15),
    ("பதினா", 16),
    ("பதினே", 17),
    ("பதினெ", 18),
    ("இருபத", 20),
    ("முப்பத", 30),
    ("நாற்பத", 40),
    ("ஐம்பத", 50),
    ("அறுபத", 60),
    ("எழுபத", 70),
    ("எண்பத", 80),
    ("ஒன்பத", 9),
    ("இரண்டு", 2),
    ("இரண்டா", 2),
    ("மூன்று", 3),
    ("மூன்றா", 3),
    ("நான்கு", 4),
    ("நான்கா", 4),
    ("ஐந்து", 5),
    ("ஐந்தா", 5),
)
_TAMIL_WHOLE: dict[str, float] = {
    "ஆறு": 6,
    "ஆறாம்": 6,
    "ஏழு": 7,
    "எட்டு": 8,
    "பத்து": 10,
    "பத்தாம்": 10,
}
_TAMIL_SCALES: tuple[tuple[str, float], ...] = (
    ("நூறு", HUNDRED),
    ("நூற்று", HUNDRED),
    ("ஆயிர", 1e3),
    ("இலட்ச", 1e5),
    ("லட்ச", 1e5),
    ("கோடி", 1e7),
)
# First parts of compounds such as ஐயாயிரம் (5,000).
_THOUSANDS: dict[str, float] = {
    "ஓர": 1,
    "இரண்ட": 2,
    "மூவ": 3,
    "மூன்ற": 3,
    "நால": 4,
    "நான்க": 4,
    "ஐய": 5,
    "ஐந்த": 5,
    "ஆற": 6,
    "ஏழ": 7,
    "எட்ட": 8,
    "ஒன்பத": 9,
    "பத்த": 10,
    "பன்னிரண்ட": 12,
    "பதினைந்த": 15,
    "பதினெட்ட": 18,
    "இருபத": 20,
    "இருபத்தைந்த": 25,
    "முப்பத": 30,
    "ஐம்பத": 50,
}
_COMPOUND = "ாயிர"
UNREADABLE = -1.0  # a number word we cannot read: never grounded


@dataclass(frozen=True, slots=True)
class Numbers:
    """The numbers in a text. ``plain`` are amounts, ages and counts; ``dotted`` are strings such as
    2.11.2, compared as written."""

    plain: frozenset[float] = frozenset()
    percents: frozenset[float] = frozenset()
    dates: frozenset[str] = frozenset()
    dotted: frozenset[str] = frozenset()

    def __or__(self, other: "Numbers") -> "Numbers":
        return Numbers(
            self.plain | other.plain,
            self.percents | other.percents,
            self.dates | other.dates,
            self.dotted | other.dotted,
        )

    def missing_from(self, allowed: "Numbers") -> list[str]:
        """What ``allowed`` does not contain. A percentage may be a bare number in the source
        ("40" in a "%" column), but money and ages never match a percentage."""
        out = [_show(v) for v in sorted(self.plain - allowed.plain)]
        out += [f"{_show(v)}%" for v in sorted(self.percents - allowed.percents - allowed.plain)]
        return out + sorted(self.dates - allowed.dates) + sorted(self.dotted - allowed.dotted)


def _show(value: float) -> str:
    if value == UNREADABLE:
        return "a number written in words"
    return f"{value:.0f}" if value == int(value) else f"{value:g}"


def _scale(word: str) -> float | None:
    if word in _ENGLISH_SCALES:
        return _ENGLISH_SCALES[word]
    return next((v for stem, v in _TAMIL_SCALES if word.startswith(stem)), None)


def _unit(word: str) -> float | None:
    if word in _ENGLISH:
        return _ENGLISH[word]
    if word in _TAMIL_WHOLE:
        return _TAMIL_WHOLE[word]
    if _COMPOUND in word:
        thousands = _THOUSANDS.get(word.split(_COMPOUND, 1)[0])
        return UNREADABLE if thousands is None else thousands * 1000
    return next((v for stem, v in _TAMIL_STEMS if word.startswith(stem)), None)


def word_numbers(text: str) -> set[float]:
    """Numbers written in words. "One" alone is ignored: ஒரு and "one" are mostly articles."""
    out: set[float] = set()
    total = current = 0.0  # "two lakh five thousand": total 200000, current 5
    seen = False
    for token in [*_WORD.findall(_SCALED_DIGITS.sub(" ; ", text)), ";"]:
        word = token.casefold()
        scale, unit = _scale(word), _unit(word)
        if scale is None and unit is None:
            if seen:
                out.add(UNREADABLE if total < 0 or current < 0 else total + current)
            total, current, seen = 0.0, 0.0, False
            continue
        seen = True
        if unit is not None:
            current += unit if unit != UNREADABLE else -math.inf
        elif scale == HUNDRED:
            current = (current or 1.0) * HUNDRED
        elif scale is not None:
            total, current = total + (current or 1.0) * scale, 0.0
    return out


def numbers_in(text: str) -> Numbers:
    """Every number in ``text``."""
    work = tamil_digits_to_ascii(unicodedata.normalize("NFC", text))
    plain, percents, dates = word_numbers(work), set[float](), set[str]()
    for m in extract_numbers(work):
        if m.kind == "date":
            dates.add(m.canonical)
        elif m.value is not None:
            (percents if m.kind == "percent" else plain).add(round(m.value, 4))
    dotted = {d for d in _DOTTED.findall(work) if not _DATE.fullmatch(d)}
    return Numbers(frozenset(plain), frozenset(percents), frozenset(dates), frozenset(dotted))
