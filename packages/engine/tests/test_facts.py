"""Facts registry models (docs/04-ELIGIBILITY-ENGINE.md §2)."""

from typing import Any

import pytest
from pydantic import ValidationError

from brace_engine.facts import FactsRegistry, parse_facts

ASK = {"en": "Q?", "ta": "கே?"}
USE = {"scheme_id": "scheme-a", "doc_id": "doc-a-en", "page": 3}


def fact(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "type": "boolean",
        "label": {"en": "L", "ta": "பெ"},
        "ask": ASK,
        "why": {"en": "W", "ta": "ஏ"},
        "sensitivity": "low",
        "used_by": [USE],
    }
    base.update(over)
    return base


def registry(**facts: dict[str, Any]) -> dict[str, Any]:
    return {"version": 1, "facts": facts or {"is_x": fact()}}


def enum_fact(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "type": "enum",
        "values": ["a", "b"],
        "labels": {"a": {"en": "A", "ta": "அ"}, "b": {"en": "B", "ta": "ஆ"}},
    }
    return fact(**{**base, **over})


def test_valid_registry_parses() -> None:
    reg = parse_facts(
        registry(
            age_years=fact(type="integer", min=0, max=120, unit="years"),
            gender=enum_fact(),
            income=fact(type="money_inr", period="annual", min=0),
            assets=fact(type="money_inr", period="point_in_time"),
            tags=enum_fact(type="enum_set"),
            dob=fact(type="date", used_by=[]),
            age_from_dob=fact(type="integer", derive_from="dob"),
        )
    )
    assert set(reg.facts) == {
        "age_years",
        "gender",
        "income",
        "assets",
        "tags",
        "dob",
        "age_from_dob",
    }
    assert reg.scheme_ids() == {"scheme-a"}
    assert reg.facts["gender"].needs_review is True  # default: drafts need review


@pytest.mark.parametrize(
    ("bad", "needle"),
    [
        (fact(type="money_inr"), "must declare a `period`"),
        (fact(type="integer", period="annual"), "only allowed on money_inr"),
        (fact(type="enum"), "non-empty `values`"),
        (enum_fact(values=["a", "a"]), "duplicate enum values"),
        (enum_fact(labels={"a": {"en": "A", "ta": "அ"}}), "exactly one bilingual label"),
        (fact(values=["a"]), "only allowed on enum"),
        (fact(min=1), "only allowed on numeric"),
        (fact(type="integer", min=5, max=1), "must not exceed"),
        (fact(ask={"en": "Q?"}), "ta"),  # bilingual parity
        (fact(ask={"en": "Q?", "ta": ""}), "ta"),
        (fact(sensitivity="secret"), "sensitivity"),
        (fact(type="text"), "type"),
        (fact(surprise=True), "surprise"),
        (fact(used_by=[{**USE, "page": 0}]), "page"),
    ],
)
def test_fact_errors(bad: dict[str, Any], needle: str) -> None:
    with pytest.raises(ValidationError) as exc:
        parse_facts(registry(f=bad))
    assert needle in str(exc.value)


@pytest.mark.parametrize(
    ("facts", "needle"),
    [
        ({"BadKey": fact()}, "snake_case"),
        ({"a": fact(derive_from="a")}, "cannot point to itself"),
        ({"a": fact(derive_from="ghost")}, "not a known fact"),
        ({"a": fact(type="integer", derive_from="b"), "b": fact()}, "from a date"),
        ({"a": fact(derive_from="b"), "b": fact(type="date")}, "from a date"),
    ],
)
def test_registry_errors(facts: dict[str, Any], needle: str) -> None:
    with pytest.raises(ValidationError, match=needle):
        FactsRegistry.model_validate({"version": 1, "facts": facts})


def test_models_are_frozen() -> None:
    reg = parse_facts(registry())
    with pytest.raises(ValidationError):
        reg.facts["is_x"].needs_review = False
