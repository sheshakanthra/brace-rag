"""An invented world for answer-pipeline tests: three schemes, a stub retriever, fake LLMs."""

import json
from collections.abc import Sequence
from concurrent.futures import Executor
from datetime import date
from pathlib import Path
from typing import Any

from brace_engine.facts import FactsRegistry, parse_facts
from brace_engine.ruleset import build_ruleset, parse_rule
from brace_rag.answer.pipeline import AnswerPipeline
from brace_rag.answer.sources import Source
from brace_rag.config import load_lexicons, load_thresholds
from brace_rag.corpus.manifest import Document
from brace_rag.corpus.registry import SchemeRegistry
from brace_rag.llm import LLM, FakeProvider, Link
from brace_rag.retrieve.hybrid import Candidate, RetrievalResult
from brace_rag.rulekit import Rulebook

CONFIG = Path(__file__).resolve().parents[3] / "config"
LEXICONS = load_lexicons(CONFIG)
THRESHOLDS = load_thresholds(CONFIG / "thresholds.yaml")
AS_OF = date(2026, 12, 1)
CITE = {"doc_id": "doc-a-en", "page": 2, "quote": "an invented sentence"}

Reply = str | Exception


def _fact(type_: str, label: str, **over: Any) -> dict[str, Any]:
    both = {"en": label, "ta": f"{label}-ta"}
    return {"type": type_, "sensitivity": "low", "label": both, "ask": both, "why": both, **over}


def facts() -> FactsRegistry:
    """A few facts with the real ids, so that the real lexicon applies."""
    status = ("never_married", "married", "widowed")
    return parse_facts(
        {
            "version": 1,
            "facts": {
                "age_years": _fact("integer", "Age", min=0, max=120, unit="years"),
                "marital_status": _fact(
                    "enum",
                    "Marital status",
                    values=list(status),
                    labels={s: {"en": s, "ta": f"{s}-ta"} for s in status},
                ),
                "is_pregnant": _fact("boolean", "Pregnant"),
                "is_destitute": _fact("boolean", "Destitute"),
                "disability_percent": _fact(
                    "integer", "Disability", min=0, max=100, unit="percent"
                ),
                "annual_family_income_inr": _fact(
                    "money_inr", "Family income", min=0, period="annual"
                ),
            },
        }
    )


def registry() -> SchemeRegistry:
    def scheme(scheme_id: str, en: str, ta: str) -> dict[str, Any]:
        return {
            "scheme_id": scheme_id,
            "names": {"en": en, "ta": ta},
            "aliases": {"en": [], "ta": [], "tanglish": []},
            "level": "state",
            "department": {"en": "Dept", "ta": "துறை"},
            "categories": ["pension"],
            "beneficiary_tags": ["elderly"],
            "doc_ids": ["doc-a-en"],
            "scheme_status": "active",
        }

    return SchemeRegistry.model_validate(
        {
            "version": 1,
            "schemes": [
                scheme("alpha", "Alpha Pension", "ஆல்ஃபா ஓய்வூதியம்"),
                scheme("beta", "Betamax Grant", "பீட்டாமேக்ஸ் மானியம்"),
                scheme("gamma", "Gamalon Loan", "காமலோன் கடன்"),
            ],
        }
    )


def book() -> Rulebook:
    """alpha: verified, age >= 60 and widowed. beta: draft. gamma: verified but unclear."""
    verified = {"status": "verified", "verified_by": "test fixture", "verified_on": "2026-01-01"}
    age = {"cond": {"fact": "age_years", "op": "gte", "value": 60}, "cite": CITE}
    widow = {"cond": {"fact": "marital_status", "op": "eq", "value": "widowed"}, "cite": CITE}
    about = {"en": "What counts is unclear", "ta": "தெளிவாக இல்லை"}
    unclear = {"unclear": {"about": about, "cite": CITE}}
    rules = [
        {"scheme_id": "alpha", "version": 1, **verified, "eligibility": {"all": [age, widow]}},
        {"scheme_id": "beta", "version": 1, "status": "draft", "eligibility": age},
        {"scheme_id": "gamma", "version": 1, **verified, "eligibility": unclear},
    ]
    return Rulebook(build_ruleset(facts(), [parse_rule(r) for r in rules]), registry())


def docs() -> dict[str, Document]:
    def doc(doc_id: str, lang: str) -> Document:
        return Document.model_validate(
            {
                "doc_id": doc_id,
                "scheme_ids": ["alpha", "beta", "gamma"],
                "title": {"en": f"Title {doc_id}", "ta": None},
                "lang": lang,
                "doc_type": "policy_note",
                "source_url": f"https://cms.tn.gov.in/docs/{doc_id}.pdf",
                "publisher": "Government of Tamil Nadu",
            }
        )

    return {d: doc(d, d[-2:]) for d in ("doc-a-en", "doc-b-en", "doc-b-ta")}


ALPHA_TEXT = "Alpha Pension: widows aged 60 years and above get a pension of Rs.1,200 per month."


def candidate(
    text: str = ALPHA_TEXT,
    scheme_ids: Sequence[str] = ("alpha",),
    doc_id: str = "doc-a-en",
    page: int = 2,
    dense: float = 0.7,
    published_on: str | None = None,
) -> Candidate:
    chunk_id = f"{abs(hash((doc_id, page, text))):016x}"[:16]
    payload = {
        "chunk_id": chunk_id,
        "doc_id": doc_id,
        "scheme_ids": list(scheme_ids),
        "section": "eligibility",
        "page_start": page,
        "page_end": page,
        "text": text,
        "published_on": published_on,
    }
    return Candidate(chunk_id, payload, 1, 0.1, dense, 0.1, final=0.1)


def source(text: str = ALPHA_TEXT, n: int = 1, **over: Any) -> Source:
    from brace_rag.answer.sources import make_source

    return make_source(n, candidate(text, **over).payload, docs())


class StubRetriever:
    """Returns the same candidates every time and remembers what it was asked."""

    def __init__(self, *found: Candidate) -> None:
        self.found = list(found)
        self.calls: list[dict[str, Any]] = []

    def search(
        self,
        query: str,
        variants: Sequence[str | None] = (),
        scheme_ids: Sequence[str] = (),
        scheme_confidence: float = 0.0,
    ) -> RetrievalResult:
        self.calls.append({"query": query, "variants": list(variants), "ids": tuple(scheme_ids)})
        confidence = max((c.dense or 0.0 for c in self.found), default=None)
        texts = [query, *(v for v in variants if v)]
        return RetrievalResult(
            texts, list(scheme_ids), False, self.found, self.found, confidence, {"total": 1.0}
        )


def understood(**over: Any) -> str:
    """A valid reply to the understand prompt."""
    base: dict[str, Any] = {
        "lang": "en",
        "intent": "scheme_info",
        "scheme_mentions": [],
        "proposed_facts": {},
        "query_en": "alpha question",
        "query_ta": "ஆல்ஃபா கேள்வி",
        "needs_eligibility": False,
        "confidence": 0.9,
    }
    return json.dumps(base | over, ensure_ascii=False)


def answered(answer_md: str, **over: Any) -> str:
    """A valid reply to the answer prompt."""
    return json.dumps({"answer_md": answer_md, "citations": [1]} | over, ensure_ascii=False)


def fake_llm(provider: FakeProvider) -> LLM:
    return LLM((Link("fake", "fake-1", provider),), sleep=lambda _: None)


class World:
    """A pipeline with scripted LLM replies."""

    def __init__(
        self,
        understand: Sequence[Reply] = (),
        generate: Sequence[Reply] = (),
        found: Sequence[Candidate] | None = None,
        executor: Executor | None = None,
    ) -> None:
        self.qu = FakeProvider(*understand)
        self.gen = FakeProvider(*generate)
        self.retriever = StubRetriever(*([candidate()] if found is None else found))
        self.pipeline = AnswerPipeline(
            book=book(),
            docs=docs(),
            retriever=self.retriever,
            understand_llm=fake_llm(self.qu),
            generate_llm=fake_llm(self.gen),
            thresholds=THRESHOLDS,
            lexicons=LEXICONS,
            corpus_version="test",
            executor=executor,
        )
