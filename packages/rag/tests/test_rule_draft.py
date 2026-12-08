"""Rule drafting with canned replies. No real LLM is called."""

import json
from typing import Any

import pytest
from corpus_factories import doc_dict, manifest_dict, scheme_dict

from brace_engine.facts import parse_facts
from brace_engine.rules import CondNode, UnclearNode
from brace_rag.corpus.manifest import Manifest
from brace_rag.corpus.registry import Scheme
from brace_rag.llm import LLM, FakeProvider, Link
from brace_rag.rule_draft import Draft, DraftError, draft_rule


def llm(*replies: str) -> tuple[LLM, FakeProvider]:
    provider = FakeProvider(*replies)
    return LLM((Link("fake", "m", provider),)), provider


# --------------------------------------------------------------------------- drafting
def _fact(type_: str, label: str, **over: Any) -> dict[str, Any]:
    text = {"en": label, "ta": f"{label}-ta"}
    return {"type": type_, "sensitivity": "low", "label": text, "ask": text, "why": text, **over}


FACTS = parse_facts(
    {
        "version": 1,
        "facts": {"age": _fact("integer", "Age", min=0, max=120), "poor": _fact("boolean", "Poor")},
    }
)
SCHEME = Scheme.model_validate(
    scheme_dict(eligibility_pages=[{"doc_id": "doc-a-en", "page": 1}, {"doc_id": "x", "page": 9}])
)
DOCS = Manifest.model_validate(manifest_dict(doc_dict())).by_id()
CITE = {"doc_id": "doc-a-en", "page": 1, "quote": "age 60 years and above"}


def pages(doc_id: str, page: int) -> str | None:
    if (doc_id, page) == ("doc-a-en", 1):
        return "Destitute persons of age 60 years and above."
    return None


def node(fact: str = "age", op: str = "gte", value: Any = 60, **cite: Any) -> dict[str, Any]:
    return {"cond": {"fact": fact, "op": op, "value": value}, "cite": CITE | cite}


def reply(eligibility: Any, **over: Any) -> str:
    return json.dumps({"eligibility": eligibility, "exclusions": None, "open_questions": []} | over)


def run(*replies: str) -> tuple[Draft, FakeProvider]:
    model, provider = llm(*replies)
    return draft_rule(SCHEME, FACTS, DOCS, pages, model), provider


def test_good_draft() -> None:
    d, provider = run(reply(node(), open_questions=["Who is destitute?"]))
    assert (d.retried, d.replaced) == (False, ())
    assert d.rule.status == "draft"
    assert d.rule.open_questions == ("Who is destitute?",)
    assert isinstance(d.rule.eligibility, CondNode)
    sent = provider.prompts[0]
    assert "- age (integer): Age" in sent
    assert "### doc_id: doc-a-en, page: 1" in sent
    assert "doc_id: x" not in sent  # no text for that page


def test_a_model_cannot_set_review_fields() -> None:
    d, _ = run(
        reply(
            node(), status="verified", verified_by="m", verified_on="2026-01-01", scheme_id="other"
        )
    )
    assert d.rule.status == "draft"
    assert d.rule.verified_by is None
    assert d.rule.scheme_id == "scheme-a"


def test_bad_quote_is_retried_once() -> None:
    d, provider = run(reply(node(quote="age 20 and a bicycle")), reply(node()))
    assert (d.retried, d.replaced) == (True, ())
    assert "quote not on doc-a-en p1" in provider.prompts[1]


BAD_NODES = [
    node(quote="free bicycles for all"),
    node(fact="ghost"),
    node(op="contains_any", value=["x"]),
    node(value=999),
    node(page=7),
    node(doc_id="ghost"),
]


@pytest.mark.parametrize("bad", BAD_NODES)
def test_second_failure_becomes_unclear(bad: dict[str, Any]) -> None:
    both = {"all": [node(), {"not": {"any": [bad, node()]}}]}
    d, _ = run(reply(both, exclusions=bad), reply(both, exclusions=bad))
    assert d.replaced == ("eligibility.all[1].not.any[0]", "exclusions")
    leaves = dict(d.rule.leaves())
    for path in d.replaced:
        assert isinstance(leaves[path], UnclearNode)
    assert isinstance(leaves["eligibility.all[0]"], CondNode)
    assert isinstance(leaves["eligibility.all[1].not.any[1]"], CondNode)
    assert len(d.rule.open_questions) == 2


def test_unclear_node_with_a_bad_quote_stays_unclear() -> None:
    about = {"en": "destitute", "ta": "ஆதரவற்ற"}
    bad = {"unclear": {"about": about, "cite": CITE | {"quote": "free bicycles for all"}}}
    d, _ = run(reply(bad), reply(bad))
    leaf = d.rule.eligibility
    assert isinstance(leaf, UnclearNode)
    assert leaf.unclear.cite is None
    assert leaf.unclear.about.en == "destitute"


@pytest.mark.parametrize("junk", ["not json", "[]", "{}", reply({"maybe": 1})])
def test_unusable_replies_abstain(junk: str) -> None:
    d, _ = run(junk, junk)
    assert d.replaced == ("eligibility",)
    assert isinstance(d.rule.eligibility, UnclearNode)
    assert d.retried


def test_a_broken_retry_keeps_the_first_reply() -> None:
    d, _ = run(reply({"all": [node(), node(fact="ghost")]}), "not json")
    assert d.replaced == ("eligibility.all[1]",)


def test_nothing_to_draft_from() -> None:
    model, _ = llm()
    with pytest.raises(DraftError, match="no extracted text"):
        draft_rule(SCHEME, FACTS, DOCS, lambda _d, _p: None, model)
