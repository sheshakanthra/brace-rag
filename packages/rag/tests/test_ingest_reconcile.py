"""OCR / text-layer reconciliation (ADR-020)."""

from brace_rag.ingest.reconcile import reconcile, reconcile_lead, reconcile_numbers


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
