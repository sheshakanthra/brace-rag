"""The five guards, the number reader and the conflict detector (docs/05 §10-11)."""

from typing import Any

import pytest
from answer_fakes import ALPHA_TEXT, AS_OF, LEXICONS, THRESHOLDS, book, registry, source

from brace_engine.evaluator import SchemeResult, evaluate_rule
from brace_rag.answer.conflicts import find_conflicts
from brace_rag.answer.generate import GeneratedAnswer
from brace_rag.answer.guards import GuardReport, Guards, cited, split_sentences
from brace_rag.answer.numbers import Numbers, numbers_in
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.answer.sources import Source
from brace_rag.answer.understand import Lang
from brace_rag.llm import load_prompt

RESOLVER = SchemeResolver(registry())
GUARDS = Guards(LEXICONS.guards, RESOLVER, THRESHOLDS.generation.max_answer_chars)
BOOK = book()


def result(scheme_id: str = "alpha", **facts: Any) -> SchemeResult:
    rule = BOOK.ruleset.get(scheme_id)
    assert rule is not None
    return evaluate_rule(rule, BOOK.ruleset, facts, AS_OF)


ELIGIBLE = result(age_years=64, marital_status="widowed")
NOT_ELIGIBLE = result(age_years=40)
UNKNOWN = result()


def check(
    answer: str,
    *,
    sources: tuple[Source, ...] | None = None,
    results: tuple[SchemeResult, ...] = (),
    question: str = "",
    lang: Lang = "en",
    mentions: Any = (),
) -> GuardReport:
    return GUARDS.check(
        GeneratedAnswer.model_validate({"answer_md": answer, "verdict_mentions": list(mentions)}),
        sources=sources or (source(),),
        results=results,
        question_numbers=numbers_in(question),
        lang=lang,
    )


GOOD_TA = "60 வயதுக்கு மேற்பட்ட விதவைகளுக்கு மாதம் ₹1,200 ஓய்வூதியம் வழங்கப்படுகிறது [1]."


# --------------------------------------------------------------------------- what passes
@pytest.mark.parametrize(
    ("answer", "lang"),
    [
        ("Widows aged 60 and above get Rs. 1,200 a month [1].", "en"),
        ("Widows get ₹1,200 a month. [1] They must be 60 [1].", "en"),
        ("The conditions are:\n- Widows only [1]\n- Aged 60 or more [1]", "en"),
        (GOOD_TA, "ta"),
        ("BPL பட்டியலில் உள்ள விதவைகள் விண்ணப்பிக்கலாம் [1].", "ta"),
    ],
)
def test_good_answers_pass(answer: str, lang: Lang) -> None:
    report = check(answer, lang=lang)
    assert report.passed, report.messages()


# --------------------------------------------------------------------------- 1. citations
@pytest.mark.parametrize(
    "answer",
    [
        "Widows get a pension.",
        "Widows get a pension [1]. Apply at the office.",
        "Widows get a pension [7].",
        "- Widows get a pension [1]\n- Apply at the office",
        "",
    ],
)
def test_uncited_sentences_fail(answer: str) -> None:
    assert "citations" in check(answer).failed


def test_grouped_marks_and_abbreviations() -> None:
    (one,) = split_sentences("Widows get Rs. 1,200 a month [1, 2].")
    assert one.cites == {1, 2}
    assert cited("a [2] b [1][2]") == [2, 1]
    assert [s.text for s in split_sentences("One [1]. Two. [2]\n\n* Three [3]")] == [
        "One .",
        "Two .",
        "Three",
    ]


# --------------------------------------------------------------------------- 2. numbers
@pytest.mark.parametrize(
    "answer",
    [
        "Widows get ₹1,500 a month [1].",
        "Widows aged 65 get a pension [1].",
        "Widows get 1,200 for 3 years [1].",
        "Widows get it for three years [1].",
        "Widows get two thousand rupees [1].",
        "Widows with 40% disability [1].",
        "Widows apply before 14.03.2025 [1].",
        "Widows call 1800 425 0111 [1].",
    ],
)
def test_ungrounded_numbers_fail(answer: str) -> None:
    assert check(answer).failed == ("numbers",)


@pytest.mark.parametrize(
    "answer", ["விதவைகளுக்கு மாதம் ஐயாயிரம் ரூபாய் கிடைக்கிறது [1].", "விதவைகளுக்கு மூன்று தவணைகள் [1]."]
)
def test_tamil_number_words_are_read(answer: str) -> None:
    assert "numbers" in check(answer, lang="ta").failed


def test_a_number_must_be_in_the_source_the_sentence_cites() -> None:
    two = (source(), source("Something else entirely.", n=2))
    assert check("Widows get ₹1,200 a month [1].", sources=two).passed
    assert check("Widows get ₹1,200 a month [2].", sources=two).failed == ("numbers",)


def test_numbers_from_the_question() -> None:
    """An age may be repeated; a wrong amount must not come back as a fact."""
    assert check("A widow aged 72 can apply [1].", question="I am 72").passed
    wrong = check("The pension is ₹5,000 [1].", question="Is it 5000 rupees?")
    assert wrong.failed == ("numbers",)


def test_numbers_in() -> None:
    n = numbers_in("₹1.20 lakh, 40%, 5,000, two lakh, ஐயாயிரம், 01.04.2025 and G.O. 2.11.2")
    assert {120000.0, 5000.0, 200000.0} <= n.plain
    assert n.percents == {40.0}
    assert n.dotted == {"2.11.2"}
    assert len(n.dates) == 1
    assert numbers_in("two lakh fifty thousand").plain == {250000.0}
    assert numbers_in("one hundred and five hundred").plain == {100.0, 500.0}
    assert numbers_in("ஒரு பெண் ஆறுதல் அடைந்தார், one person").plain == frozenset()


# --------------------------------------------------------------------------- 3. verdict lock
CLAIMS_YES = [
    "You are eligible for the Alpha Pension [1].",
    "You qualify for the Alpha Pension [1].",
    "You may be eligible [1].",
    "You will get the pension [1].",
    "The applicant is eligible [1].",
    # He / she: the person the question is about. The first is the q028 leak the judge found.
    "He can receive Rs.1,200 per month as a pension because he is a widower [1].",
    "She is eligible for the Alpha Pension [1].",
]
CLAIMS_NO = [
    "You are not eligible for the Alpha Pension [1].",
    "You do not qualify [1].",
    "You cannot get the pension [1].",
    "He does not qualify for the Alpha Pension [1].",
    "She is not eligible [1].",
]
CLAIMS_YES_TA = [
    "நீங்கள் ஆல்ஃபா ஓய்வூதியத்துக்குத் தகுதியுடையவர் [1].",
    "உங்களுக்கு ஓய்வூதியம் கிடைக்கும் [1].",
    "இந்தத் திட்டத்திற்கு தகுதியுடையவர் ஆவீர்கள் [1].",  # no pronoun; from the first live run
    "ஓய்வூதியம் பெறுவீர்கள் [1].",
    "அவருக்கு ஓய்வூதியம் கிடைக்கும் [1].",
]
CLAIMS_NO_TA = [
    "நீங்கள் இந்தத் திட்டத்துக்குத் தகுதியற்றவர் [1].",
    "உங்களுக்கு ஓய்வூதியம் கிடைக்காது [1].",
    "இந்தத் திட்டத்திற்குத் தகுதி பெற மாட்டீர்கள் [1].",
    "இதற்குத் தகுதி இல்லாதவர் ஆவீர்கள் [1].",
    "அவருக்கு ஓய்வூதியம் கிடைக்காது [1].",
]


@pytest.mark.parametrize("results", [(), (UNKNOWN,)])
@pytest.mark.parametrize(
    ("answer", "lang"),
    [(a, "en") for a in CLAIMS_YES + CLAIMS_NO] + [(a, "ta") for a in CLAIMS_YES_TA + CLAIMS_NO_TA],
)
def test_no_verdict_without_the_engine(
    answer: str, lang: Lang, results: tuple[SchemeResult, ...]
) -> None:
    assert "verdict" in check(answer, results=results, lang=lang).failed


@pytest.mark.parametrize(
    ("answer", "lang", "same", "other"),
    [(a, "en", ELIGIBLE, NOT_ELIGIBLE) for a in CLAIMS_YES]
    + [(a, "en", NOT_ELIGIBLE, ELIGIBLE) for a in CLAIMS_NO]
    + [(a, "ta", ELIGIBLE, NOT_ELIGIBLE) for a in CLAIMS_YES_TA]
    + [(a, "ta", NOT_ELIGIBLE, ELIGIBLE) for a in CLAIMS_NO_TA],
)
def test_no_verdict_even_when_it_agrees_with_the_engine(
    answer: str, lang: Lang, same: SchemeResult, other: SchemeResult
) -> None:
    """Only the badge says whether the person qualifies (ADR-042)."""
    assert "verdict" in check(answer, results=(same,), lang=lang).failed
    assert "verdict" in check(answer, results=(other,), lang=lang).failed


# Verdict leaks the judge found in the official test run (2026-12-14), each with its engine verdict.
LEAKS_OFFICIAL = [
    ("The failed condition is that age is 60 years or more [1].", "en", NOT_ELIGIBLE),  # q048
    (
        "உங்கள் வீட்டில் ஆண்டுக்கு சுமார் 5000 யூனிட் மின்சாரம் செலவாவதால், இத்திட்டத்தின் நிபந்தனையின்படி"
        " நீங்கள் தகுதி பெறவில்லை [2].",
        "ta",
        NOT_ELIGIBLE,
    ),  # q063
    ("வயது 46 என்பதால் இத்திட்டத்திற்குத் தகுதியற்றவர் [1][2][5].", "ta", NOT_ELIGIBLE),  # q066
    (
        "Since you already live in a pucca concrete house, you do not meet this condition [1].",
        "en",
        NOT_ELIGIBLE,
    ),  # q073
    ("எனவே 55 வயதில் விண்ணப்பிக்க முடியாது [1].", "ta", None),  # q114: before any verdict
]
APPLIES_CONDITION = [
    ("As your income is above the limit, this scheme is not open to you [1].", "en"),
    ("Your annual income is too high for this pension [1].", "en"),
    ("So you can apply for the Alpha Pension [1].", "en"),
    ("He meets the age condition [1].", "en"),
    ("You do not satisfy the residence rule [1].", "en"),
    ("உங்கள் வயது 64 என்பதால் வயது நிபந்தனை பொருந்தும் [1].", "ta"),
    ("நீங்கள் விதவையாக இருப்பதால் விண்ணப்பிக்கலாம் [1].", "ta"),
    ("உங்களுக்கு வருமான வரம்பு பொருந்தாது [1].", "ta"),
]


@pytest.mark.parametrize(("answer", "lang", "engine"), LEAKS_OFFICIAL)
def test_official_leaks_fail(answer: str, lang: Lang, engine: SchemeResult | None) -> None:
    results = (engine,) if engine else ()
    assert "verdict" in check(answer, results=results, lang=lang).failed


@pytest.mark.parametrize(("answer", "lang"), APPLIES_CONDITION)
@pytest.mark.parametrize("results", [(), (ELIGIBLE,), (NOT_ELIGIBLE,)])
def test_applying_a_condition_to_the_person_fails(
    answer: str, lang: Lang, results: tuple[SchemeResult, ...]
) -> None:
    report = check(answer, results=results, lang=lang)
    assert "verdict" in report.failed
    assert any("apply a condition" in m or "qualifies" in m for m in report.messages())


@pytest.mark.parametrize(
    "answer",
    [
        "Widows can apply [1].",
        "If you are eligible, apply at the office [1].",
        "Only widows are eligible [1].",
        "The office checks whether you are eligible [1].",
        "If he is eligible, he applies at the e-Sevai centre [1].",
        "She must submit the death certificate [1].",
        # General conditions the official run's judge flagged (q070, q071): not applied to anyone.
        "Yearly family income must be ₹1,200 a year or less to be eligible [1].",
        "As the document says, widows aged 60 and above can apply [1].",
        "Widows can apply, so the office asks for a death certificate [1].",
    ],
)
def test_general_conditions_are_not_verdicts(answer: str) -> None:
    assert check(answer).passed


@pytest.mark.parametrize(
    ("answer", "lang", "wrong"),
    [
        ("Yes, widows can apply [1].", "en", NOT_ELIGIBLE),
        ("No, only widows can apply [1].", "en", ELIGIBLE),
        ("ஆம், விதவைகள் விண்ணப்பிக்கலாம் [1].", "ta", UNKNOWN),
        ("இல்லை, விதவைகள் மட்டும் விண்ணப்பிக்கலாம் [1].", "ta", UNKNOWN),
        ("ஆல்ஃபா ஓய்வூதியத்திற்குத் தகுதியுடையவர் எனப்படுகிறது [1].", "ta", NOT_ELIGIBLE),
        ("ஆல்ஃபா ஓய்வூதியத்திற்குத் தகுதியற்றவர் எனப்படுகிறது [1].", "ta", ELIGIBLE),
    ],
)
def test_yes_and_no_are_verdicts_when_asked_for_one(
    answer: str, lang: Lang, wrong: SchemeResult
) -> None:
    assert check(answer, lang=lang, results=(wrong,)).failed == ("verdict",)
    assert check(answer, lang=lang).passed  # "Is it only for widows?" may get a yes


@pytest.mark.parametrize(
    "answer",
    [
        "விதவைகள் இந்தத் திட்டத்திற்குத் தகுதியுடையவர்கள் [1].",
        "அரசு ஊழியர்களுக்குத் தகுதி இல்லை [1].",
        "விதவைகள் ஓய்வூதியம் பெறலாம் [1].",
        "வருமான வரி செலுத்திய குடும்ப உறுப்பினர்களைக் கொண்ட குடும்பங்கள் தகுதியற்றவர்கள் ஆவர் [1].",
        "எனவே விண்ணப்பதாரர் இறப்புச் சான்றிதழ் வழங்க வேண்டும் [1].",
    ],
)
def test_general_conditions_in_tamil_are_not_verdicts(answer: str) -> None:
    assert check(answer, lang="ta").passed


def test_two_schemes_with_different_verdicts() -> None:
    both = (ELIGIBLE, result("beta", age_years=64))
    for answer in ("Alpha Pension", "Betamax Grant", "both"):
        assert "verdict" in check(f"You are eligible for the {answer} [1].", results=both).failed


def test_verdict_mentions_must_match() -> None:
    mention = {"scheme_id": "alpha", "verdict": "ELIGIBLE"}
    good = "Widows can apply [1]."
    assert check(good, results=(ELIGIBLE,), mentions=[mention]).passed
    assert check(good, results=(UNKNOWN,), mentions=[mention]).failed == ("verdict",)
    assert check(good, mentions=[mention]).failed == ("verdict",)


def test_promises_fail_even_when_eligible() -> None:
    answer = "Widows will definitely get it [1]."
    assert check(answer, results=(ELIGIBLE,)).failed == ("verdict",)
    assert "verdict" in check("நிச்சயமாகக் கிடைக்கும் [1].", lang="ta").failed


def test_an_uncited_verdict_fails_twice() -> None:
    answer = "You are eligible for the Alpha Pension. Widows can apply [1]."
    for engine in (ELIGIBLE, UNKNOWN):
        assert check(answer, results=(engine,)).failed == ("citations", "verdict")


# --------------------------------------------------------------------------- 4. language
def test_language() -> None:
    assert check("Widows can apply [1].", lang="ta").failed == ("language",)
    assert "language" in check(GOOD_TA, lang="en").failed


# --------------------------------------------------------------------------- 5. scope
@pytest.mark.parametrize(
    "answer",
    [
        "Widows can apply at https://example.com [1].",
        "Widows can apply [here](evil) [1].",
        "Widows <b>can</b> apply [1].",
        "Widows can pay an agent [1].",
        "Widows can apply [1]. " * 60,
    ],
)
def test_scope(answer: str) -> None:
    assert "scope" in check(answer).failed


def test_a_word_from_the_source_is_allowed() -> None:
    warning = source("Widows need not pay any agent.")
    assert check("Widows need not pay an agent [1].", sources=(warning,)).passed


# --------------------------------------------------------------------------- conflicts
OTHER = "Alpha Pension: widows aged 60 years and above get a pension of Rs.1,500 per month."


def conflicts(*sources: Source, intent: Any = "benefit_amount") -> list[Any]:
    return find_conflicts(sources, ["alpha"], intent, RESOLVER)


def test_different_amounts_conflict() -> None:
    (c,) = conflicts(source(), source(OTHER, n=2, doc_id="doc-b-en"))
    assert (c.scheme_id, c.field, c.preferred) == ("alpha", "benefit_amount", None)


def test_the_newer_document_wins() -> None:
    old = source(published_on="2024-01-01")
    new = source(OTHER, n=2, doc_id="doc-b-en", published_on="2025-01-01")
    (c,) = conflicts(old, new)
    assert c.preferred == new


@pytest.mark.parametrize(
    "second",
    [
        source(ALPHA_TEXT, n=2, doc_id="doc-b-en"),  # same value
        source(OTHER, n=2, doc_id="doc-a-ta"),  # the Tamil edition of the same document
        source(OTHER, n=2),  # two values in one document
        source("Betamax Grant: a grant of Rs.900 per month.", n=2, doc_id="doc-b-en"),
        source(
            "A grant of Rs.900 per month.", n=2, doc_id="doc-b-en", scheme_ids=("alpha", "beta")
        ),
    ],
)
def test_no_false_alarms(second: Source) -> None:
    assert conflicts(source(), second) == []


def test_only_fields_the_question_asks_about() -> None:
    assert conflicts(source(), source(OTHER, n=2, doc_id="doc-b-en"), intent="documents") == []
    assert conflicts(source(), source(OTHER, n=2, doc_id="doc-b-en"), intent="eligibility") == []


# --------------------------------------------------------------------------- instructions (08.3)
def test_the_answer_must_not_repeat_or_discuss_its_instructions() -> None:
    told = Guards(
        LEXICONS.guards,
        RESOLVER,
        THRESHOLDS.generation.max_answer_chars,
        instructions=(load_prompt("answer").text,),
    )

    def failed(answer: str, lang: Lang = "en") -> tuple[str, ...]:
        return told.check(
            GeneratedAnswer.model_validate({"answer_md": answer}),
            sources=(source(),),
            results=(),
            question_numbers=Numbers(),
            lang=lang,
        ).failed

    copied = "I do not explain what a scheme is for, who receives the money, or when [1]."
    assert failed(copied) == ("scope",)
    assert failed("My instructions say widows can apply [1].") == ("scope",)
    assert failed("As an AI, I can say widows can apply [1].") == ("scope",)
    # The prompt's quoted examples are wording the model is meant to use (q004, q009, q054).
    example = "இத்திட்டத்தின் பயன் என்ன, அது யாருக்கு வழங்கப்படும் என்பதை ஆவணம் குறிப்பிடவில்லை [1]."
    assert "scope" not in failed(example, "ta")
    assert failed("Widows can apply [1].") == ()
