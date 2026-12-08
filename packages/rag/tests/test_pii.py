"""PII scrubber: identifiers go, amounts and ages stay (Tamil and English)."""

import pytest

from brace_rag.pii import scrub


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("My Aadhaar is 1234 5678 9012.", "My Aadhaar is [AADHAAR]."),
        ("aadhaar 1234-5678-9012", "aadhaar [AADHAAR]"),
        ("என் ஆதார் எண் 123456789012 ஆகும்", "என் ஆதார் எண் [AADHAAR] ஆகும்"),
        ("ஆதார் ௧௨௩௪ ௫௬௭௮ ௯௦௧௨", "ஆதார் [AADHAAR]"),
        ("call 9876543210", "call [PHONE]"),
        ("call +91 98765 43210 now", "call [PHONE] now"),
        ("call 098765-43210", "call [PHONE]"),
        ("987 654 3210", "[PHONE]"),
        ("office hours 9876543210", "office hours [PHONE]"),
        ("எனது தொலைபேசி எண் 9876543210.", "எனது தொலைபேசி எண் [PHONE]."),
        ("en number 9876543210 ku call pannunga", "en number [PHONE] ku call pannunga"),
        ("mail me at a.b+c@example.co.in please", "mail me at [EMAIL] please"),
        ("PAN ABCDE1234F", "PAN [PAN]"),
        ("pan abcde1234f, ok", "pan [PAN], ok"),
        ("account 123456789", "account [NUMBER]"),
        ("வங்கிக் கணக்கு 12345678901234", "வங்கிக் கணக்கு [NUMBER]"),
        ("card 4111 1111 1111 1111", "card [NUMBER]"),
    ],
)
def test_identifiers_are_replaced(text: str, want: str) -> None:
    assert scrub(text) == want
    assert scrub(scrub(text)) == want


@pytest.mark.parametrize(
    "text",
    [
        "My income is 40000 a year",
        "income ₹1,20,000 per year",
        "Rs. 72000 and Rs.1200",
        "₹7200000000",
        "Rs 987654321",
        "987654321 rupees",
        "ஆண்டு வருமானம் 1,20,000 ரூபாய்",
        "ரூ. 9876543210",
        "மாதம் ரூ.1,200 கிடைக்கும்",
        "enakku 62 vayasu, varumaanam 40 aayiram",
        "I am 62 years old, born 15.08.1964, 60% disability",
        "6 முதல் 12ஆம் வகுப்பு வரை 2026-27",
        "toll free 1800 425 1111",
    ],
)
def test_amounts_ages_and_dates_stay(text: str) -> None:
    assert scrub(text) == text
