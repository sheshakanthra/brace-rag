"""Whole-word phrase matching for Tamil, English and Tanglish lexicons."""

import re
import unicodedata
from collections.abc import Iterable

TAMIL = re.compile("[஀-௿]")
LATIN = re.compile("[A-Za-z]")
_TOKEN = re.compile("[0-9A-Za-z஀-௿]+")
_APOSTROPHES = re.compile(r"['`‘’]")  # noqa: RUF001


def tokens(text: str) -> list[str]:
    """Casefolded words. Apostrophes vanish, so "I'm" is one word: ``im``."""
    plain = _APOSTROPHES.sub("", unicodedata.normalize("NFC", text)).casefold()
    return _TOKEN.findall(plain)


def _same(word: str, want: str, last: bool) -> bool:
    """Equal; or, for the last word of a Tamil phrase, ``want`` plus an ending."""
    return word == want or (last and bool(TAMIL.search(want)) and word.startswith(want))


def find_phrase(words: list[str], phrase: str) -> list[tuple[int, int]]:
    """``[start, end)`` of every place where ``phrase`` occurs in ``words``."""
    want = tokens(phrase)
    if not want:
        return []
    n = len(want)
    return [
        (i, i + n)
        for i in range(len(words) - n + 1)
        if all(_same(words[i + j], want[j], j == n - 1) for j in range(n))
    ]


def has_any(words: list[str], phrases: Iterable[str]) -> bool:
    """True if any phrase occurs."""
    return any(find_phrase(words, p) for p in phrases)
