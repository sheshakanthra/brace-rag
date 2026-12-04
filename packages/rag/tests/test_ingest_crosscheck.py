"""Tamil ↔ English page-number cross-check (Phase 03). Invented page texts, not corpus facts."""

from brace_rag.ingest.crosscheck import (
    crosscheck_doc,
    match_page,
    page_values,
    render_crosscheck,
    twin_doc_id,
)
from brace_rag.ingest.models import PageRecord


def page(doc_id: str, n: int, text: str) -> PageRecord:
    return PageRecord(
        doc_id=doc_id,
        page=n,
        lang=doc_id[-2:],
        extraction_method="text",
        quality=1.0,
        tamil_ratio=None,
        invalid_seq_rate=None,
        invalid_seq_rate_raw=None,
        text=text,
    )


def test_twin_doc_id() -> None:
    assert twin_doc_id("tn-pn-x-ta") == "tn-pn-x-en"
    assert twin_doc_id("tn-pn-x-en") is None


def test_printed_page_number_is_ignored() -> None:
    values = page_values(page("d-ta", 30, "உதவித் தொகை ரூ.2,500\n27"))
    assert [v.canonical for v in values] == ["₹2500"]


def test_match_page_needs_two_shared_values() -> None:
    en = {10: {"₹2500", "₹7000"}, 11: {"₹2500"}}
    assert match_page({"₹2500", "₹7000", "350"}, en) == (10, 2)
    assert match_page({"₹2500", "₹9999"}, en) == (None, 1)
    assert match_page({"₹2500"}, en) == (10, 1)  # a single-value page needs only one


def test_crosscheck_confirms_and_lists_the_rest() -> None:
    ta = [
        page("d-ta", 30, "தலா ரூ.2,500 மற்றும் ரூ.7,000 வழங்கப்படும்; 350 பேர்.\n27"),
        page("d-ta", 31, "ரூ.9,100 ரூ.8,200"),
    ]
    en = [
        page("d-en", 20, "Rs.2,500 and Rs.7,000 each.\n20"),
        page("d-en", 21, "350 persons benefited.\n21"),
    ]
    res = crosscheck_doc("d-ta", "d-en", ta, en)
    assert res.matched == {30: 20}
    assert res.confirmed == 3  # 350 is found on the neighbouring English page
    assert res.unconfirmed == []
    assert res.unmatched_numbers == 2


def test_currency_marker_lost_by_ocr_still_confirms() -> None:
    ta = [page("d-ta", 5, "நிவாரணம் ளூ:114.39 கோடி மற்றும் ரூ.6,000")]
    en = [page("d-en", 4, "Rs.114.39 crore relief at Rs.6,000 each")]
    res = crosscheck_doc("d-ta", "d-en", ta, en)
    assert res.confirmed == 2


def test_render_has_totals() -> None:
    ta = [page("d-ta", 30, "ரூ.4,000 ரூ.7,000 ரூ.9,000")]
    en = [page("d-en", 20, "Rs.1,000 Rs.7,000 Rs.9,000")]
    res = crosscheck_doc("d-ta", "d-en", ta, en)
    md = "\n".join(render_crosscheck([res], {"d-ta": 1}))
    assert "| **total** | 1 | 1 | 3 | 1 | 2 | 1 | 0 |" in md
    assert "`ரூ.4,000`" in md  # unconfirmed and listed for review
