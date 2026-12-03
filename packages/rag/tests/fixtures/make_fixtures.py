"""Generate ``ingest_sample.pdf``: a tiny, synthetic Policy-Note-like PDF for ingestion tests.

Run: ``uv run python packages/rag/tests/fixtures/make_fixtures.py``. The text is invented
placeholder content (no real scheme facts); Tamil handling is tested on crafted strings and
fake OCR instead, because base-14 PDF fonts carry no Tamil glyphs.

Pages: 1-3 text with a running header/footer, a bold numbered heading, bullets and (page 2) a
ruled 3x3 table; page 4 is image-only (a rendered picture of text, no text layer).
"""

from pathlib import Path

import pymupdf

OUT = Path(__file__).with_name("ingest_sample.pdf")
HEADER = "Sample Department Policy Note"


def _page(doc: pymupdf.Document, n: int) -> pymupdf.Page:
    page = doc.new_page(width=420, height=595)
    page.insert_text((60, 40), HEADER, fontsize=9, fontname="helv")
    page.insert_text((200, 570), str(20 + n), fontsize=10, fontname="helv")
    return page


def build() -> bytes:
    """Build the PDF and return its bytes (deterministic: no dates, fixed ids)."""
    doc = pymupdf.open()
    p1 = _page(doc, 1)
    p1.insert_text((60, 90), "1.1 Sample Assistance Scheme", fontsize=14, fontname="hebo")
    y = 120
    body = [
        "The sample scheme gives financial assistance to eligible families.",
        "Eligibility criteria for the scheme are listed below.",
    ]
    for line in body:
        p1.insert_text((60, y), line, fontsize=11, fontname="helv")
        y += 16
    y += 10
    for line in ["• Annual family income below Rs.1,20,000.", "• Age 18 to 60 years."]:
        p1.insert_text((70, y), line, fontsize=11, fontname="helv")
        y += 16

    p2 = _page(doc, 2)
    p2.insert_text((60, 90), "1.2 Benefits", fontsize=14, fontname="hebo")
    p2.insert_text((60, 115), "Table 1.1 shows the assistance amounts.", fontsize=11)
    x = [60.0, 150.0, 260.0, 360.0]
    ys = [130.0, 155.0, 180.0, 205.0]
    for xx in x:
        p2.draw_line((xx, ys[0]), (xx, ys[-1]), width=0.8)
    for yy in ys:
        p2.draw_line((x[0], yy), (x[-1], yy), width=0.8)
    cells = [["Item", "Amount", "Unit"], ["Grant", "5,000", "Rs."], ["Kit", "2,000", "Rs."]]
    for r, row in enumerate(cells):
        for c, text in enumerate(row):
            p2.insert_text((x[c] + 4, ys[r] + 16), text, fontsize=10)
    p2.insert_text((60, 240), "Applications are received at the taluk office.", fontsize=11)

    p3 = _page(doc, 3)
    p3.insert_text((60, 90), "1.3 How to apply", fontsize=14, fontname="hebo")
    p3.insert_text((60, 115), "Apply online or at the e-Sevai centre with documents.", fontsize=11)

    # Page 4: image-only. Render a text page to a pixmap and place it as a picture.
    scratch = pymupdf.open()
    sp = scratch.new_page(width=420, height=200)
    sp.insert_text((40, 80), "Scanned annexure page", fontsize=16)
    pix = sp.get_pixmap(dpi=150)
    p4 = doc.new_page(width=420, height=595)
    p4.insert_image(pymupdf.Rect(0, 100, 420, 300), pixmap=pix)

    doc.set_metadata({})
    return doc.tobytes(garbage=4, deflate=True, no_new_id=True)


if __name__ == "__main__":
    OUT.write_bytes(build())
