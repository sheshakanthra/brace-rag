"""Normalization and number extraction (docs/05 §4)."""

import pytest

from brace_rag.ingest.normalize import extract_numbers, join_lines, normalize_text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Rs.1,20,000 per annum", ["₹120000"]),
        ("income below 1,20,000", ["120000"]),
        ("1.2 lakh", ["120000"]),
        ("Rs.1.2 lakh", ["₹120000"]),
        ("ரூ.1.2 லட்சம்", ["₹120000"]),
        ("ரூ.3 இலட்சத்திற்கு மிகாமல்", ["₹300000"]),
        ("₹ 5,000", ["₹5000"]),
        ("INR 750", ["₹750"]),
        ("1,00,000 ரூபாய்", ["₹100000"]),
        ("60%", ["60%"]),
        ("40 per cent", ["40%"]),
        ("40 சதவிகிதம்", ["40%"]),
        ("௧௮ வயது", ["18"]),
        ("18 to 60 years", ["18", "60"]),
        ("Rs.2.5 lakh to Rs.3 lakh", ["₹250000", "₹300000"]),
        ("Rs.1,200 crore", ["₹12000000000"]),
        ("2 thousand", ["2000"]),
        ("dated 29.03.2020", ["2020-03-29"]),
        ("section 2.11.2 says", []),
        ("G.O.(Ms)No.12 and F1", ["12"]),
    ],
)
def test_extract_numbers(text: str, expected: list[str]) -> None:
    assert [n.canonical for n in extract_numbers(text)] == expected


def test_number_kinds_and_dedup() -> None:
    found = extract_numbers("Rs.5,000 and ₹5,000 and 60% and 29.03.2020")
    assert [(n.kind, n.canonical) for n in found] == [
        ("date", "2020-03-29"),
        ("amount", "₹5000"),
        ("percent", "60%"),
    ]


def test_normalize_removes_stray_joiners_but_keeps_kssa() -> None:
    assert normalize_text("திட்டத்தின்‌ வேண்டும்‌") == "திட்டத்தின் வேண்டும்"
    assert normalize_text("க்‍ஷ") == "க்‍ஷ"  # the one conjunct where it matters


def test_normalize_whitespace_and_hyphenation() -> None:
    assert normalize_text("a  \t b\n\n\n\nc") == "a b\n\nc"
    assert normalize_text("eligi-\nble") == "eligible"
    assert normalize_text("eligi-\nble", lang="ta") == "eligi-\nble"
    assert join_lines("one\ntwo\n three") == "one two three"


def test_normalize_is_nfc() -> None:
    assert normalize_text("கொ") == "கொ"


def test_grouped_number_keeps_its_decimals() -> None:
    # "₹2,761.80 lakh" was read as ₹2761 plus "80 lakh" (Phase 03 cross-check finding).
    got = [
        (n.kind, n.canonical) for n in extract_numbers("a sum of ₹2,761.80 lakh and ₹1,23,456.5")
    ]
    assert got == [("amount", "₹276180000"), ("amount", "₹123456.5")]
