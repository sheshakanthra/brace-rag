"""Remove personal identifiers from user text before it reaches an LLM or the disk (docs/05 §12).

Covers Aadhaar-like numbers, Indian mobile numbers, email addresses, PAN and other long digit runs
(bank accounts, ration cards). Amounts, ages and dates are left alone: the pipeline needs them.
Names cannot be detected reliably and are never logged.
"""

import re
import unicodedata
from typing import NewType

Scrubbed = NewType("Scrubbed", str)
"""Text that went through :func:`scrub`. Prompt builders accept nothing else from users."""

_NOT_MONEY = r"(?<!₹)(?<!₹ )(?<!\brs)(?<!\brs )(?<!\brs\.)(?<!\brs\. )(?<!ரூ)(?<!ரூ\.)(?<!ரூ\. )"
_NOT_RUPEES = r"(?!\s*(?:rupees|rs\b|ரூபாய்))"
_START = r"(?<![\d.,])"
_END = r"(?![\d]|[.,]\d)"

_RULES: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(pattern, re.IGNORECASE), label)
    for pattern, label in (
        (r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[EMAIL]"),
        (r"(?<![a-z0-9])[a-z]{5}\d{4}[a-z](?![a-z0-9])", "[PAN]"),
        (rf"{_START}\d{{4}}[ -]\d{{4}}[ -]\d{{4}}[ -]\d{{4}}{_END}", "[NUMBER]"),
        (rf"{_START}\d{{4}}([ -]?)\d{{4}}\1\d{{4}}{_END}", "[AADHAAR]"),
        (
            rf"{_NOT_MONEY}{_START}(?:\+?91[ -]?|0)?"
            r"(?:[6-9]\d{4}[ -]?\d{5}|[6-9]\d{2}[ -]\d{3}[ -]\d{4}|[6-9]\d{3}[ -]\d{3}[ -]\d{3})"
            rf"{_END}{_NOT_RUPEES}",
            "[PHONE]",
        ),
        (rf"{_NOT_MONEY}{_START}\d{{9,18}}{_END}{_NOT_RUPEES}", "[NUMBER]"),
    )
)


def scrub(text: str) -> Scrubbed:
    """``text`` with every identifier replaced by a typed placeholder."""
    out = unicodedata.normalize("NFC", text)
    for pattern, label in _RULES:
        out = pattern.sub(label, out)
    return Scrubbed(out)
