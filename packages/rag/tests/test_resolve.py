"""Scheme resolver: TA / EN / Tanglish spelling variants (docs/05 §7, PHASE-03 task 03.5).

Fixture schemes use invented names; one test reads the real registry for its own aliases.
"""

from pathlib import Path
from typing import Any

import pytest

from brace_rag.answer.resolve import SchemeResolver, fold_latin, normalize
from brace_rag.corpus.registry import SchemeRegistry, load_registry

REPO = Path(__file__).resolve().parents[3]


def _scheme(sid: str, en: str, ta: str | None, aliases: dict[str, list[str]]) -> dict[str, Any]:
    return {
        "scheme_id": sid,
        "names": {"en": en, "ta": ta},
        "aliases": {"en": [], "ta": [], "tanglish": [], **aliases},
        "level": "state",
        "department": {"en": "Sample Department", "ta": None},
        "categories": ["pension"],
        "beneficiary_tags": ["elderly"],
        "doc_ids": ["doc-a-en"],
        "scheme_status": "active",
    }


REGISTRY = SchemeRegistry.model_validate(
    {
        "version": 1,
        "schemes": [
            _scheme(
                "nila-girls",
                "Nilavu Penn Higher Education Scheme",
                "நிலவுப்பெண் திட்டம்",
                {"en": ["Nilavu Penn"], "tanglish": ["nilavu penn"]},
            ),
            _scheme("vaan-pension", "Vaanam Widow Pension Scheme", None, {"en": ["VANWPS"]}),
            _scheme("kadal-widow", "Kadal Destitute Widow Pension Scheme", None, {}),
            _scheme(
                "thaai-maternity",
                "Dr. Thaaimozhi Reddy Maternity Benefit Scheme",
                None,
                {"tanglish": ["thaaimozhi reddy magapperu udhavi"]},
            ),
        ],
    }
)


@pytest.fixture(scope="module")
def resolver() -> SchemeResolver:
    return SchemeResolver(REGISTRY)


def test_fold_latin_merges_tamil_sound_variants() -> None:
    assert fold_latin("pudhumai") == fold_latin("puthumai") == fold_latin("pudumai")
    assert fold_latin("penn") == fold_latin("pen")
    assert fold_latin("thamizh") == fold_latin("tamil")
    assert fold_latin("தமிழ்") == "தமிழ்"


def test_normalize_drops_joiners_and_punctuation() -> None:
    assert normalize("Nilavu-Penn‌!") == "nilavu pen"


@pytest.mark.parametrize(
    "question",
    [
        "Nilavu Penn scheme eligibility",
        "nilavu pen la evlo panam",
        "neelavu penn apply",
        "நிலவுப் பெண் திட்டம் யாருக்கு?",
        "நிலவுப்பெண் திட்டத்தின் தகுதி",
    ],
)
def test_spelling_variants_resolve(resolver: SchemeResolver, question: str) -> None:
    hits = resolver.resolve(question)
    assert hits
    assert hits[0].scheme_id == "nila-girls"
    assert hits[0].confidence >= 0.85


def test_exact_beats_spacing_beats_fuzzy(resolver: SchemeResolver) -> None:
    exact = resolver.resolve("nilavu penn")[0].confidence
    spaced = resolver.resolve("நிலவுப் பெண்")[0].confidence
    fuzzy = resolver.resolve("nilavi penn")[0].confidence
    assert exact == 1.0
    assert exact > spaced > fuzzy


def test_short_alias_matches_only_exactly(resolver: SchemeResolver) -> None:
    assert resolver.resolve("VANWPS amount")[0].scheme_id == "vaan-pension"
    assert resolver.resolve("vanwp amount") == []


def test_partial_names_resolve_by_word_coverage(resolver: SchemeResolver) -> None:
    hits = resolver.resolve("thaimozhi reddy maternity")
    assert hits[0].scheme_id == "thaai-maternity"
    assert hits[0].confidence < 0.95


def test_near_ties_are_both_kept(resolver: SchemeResolver) -> None:
    ids, conf = resolver.confident_ids("widow pension scheme details", 0.8)
    assert set(ids) == {"vaan-pension", "kadal-widow"}
    assert conf >= 0.8


@pytest.mark.parametrize(
    "question", ["pension", "how do I renew my passport", "", "!!!", "scholarship"]
)
def test_generic_or_unrelated_questions_resolve_nothing(
    resolver: SchemeResolver, question: str
) -> None:
    assert resolver.resolve(question) == []
    assert resolver.confident_ids(question, 0.9) == ([], 0.0)


def test_low_confidence_gives_no_filter(resolver: SchemeResolver) -> None:
    ids, conf = resolver.confident_ids("thaimozhi reddy maternity", 0.99)
    assert ids == []
    assert 0 < conf < 0.99


def test_real_registry_aliases_resolve() -> None:
    """Every scheme's English name, Tamil name and Tanglish aliases resolve to that scheme."""
    reg = load_registry(REPO / "rules" / "registry.yaml")
    res = SchemeResolver(reg)
    for s in reg.schemes:
        for text in [s.names.en, *([s.names.ta] if s.names.ta else []), *s.aliases.tanglish]:
            ids = [m.scheme_id for m in res.resolve(text)]
            assert s.scheme_id in ids, (s.scheme_id, text, ids)


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        ("Indira Gandhi national disability pension", ["igndps"]),  # not the state scheme inside it
        ("the central (Indira Gandhi) disability pension", ["igndps"]),
        ("is there a disability pension", ["tn-differently-abled-pension"]),
        ("How do I claim the fishermen benefit during the fishing ban?", ["fishing-ban-relief"]),
        ("meenavarukku ban relief la central share undaa?", ["fishing-ban-relief"]),
        ("Can I get Muthulakshmi Reti maternity assistance?", ["maternity-benefit-mrmbs"]),
        ("pudhumai penn and tamil pudhalvan", ["pudhumai-penn", "tamil-pudhalvan"]),
        ("widow pension", []),  # close to two names, but neither of them
        ("weather today", []),
    ],
)
def test_exact_ids(text: str, ids: list[str]) -> None:
    registry = load_registry(REPO / "rules" / "registry.yaml")
    assert SchemeResolver(registry).exact_ids(text) == ids
