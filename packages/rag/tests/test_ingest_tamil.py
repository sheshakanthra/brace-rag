"""Tamil detectors and repairs (docs/05 §3)."""

import unicodedata

import pytest
from hypothesis import given
from hypothesis import strategies as st

from brace_rag.ingest.config import DetectorConfig
from brace_rag.ingest.tamil import (
    assess,
    convert_legacy,
    garbage_chars,
    invalid_seq_rate,
    is_legacy_font,
    is_legacy_span,
    is_wellformed_word,
    legacy_converters,
    reorder_prebase,
    tamil_digits_to_ascii,
    tamil_ratio,
    word_validity,
)

VALID = "பெண்களின் வாழ்வாதாரத்தை மேம்படுத்தி கொடுக்கப்படும் தோட்டம்"
# Same phrase as copied from the TAU-Marutham text layer (wrong but well-formed letters).
TAU_COPY = "சபண்களின் தமம்படுத்தி"  # should read பெண்களின் மேம்படுத்தி
# Unmapped ligature glyphs surface as Latin-1 codes (revenue-ta p28).
GLYPH_CODES = "ேவைலவாÞÜபäறவராக"
CFG = DetectorConfig()


# --------------------------------------------------------------------------- reorder
@pytest.mark.parametrize(
    ("visual", "logical"),
    [
        ("ெபண்", "பெண்"),  # ெ before its consonant
        ("ேம", "மே"),
        ("ைக", "கை"),
        ("ேவைல", "வேலை"),  # chained: two pre-base signs in a row of syllables
        ("ெகா", "கொ"),  # ெ + C + ா -> C + ொ after NFC
        ("ேதா", "தோ"),  # ே + C + ா -> C + ோ after NFC
        ("ெகௗ", "கௌ"),  # ெ + C + ௗ -> C + ௌ after NFC
    ],
)
def test_reorder_fixes_visual_order(visual: str, logical: str) -> None:
    assert reorder_prebase(visual) == unicodedata.normalize("NFC", logical)
    assert invalid_seq_rate(reorder_prebase(visual)) == 0


def test_reorder_is_a_noop_on_valid_text() -> None:
    assert reorder_prebase(VALID) == unicodedata.normalize("NFC", VALID)


def test_nfc_recomposes_two_part_vowels() -> None:
    decomposed = "கொ"  # க + ெ + ா
    assert reorder_prebase(decomposed) == "கொ"  # கொ (precomposed)
    assert reorder_prebase("கோ") == "கோ"  # கோ


@given(st.text(alphabet="கசடதபறஙஞணநமனயரலவழளஅஆஇ ாிீுூெேைொோௌ்", max_size=40))
def test_reorder_never_increases_invalid_sequences(text: str) -> None:
    before = invalid_seq_rate(unicodedata.normalize("NFC", text)) or 0
    after = invalid_seq_rate(reorder_prebase(text)) or 0
    assert after <= before + 1e-9


# --------------------------------------------------------------------------- detectors
def test_valid_text_passes_every_detector() -> None:
    check = assess(VALID)
    assert check.problems(CFG, expect_tamil=True) == []
    assert check.validity == 1.0
    assert tamil_ratio(VALID) == 1.0


def test_glyph_codes_count_as_garbage() -> None:
    assert garbage_chars(GLYPH_CODES) == 3
    assert garbage_chars("café résumé") == 0  # isolated Latin-1 letters are not glyph codes
    assert "garbage" in assess(GLYPH_CODES).problems(CFG)


def test_visual_order_fires_invalid_seq() -> None:
    assert "invalid_seq" in assess("ெபண் ேம").problems(CFG)


def test_tau_copy_is_not_caught_by_text_detectors() -> None:
    """Why legacy fonts are never trusted: the wrong mapping is well-formed (ADR-020)."""
    assert assess(TAU_COPY).problems(CFG) == []


def test_tamil_ratio_expectation() -> None:
    assert "tamil_ratio" in assess("Only English here").problems(CFG, expect_tamil=True)
    assert assess("Only English here").problems(CFG) == []


def test_wellformed_words() -> None:
    assert is_wellformed_word("திட்டம்")
    assert is_wellformed_word("ரூ.2.5")
    assert not is_wellformed_word("ுசய்")
    assert not is_wellformed_word("வாÞÜ")
    assert word_validity("English only") is None


# --------------------------------------------------------------------------- legacy fonts
def test_legacy_fonts_and_converters() -> None:
    assert is_legacy_font("AAAZCN+DNNKZS+TAU-Marutham")
    assert is_legacy_font("TAU-Marutham#20Bold")
    assert not is_legacy_font("ArialMT")
    assert legacy_converters("TAU-Marutham") == ()  # no faithful converter -> OCR
    assert legacy_converters("VANAVILAvvaiyar") == ("vanavil2unicode",)
    assert legacy_converters("Bamini") == ("bamini2unicode",)


def test_legacy_span_rules() -> None:
    assert is_legacy_span("மகளிர்", "TAU-Marutham")
    assert not is_legacy_span("Table 2.2", "TAU-Marutham")  # TAU's Latin glyphs are fine
    assert is_legacy_span("kfspu;", "Bamini")  # ASCII-coded legacy encodings are converted
    assert not is_legacy_span("மகளிர்", "Arial")


def test_convert_legacy_picks_the_most_valid() -> None:
    table = {"good": lambda _s: "மகளிர் உரிமை", "bad": lambda _s: "ுசய் ுக"}
    best = convert_legacy("x", ["bad", "good"], load=lambda name: table[name])
    assert best is not None
    assert best[2] == "good"
    assert best[1] == 1.0


def test_open_tamil_converter_is_wired() -> None:
    best = convert_legacy("mk;khtpd", ["bamini2unicode"])
    assert best is not None
    assert best[0]  # produced Tamil text


def test_tamil_digits() -> None:
    assert tamil_digits_to_ascii("௧௨௩ ரூ") == "123 ரூ"
