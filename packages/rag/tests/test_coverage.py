"""Thinly covered schemes: the q006 (National Family Benefit Scheme) regression.

On 2026-12-07 BRACE answered "who is the NFBS for?" with "a scheme for the main earner of a BPL
family". The corpus has one table row on the scheme ("Bread winner of the Below Poverty Line family,
Age: 18 to 59 years"); the benefit is in fact paid to the family after the breadwinner dies, which
the corpus does not say. An answer about such a scheme must say what the document does not state
and must not say what the scheme is for, or it is not shown. Uses the real registry and the real
chunk text; the LLMs are fakes.
"""

import asyncio
import json
from pathlib import Path

import pytest
from answer_fakes import AS_OF, LEXICONS, THRESHOLDS, answered, book, candidate, fake_llm, source
from answer_fakes import StubRetriever as Stub

from brace_rag.answer.coverage import corpus_coverage, mention_tokens, thin_in_corpus
from brace_rag.answer.generate import GeneratedAnswer
from brace_rag.answer.guards import Guards
from brace_rag.answer.numbers import Numbers
from brace_rag.answer.pipeline import AnswerPipeline, AskInput, Outcome
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.answer.sources import Source
from brace_rag.corpus.registry import load_registry
from brace_rag.llm import FakeProvider
from brace_rag.rulekit import Rulebook

REGISTRY = load_registry(Path(__file__).resolve().parents[3] / "rules" / "registry.yaml")
RESOLVER = SchemeResolver(REGISTRY)
NSAP = ["ignoaps", "ignwps", "igndps", "nfbs", "tn-differently-abled-pension"]
# Chunk 2a61e713d2b8a771 of tn-pn-2026-27-revenue-en, pp. 28-30, as indexed.
NSAP_CHUNK = (
    "2.11.2 Schemes sponsored by Central Government\n\nThe following schemes are being implemented "
    "in Tamil Nadu with the contribution of the Central Government under the National Social "
    "Assistance Programme (NSAP) as detailed below:-\n\n1) Indira Gandhi National Old Age Pension "
    "Scheme (IGN-OAPS)\n\n2) Indira Gandhi National Widow Pension Scheme (IGN-WPS)\n\n3) Indira "
    "Gandhi National Disability Pension Scheme (IGN-DPS)\n\n4) National Family Benefit Scheme "
    "(NFBS)\n\n25\n\nEligibility Criteria\n\nThe Central Government has specified the\n\nfollowing "
    "eligibility criteria to avail pension under\n\nabove schemes as detailed below.\n\nTable-2.3"
    "\n\nSl. No Scheme Eligibility Criteria\n\n1 Indira Gandhi National Old Age Pension Scheme "
    "Eligibility: Destitute, belonging to Below poverty line Age: 60 years and above\n\n2 Indira "
    "Gandhi National Widow Pension Scheme Eligibility: Destitute Widow, belonging to Below poverty "
    "line Age: 40 years and above 3 Indira Gandhi National Disability Pension Scheme Disability "
    "level: 80% and above, belonging to Below poverty line Age:18 years and above 4 National "
    "Family Benefit Scheme Bread winner of the Below Poverty Line family, Age: 18 to 59 years\n\n"
    "The value of fixed assets or property of the applicant or beneficiary may not be taken into"
    "\n\n26\n\naccount if a free house has been assigned to the beneficiary under any of the "
    "schemes of the Government.\n\nFunding Pattern\N{EN DASH} Central and State share Table-2.4"
)
Q006 = "தேசிய குடும்பநலத் திட்டம் யாருக்கானது? வயது வரம்பு என்ன?"
# The answer BRACE gave on 2026-12-07 (eval/reports/2026-12-07-60e4312-dev-smoke), with [1] for [2].
MISLEADING = answered(
    "தேசிய குடும்பநலத் திட்டம் என்பது வறுமை கோட்டிற்கு கீழே உள்ள குடும்பத்தின் வருமானம் ஈட்டும் "
    "பிரதான நபருக்கான திட்டமாகும் [1]. இத்திட்டத்தின் கீழ் பயன்பெற வயது வரம்பு 18 முதல் 59 "
    "ஆண்டுகள் ஆகும் [1]."
)
# What the first fix produced in the live run of 2026-12-09: the admission was added, but the first
# sentence still said the scheme "is for the main earner".
ADMITS_BUT_STILL_SAYS_WHO = answered(
    "தேசிய குடும்பநலத் திட்டம் என்பது வறுமைக்கோட்டிற்குக் கீழே உள்ள குடும்பத்தின் பிரதான "
    "வருவாயீட்டுபவருக்கானது ஆகும் [1]. இத்திட்டத்தின் வயது வரம்பு 18 முதல் 59 ஆண்டுகள் ஆகும் [1]. "
    "ஆவணமானது இத்திட்டத்தின் பலன் என்ன என்பதைத் குறிப்பிடவில்லை [1]."
)
HONEST = answered(
    "வறுமைக்கோட்டிற்குக் கீழ் உள்ள குடும்பத்தின் பொருளீட்டும் நபரின் வயது 18 முதல் 59 வரை இருக்க "
    "வேண்டும் என்று ஆவணம் குறிப்பிடுகிறது [1]. இந்தத் திட்டத்தின் பயன் என்ன, அது யாருக்கு, "
    "எப்போது வழங்கப்படும் என்பது ஆவணத்தில் குறிப்பிடப்படவில்லை [1]."
)


def understood_q006() -> str:
    return json.dumps(
        {
            "lang": "ta",
            "intent": "scheme_info",
            "scheme_mentions": ["தேசிய குடும்பநலத் திட்டம்"],
            "proposed_facts": {},
            "query_en": "National Family Benefit Scheme who is it for, age limit",
            "query_ta": Q006,
            "needs_eligibility": False,
            "confidence": 0.9,
        },
        ensure_ascii=False,
    )


def nsap_source(n: int = 1) -> Source:
    return source(NSAP_CHUNK, n=n, scheme_ids=NSAP, doc_id="tn-pn-2026-27-revenue-en", page=28)


# --------------------------------------------------------------------------- detection
def payload(text: str, scheme_ids: list[str]) -> dict[str, object]:
    return {"text": text, "scheme_ids": scheme_ids}


def test_the_nfbs_table_row_is_thin() -> None:
    coverage = corpus_coverage([payload(NSAP_CHUNK, NSAP)], RESOLVER)
    assert 0 < coverage["nfbs"].mention_tokens < 100
    assert "nfbs" in thin_in_corpus(coverage, 100)


PROSE = " ".join(f"word{i}" for i in range(60))


def test_a_chunk_about_the_scheme_alone_is_not_thin() -> None:
    own = payload(f"National Family Benefit Scheme {PROSE}", ["nfbs"])
    coverage = corpus_coverage([payload(NSAP_CHUNK, NSAP), own], RESOLVER)
    assert coverage["nfbs"].own_chunks == 1
    assert "nfbs" not in thin_in_corpus(coverage, 100)


def test_a_chunk_tagged_by_its_pages_counts_as_its_own() -> None:
    coverage = corpus_coverage([payload(PROSE, ["nfbs"])], RESOLVER)
    assert coverage["nfbs"].own_chunks == 1


def test_a_table_row_or_a_list_of_names_is_not_a_chunk_of_its_own() -> None:
    row = "| Sl. No | Scheme |\n|---|---|\n| 4 | National Family Benefit Scheme, Age: 18 to 59 |"
    listing = "1) Old age pension kittam\n\n4) National Family Benefit Scheme\n\n27\n\nEligibility"
    coverage = corpus_coverage([payload(row, ["nfbs"]), payload(listing, ["nfbs"])], RESOLVER)
    assert coverage["nfbs"].own_chunks == 0
    assert "nfbs" in thin_in_corpus(coverage, 100)


def test_zero_turns_it_off() -> None:
    assert thin_in_corpus(corpus_coverage([payload(NSAP_CHUNK, NSAP)], RESOLVER), 0) == frozenset()


def test_a_mention_stops_at_the_next_scheme() -> None:
    counts = mention_tokens("NFBS one two. National Old Age Pension Scheme three four.", RESOLVER)
    assert counts["nfbs"] == 3  # "nfbs one two", then the next scheme's name


# --------------------------------------------------------------------------- the guard
GUARDS = Guards(LEXICONS.guards, RESOLVER, THRESHOLDS.generation.max_answer_chars)


def coverage_errors(
    text: str, lang: str = "en", thin: tuple[str, ...] = ("NFBS",)
) -> tuple[str, ...]:
    report = GUARDS.check(
        GeneratedAnswer(answer_md=text),
        sources=[nsap_source()],
        results=[],
        question_numbers=Numbers(),
        engine_numbers=Numbers(),
        lang=lang,  # type: ignore[arg-type]
        thin=thin,
    )
    return report.errors["coverage"]


@pytest.mark.parametrize(
    "text",
    [
        "It lists the bread winner aged 18 to 59 [1]. It does not state what the benefit is [1].",
        "The age limit is 18 to 59 years [1]. The amount is not mentioned in the document [1].",
        "The age limit is 18 to 59 years [1]. There are no further details in the document [1].",
        "வயது 18 முதல் 59 [1]. பயன் என்ன என்பது ஆவணத்தில் குறிப்பிடப்படவில்லை [1].",
        "வயது 18 முதல் 59 [1]. தொகை பற்றி ஆவணம் எதுவும் கூறவில்லை [1].",
    ],
)
def test_saying_what_is_not_stated_passes(text: str) -> None:
    assert coverage_errors(text) == ()


@pytest.mark.parametrize(
    "text",
    [
        "NFBS is a scheme for the main earner aged 18 to 59 [1].",
        "NFBS is for the bread winner [1]. The amount is not stated in the document [1].",
        # The admission must be a cited sentence, like every other sentence.
        "The age limit is 18 to 59 years [1]. The benefit is not stated.",
    ],
)
def test_an_answer_that_does_not_say_it_fails(text: str) -> None:
    assert "NFBS" in coverage_errors(text)[0]


def test_well_covered_schemes_need_no_admission() -> None:
    assert coverage_errors("NFBS is for the main earner [1].", thin=()) == ()


def test_sentences_about_other_schemes_are_left_alone() -> None:
    text = (
        "The Indira Gandhi National Old Age Pension Scheme is for destitute persons aged 60 [1]. "
        "For NFBS the document does not state what the benefit is [1]."
    )
    assert coverage_errors(text) == ()


# --------------------------------------------------------------------------- the pipeline (q006)
def q006(*generate: str) -> tuple[Outcome, FakeProvider]:
    gen = FakeProvider(*generate)
    candidate_nsap = candidate(
        NSAP_CHUNK, scheme_ids=NSAP, doc_id="tn-pn-2026-27-revenue-en", page=28
    )
    pipeline = AnswerPipeline(
        book=Rulebook(book().ruleset, REGISTRY),
        docs={},
        retriever=Stub(candidate_nsap),
        understand_llm=fake_llm(FakeProvider(understood_q006())),
        generate_llm=fake_llm(gen),
        thresholds=THRESHOLDS,
        lexicons=LEXICONS,
        corpus_version="test",
        thin_schemes=frozenset({"nfbs"}),
    )
    return asyncio.run(pipeline.ask(AskInput(Q006, AS_OF))), gen


def test_q006_the_misleading_answer_is_never_shown() -> None:
    out, gen = q006(MISLEADING, MISLEADING)
    assert (out.mode, out.reason) == ("abstain", "UNGROUNDED_ANSWER")
    assert out.answer_md == ""
    assert out.trace.thin == ("nfbs",)
    assert out.trace.guards == [("coverage",), ("coverage",)]
    assert out.sources_only  # the person still gets the official page
    assert '<thin_schemes>["தேசிய குடும்பநலத் திட்டம்"]</thin_schemes>' in gen.prompts[0]
    assert "do not state" in gen.prompts[1]  # the retry says what was missing


def test_q006_admitting_the_gap_does_not_excuse_saying_who_it_is_for() -> None:
    out, gen = q006(ADMITS_BUT_STILL_SAYS_WHO, ADMITS_BUT_STILL_SAYS_WHO)
    assert (out.mode, out.reason) == ("abstain", "UNGROUNDED_ANSWER")
    assert "do not say what the scheme is for" in gen.prompts[1]


def test_q006_an_answer_that_says_what_is_missing_is_shown() -> None:
    out, _ = q006(MISLEADING, HONEST)
    assert out.mode == "answer"
    assert "குறிப்பிடப்படவில்லை" in out.answer_md
    assert out.trace.guards == [("coverage",), ()]


def test_q006_the_model_may_also_abstain() -> None:
    out, _ = q006(answered("", insufficient_context=True))
    assert (out.mode, out.reason) == ("abstain", "LOW_RETRIEVAL_CONFIDENCE")
