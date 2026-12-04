"""OCR / text-layer reconciliation (ADR-020)."""

import pytest

from brace_rag.ingest.reconcile import (
    dropped_integer_part,
    plausible_misread,
    reconcile,
    reconcile_detail,
    reconcile_lead,
    reconcile_numbers,
    reconcile_numbers_detail,
)


def test_restores_dropped_decimal_point() -> None:
    text, mism = reconcile_numbers("ஆண்டுக்கு ரூ.25 இலட்சத்திற்குக் கீழ்", "ஆÙ©க¤ Ä.2.5 இலØச")
    assert text == "ஆண்டுக்கு ரூ.2.5 இலட்சத்திற்குக் கீழ்"
    assert mism == 0


def test_counts_unconfirmed_numbers() -> None:
    _, mism = reconcile_numbers("வயது 18 முதல் 59", "வய« \x14\x1b ம 59")
    assert mism == 1  # 18 is encoded as control codes in the layer: unconfirmed


def test_no_layer_numbers_means_no_judgement() -> None:
    assert reconcile_numbers("ரூ.300", "garbled ÞÜ") == ("ரூ.300", 0)


def test_lead_bullet_and_enumerator() -> None:
    assert reconcile_lead("உ ஆண்டுக்கு", "• ஆÙ©க¤") == "• ஆண்டுக்கு"
    assert reconcile_lead("உஐந்து ஏக்கர்", "• ஐÚ«") == "• ஐந்து ஏக்கர்"
    assert reconcile_lead("IIL. மகளிர்", "III.  மகளி") == "III. மகளிர்"
    # A Tamil OCR token is never replaced by the layer's letters (they may be glyph junk).
    assert reconcile_lead("வ. எண்", "P. எà") == "வ. எண்"


def test_reconcile_combines_both() -> None:
    text, mism = reconcile("உ ரூ.25 இலட்சம்", "• Ä.2.5")
    assert (text, mism) == ("• ரூ.2.5 இலட்சம்", 0)


# --------------------------------------------------------------------------- OCR digit misreads
# Real line pairs from the Tamil Policy Notes (OCR line, text-layer line at the same position):
# Tesseract's tam model reads "1" as "4" on TAU-Marutham pages; the layer's ASCII digits are right.
DIGIT_CASES = [
    pytest.param(
        "மாதந்தோறும் ரூ.4,000 நிதியுதவி வழங்கப்படுகிறது.",
        "மோைந்பைோறும் ரூ.1,000 நிதி°ைவி வழங்கப்ெடுகிறது. ",
        "ரூ.1,000",
        [("4,000", "1,000")],
        0,
        id="swwe-ta-p25",
    ),
    pytest.param(
        "தகுதிக்கேற்ப மாதம் ரூ.600/- முதல் ரூ.4,000/- வரை",
        "தகுதிக்வகற்ப மாதம் ரூ.600/- முதல் ரூ.1,000/- வறை ",
        "ரூ.600/- முதல் ரூ.1,000/-",
        [("4,000", "1,000")],
        0,
        id="wdap-ta-p77",
    ),
    pytest.param(
        "பெற்றோரது ஆண்டு வருமான வரம்பு ரூ.4.00 இலட்சம்",
        "கபற்டைோைது ஆண்டு வருமோன வைம்பு ரூ.1.00 இலட்ெம் ",
        "ரூ.1.00 இலட்சம்",
        [("4.00", "1.00")],
        0,
        id="bcmbc-ta-p14",
    ),
    pytest.param(
        "பங்குத் தொகை தலா ரூ4500,- உடன், மாநில அரசின்",
        "பங்குத் கதொறை தலொ ரூ.1,500/- உடன், மொநில அைசின் ",
        "ரூ1,500,-",
        [("4500", "1,500")],
        0,
        id="fisheries-ta-p27",
    ),
    pytest.param(
        "ரூ.42,000/7- மகாத்மா காந்தி தேசிய ஊரக வேலை",
        "ரூ.12,000/- மகொத்மொ கொந்தி நதசிய ஊரக நவணல ",
        "ரூ.12,000/",
        [("42,000", "12,000")],
        1,  # OCR's stray "7" in "/7-" (for "/-") stays an unconfirmed number
        id="rd-ta-p295-12000",
    ),
    pytest.param(
        "ஒவ்வொரு விட்டிற்கும் ரூ.20 இலட்சம்",
        "ரூ.1.20 ",
        "ரூ.1.20 இலட்சம்",
        [("20", "1.20")],
        0,
        id="rd-ta-p295-1.20-lakh",
    ),
    pytest.param(
        "பயனாளிகளுக்கு ரூ.4,329 கோடி மதிப்பிலான",
        "ரூ.1,329 ",
        "ரூ.1,329 கோடி",
        [("4,329", "1,329")],
        0,
        id="hfw-ta-p24",
    ),
]


@pytest.mark.parametrize(("ocr", "layer", "expect", "fixes", "mismatches"), DIGIT_CASES)
def test_ocr_digit_misreads_take_the_layer_value(
    ocr: str, layer: str, expect: str, fixes: list[tuple[str, str]], mismatches: int
) -> None:
    res = reconcile_detail(ocr, layer)
    assert expect in res.text
    assert res.corrections == fixes
    assert res.mismatches == mismatches


def test_alignment_keeps_order_and_equal_pairs_first() -> None:
    res = reconcile_numbers_detail("ரூ.600 முதல் ரூ.4,000 வரை, 2026-27", "Ä.600 Ä.1,000 2026-27")
    assert res.text == "ரூ.600 முதல் ரூ.1,000 வரை, 2026-27"
    assert res.corrections == [("4,000", "1,000")]


def test_short_numbers_are_never_overwritten() -> None:
    # Stray single digits in the garbled layer must not replace real OCR numbers.
    res = reconcile_numbers_detail("வயது 60 மற்றும் 7 பேர்", "garbled 4 Þ 8 Ü")
    assert res.text == "வயது 60 மற்றும் 7 பேர்"
    assert res.corrections == []
    assert res.mismatches == 2


def test_distant_numbers_are_not_swapped() -> None:
    res = reconcile_numbers_detail("ரூ.5,000 வழங்கப்படும்", "Ä.12,000")
    assert res.text == "ரூ.5,000 வழங்கப்படும்"
    assert res.mismatches == 1


def test_tamil_digits_in_ocr_compare_as_ascii() -> None:
    res = reconcile_numbers_detail("கொள்கை, 202௪-ன்", "ö¡ள¨è, 2024-ý")
    assert res.text == "கொள்கை, 2024-ன்"
    assert res.corrections == []  # same value, only the digit script differs


@pytest.mark.parametrize(
    ("ocr", "layer", "ok"),
    [("4000", "1000", True), ("140000", "10000", True), ("20", "120", False), ("43", "13", False)],
)
def test_plausible_misread(ocr: str, layer: str, ok: bool) -> None:
    assert plausible_misread(ocr, layer) is ok


def test_dropped_integer_part() -> None:
    assert dropped_integer_part("20", "1.20")
    assert not dropped_integer_part("20", "120")
    assert not dropped_integer_part("21", "1.20")
