"""Contract tests: /v1/facts, /v1/eligibility/evaluate, /v1/schemes (docs/08-API-CONTRACT.md).

Two invented schemes in a temporary rules folder: one verified, one draft. One test runs on the
committed rules.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from fastapi import FastAPI
from structlog.testing import capture_logs

from brace_api.errors import error_titles

pytestmark = pytest.mark.anyio

QUOTE = {"doc_id": "doc-a-en", "page": 2, "quote": "an invented sentence"}
QUOTE_B = {"doc_id": "doc-a-en", "page": 3, "quote": "another invented sentence"}


def _fact(type_: str, label: str, **over: Any) -> dict[str, Any]:
    texts = {
        "label": {"en": label, "ta": f"{label}-ta"},
        "ask": {"en": f"{label}?", "ta": f"{label}-ta?"},
        "why": {"en": "why", "ta": "ஏன்"},
    }
    return {"type": type_, "sensitivity": "low", **texts, **over}


FACTS = {
    "version": 7,
    "facts": {
        "age": _fact("integer", "Age", min=0, max=120, unit="years"),
        "colour": _fact(
            "enum",
            "Colour",
            values=["red", "blue"],
            labels={"red": {"en": "Red", "ta": "சிவப்பு"}, "blue": {"en": "Blue", "ta": "நீலம்"}},
        ),
        "banned": _fact("boolean", "Banned"),
    },
}


def _scheme(scheme_id: str, name: str, **over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "scheme_id": scheme_id,
        "names": {"en": name, "ta": f"{name} திட்டம்"},
        "aliases": {"en": [], "ta": [], "tanglish": []},
        "level": "state",
        "department": {"en": "Dept", "ta": "துறை"},
        "categories": ["pension"],
        "beneficiary_tags": ["elderly"],
        "doc_ids": ["doc-a-en"],
        "scheme_status": "active",
    }
    return base | over


REGISTRY = {
    "version": 1,
    "schemes": [
        _scheme("alpha", "Alpha Pension", aliases={"en": ["AP"], "ta": [], "tanglish": ["alfa"]}),
        _scheme("beta", "Beta Grant", level="central", beneficiary_tags=["students"]),
    ],
}
ELIGIBILITY = {
    "all": [
        {"cond": {"fact": "age", "op": "gte", "value": 60}, "cite": QUOTE},
        {"cond": {"fact": "colour", "op": "eq", "value": "red"}, "cite": QUOTE_B},
    ]
}
ALPHA = {
    "scheme_id": "alpha",
    "version": 4,
    "status": "verified",
    "verified_by": "test fixture",
    "verified_on": "2026-01-01",
    "eligibility": ELIGIBILITY,
    "exclusions": {"cond": {"fact": "banned", "op": "is_true"}, "cite": QUOTE},
    "display": {"benefit": {"en": "₹100 a month.", "ta": "மாதம் ₹100.", "cite": QUOTE_B}},
}
BETA = {
    "scheme_id": "beta",
    "version": 1,
    "status": "draft",
    "eligibility": ELIGIBILITY,
    "display": {"benefit": {"en": "Secret draft", "ta": "வரைவு", "cite": QUOTE}},
}
MANIFEST = {
    "version": 1,
    "documents": [
        {
            "doc_id": "doc-a-en",
            "scheme_ids": ["alpha", "beta"],
            "title": {"en": "Doc A", "ta": None},
            "lang": "en",
            "doc_type": "policy_note",
            "source_url": "https://cms.tn.gov.in/docs/doc-a-en.pdf",
            "publisher": "Government of Tamil Nadu",
        }
    ],
}


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


@pytest.fixture
def rules_app(tmp_path: Path, make_app: Callable[..., FastAPI]) -> FastAPI:
    _write(tmp_path / "rules/facts.yaml", FACTS)
    _write(tmp_path / "rules/registry.yaml", REGISTRY)
    _write(tmp_path / "rules/schemes/alpha.yaml", ALPHA)
    _write(tmp_path / "rules/schemes/beta.yaml", BETA)
    _write(tmp_path / "manifest.yaml", MANIFEST)
    return make_app(
        rules_dir=str(tmp_path / "rules"), manifest_path=str(tmp_path / "manifest.yaml")
    )


Client = Callable[[FastAPI], httpx.AsyncClient]


async def _evaluate(app: FastAPI, client_for: Client, **body: Any) -> dict[str, Any]:
    async with client_for(app) as c:
        r = await c.post("/v1/eligibility/evaluate", json={"lang": "en"} | body)
    assert r.status_code == 200, r.text
    return r.json()


# --------------------------------------------------------------------------- facts
async def test_facts_are_localized(rules_app: FastAPI, client_for: Client) -> None:
    async with client_for(rules_app) as c:
        ta = (await c.get("/v1/facts")).json()
        en = (await c.get("/v1/facts?lang=en")).json()
    assert ta["version"] == 7
    assert [f["fact_id"] for f in ta["facts"]] == ["age", "colour", "banned"]
    assert ta["facts"][0]["question"] == "Age-ta?"
    assert en["facts"][0]["question"] == "Age?"
    assert en["facts"][0] | {"min": 0, "max": 120, "unit": "years"} == en["facts"][0]
    assert en["facts"][1]["values"] == [
        {"value": "red", "label": "Red"},
        {"value": "blue", "label": "Blue"},
    ]
    assert en["facts"][2]["values"] is None


# --------------------------------------------------------------------------- evaluate
async def test_eligible_result_is_cited(rules_app: FastAPI, client_for: Client) -> None:
    out = await _evaluate(
        rules_app, client_for, facts={"age": 64, "colour": "red", "banned": False}
    )
    alpha, beta = out["results"]
    assert alpha["verdict"] == "ELIGIBLE"
    assert alpha["reason_code"] is None
    assert alpha["name"] == {"en": "Alpha Pension", "ta": "Alpha Pension திட்டம்"}
    assert alpha["reasons"] == [
        "Meets: Age is 60 years or more (your answer: 64 years) [1]",
        "Meets: Colour: Red (your answer: Red) [2]",
        "Not excluded by: Banned: yes (your answer: no) [1]",
    ]
    assert [c["n"] for c in alpha["cites"]] == [1, 2]
    assert alpha["cites"][0]["url"] == "https://cms.tn.gov.in/docs/doc-a-en.pdf#page=2"
    assert alpha["benefit"] == {"text": "₹100 a month.", "cite_n": 2}
    assert beta["reason_code"] == "RULE_UNVERIFIED"
    assert out["summary"] == {"eligible": 1, "maybe": 1, "not_eligible": 0}
    assert out["next_questions"] == []
    assert out["facts_used"] == {"age": 64, "colour": "red", "banned": False}
    assert len(out["rules_version"]) == 12


async def test_unverified_rule_reveals_nothing(rules_app: FastAPI, client_for: Client) -> None:
    out = await _evaluate(rules_app, client_for, facts={"age": 1}, scheme_ids=["beta"])
    (beta,) = out["results"]
    assert (beta["verdict"], beta["reason_code"]) == ("UNKNOWN", "RULE_UNVERIFIED")
    assert beta["missing_facts"] == beta["failed_conditions"] == beta["cites"] == []
    assert beta["benefit"] is None
    assert "Secret draft" not in str(out)


async def test_not_eligible_lists_failed_conditions(rules_app: FastAPI, client_for: Client) -> None:
    out = await _evaluate(rules_app, client_for, facts={"age": 59}, scheme_ids=["alpha"])
    (alpha,) = out["results"]
    assert (alpha["verdict"], alpha["reason_code"]) == ("NOT_ELIGIBLE", "FAILED_CONDITIONS")
    assert alpha["failed_conditions"] == [
        {"fact_id": "age", "text": "Age is 60 years or more", "cite_n": 1}
    ]
    assert out["summary"]["not_eligible"] == 1


async def test_next_questions_skip_asked_and_declined(
    rules_app: FastAPI, client_for: Client
) -> None:
    out = await _evaluate(rules_app, client_for, facts={})
    assert out["results"][0]["missing_facts"] == ["age", "colour", "banned"]
    assert out["next_questions"][0] == {
        "fact_id": "age",
        "question": "Age?",
        "why": "Needed for 1 scheme",
    }
    ids = [q["fact_id"] for q in out["next_questions"]]
    assert ids == ["age", "colour", "banned"]
    out = await _evaluate(rules_app, client_for, facts={}, asked=["age"], declined=["banned"])
    assert [q["fact_id"] for q in out["next_questions"]] == ["colour"]


async def test_tamil_is_the_default_language(rules_app: FastAPI, client_for: Client) -> None:
    async with client_for(rules_app) as c:
        r = await c.post("/v1/eligibility/evaluate", json={"facts": {"age": 59}})
    body = r.json()
    assert r.headers["cache-control"] == "no-store"
    assert "பொருந்தவில்லை" in body["results"][0]["reasons"][0]
    assert "சரிபார்க்கப்படவில்லை" in body["results"][1]["reasons"][0]


async def test_same_request_same_bytes(rules_app: FastAPI, client_for: Client) -> None:
    body = {"facts": {"age": 64}, "as_of": "2026-12-01"}
    async with client_for(rules_app) as c:
        a = await c.post("/v1/eligibility/evaluate", json=body)
        b = await c.post("/v1/eligibility/evaluate", json=body)
    assert a.content == b.content
    assert a.json()["as_of"] == "2026-12-01"


@pytest.mark.parametrize(
    ("body", "loc", "kind"),
    [
        ({"facts": {"age": "SECRET"}}, ["body", "facts", "age"], "wrong_type"),
        ({"facts": {"age": 1234567}}, ["body", "facts", "age"], "out_of_domain"),
        ({"facts": {"colour": "SECRET"}}, ["body", "facts", "colour"], "out_of_domain"),
        ({"facts": {"SECRET": 1}}, ["body", "facts", "?"], "unknown_fact"),
        ({"scheme_ids": ["SECRET"]}, ["body", "scheme_ids", "0"], "unknown_scheme"),
        ({"as_of": "SECRET"}, ["body", "as_of"], "date_from_datetime_parsing"),
        ({"lang": "SECRET"}, ["body", "lang"], "literal_error"),
    ],
)
async def test_bad_input_is_422_without_echo(
    rules_app: FastAPI, client_for: Client, body: dict[str, Any], loc: list[str], kind: str
) -> None:
    with capture_logs() as logs:
        async with client_for(rules_app) as c:
            r = await c.post("/v1/eligibility/evaluate?lang=ta", json=body)
    assert r.status_code == 422
    assert r.headers["content-type"] == "application/problem+json"
    problem = r.json()
    assert problem["errors"][0]["loc"] == loc
    assert problem["errors"][0]["type"] == kind
    assert problem["title_localized"]
    for secret in ("SECRET", "1234567"):
        assert secret not in r.text
        assert secret not in repr(logs)


# --------------------------------------------------------------------------- schemes
async def test_error_title_follows_the_body_language(
    rules_app: FastAPI, client_for: Client
) -> None:
    async with client_for(rules_app) as c:
        titles = [
            (
                await c.post("/v1/eligibility/evaluate", json={"facts": {"age": "x"}, "lang": lang})
            ).json()["title_localized"]
            for lang in ("ta", "en")
        ]
    assert titles == [
        error_titles("ta")["validation-error"],
        error_titles("en")["validation-error"],
    ]


async def test_scheme_list_filters(rules_app: FastAPI, client_for: Client) -> None:
    async def ids(query: str) -> list[str]:
        r = await c.get(f"/v1/schemes{query}")
        assert r.status_code == 200, r.text
        assert r.json()["total"] == len(r.json()["schemes"])
        return [s["scheme_id"] for s in r.json()["schemes"]]

    async with client_for(rules_app) as c:
        assert await ids("") == ["alpha", "beta"]
        assert await ids("?q=ALFA") == ["alpha"]
        assert await ids("?q=திட்டம்") == ["alpha", "beta"]
        assert await ids("?q=nothing") == []
        assert await ids("?level=central") == ["beta"]
        assert await ids("?tag=elderly") == ["alpha"]
        assert (await c.get("/v1/schemes?level=galactic")).status_code == 422
        first = (await c.get("/v1/schemes")).json()["schemes"]
    assert [s["rule_verified"] for s in first] == [True, False]


async def test_verified_scheme_detail(rules_app: FastAPI, client_for: Client) -> None:
    async with client_for(rules_app) as c:
        d = (await c.get("/v1/schemes/alpha?lang=en")).json()
        ta = (await c.get("/v1/schemes/alpha")).json()
    rule = d["rule"]
    assert rule["version"] == 4
    assert rule["eligibility"]["kind"] == "all"
    assert rule["eligibility"]["children"][0] == {
        "kind": "cond",
        "text": "Age is 60 years or more",
        "cite_n": 1,
        "children": [],
    }
    assert rule["exclusions"]["text"] == "Banned: yes"
    assert d["display"]["benefit"] == {"text": "₹100 a month.", "cite_n": 2}
    assert d["notice"] is None
    assert [c["n"] for c in d["cites"]] == [1, 2]
    assert d["documents"][0]["url"].endswith("doc-a-en.pdf")
    assert ta["display"]["benefit"]["text"] == "மாதம் ₹100."
    assert "verified_by" not in str(d)  # reviewer names stay private


async def test_draft_scheme_detail_has_no_rule(rules_app: FastAPI, client_for: Client) -> None:
    async with client_for(rules_app) as c:
        r = await c.get("/v1/schemes/beta?lang=en")
    d = r.json()
    assert d["rule"] is None
    assert d["display"] is None
    assert d["cites"] == []
    assert "has not checked" in d["notice"]
    assert "Secret draft" not in r.text


async def test_unknown_scheme_is_404(rules_app: FastAPI, client_for: Client) -> None:
    async with client_for(rules_app) as c:
        r = await c.get("/v1/schemes/ghost?lang=ta")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/problem+json"


# --------------------------------------------------------------------------- loading
async def test_broken_rules_give_503(
    tmp_path: Path, make_app: Callable[..., FastAPI], client_for: Client
) -> None:
    async with client_for(make_app(rules_dir=str(tmp_path))) as c:
        for r in (
            await c.get("/v1/facts"),
            await c.get("/v1/schemes"),
            await c.post("/v1/eligibility/evaluate", json={}),
        ):
            assert r.status_code == 503
            assert r.headers["content-type"] == "application/problem+json"
        ready = await c.get("/readyz")
        assert ready.status_code == 503
        assert ready.json()["checks"]["rules"] == "fail"
        assert (await c.get("/v1/meta")).json()["rules_version"] == "dev"


async def test_committed_rules_load(client: httpx.AsyncClient) -> None:
    """Whatever the review status, every committed scheme gets a result and nothing is guessed."""
    listed = (await client.get("/v1/schemes")).json()["schemes"]
    r = await client.post("/v1/eligibility/evaluate", json={"facts": {"age_years": 64}})
    results = {x["scheme_id"]: x for x in r.json()["results"]}
    assert set(results) == {s["scheme_id"] for s in listed}
    for s in listed:
        if not s["rule_verified"]:
            assert results[s["scheme_id"]]["reason_code"] == "RULE_UNVERIFIED"


async def test_openapi_lists_the_endpoints(client: httpx.AsyncClient) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]
    for path in ("/v1/facts", "/v1/eligibility/evaluate", "/v1/schemes", "/v1/schemes/{scheme_id}"):
        assert path in paths


def test_wizard_templates_have_bilingual_parity() -> None:
    folder = Path(__file__).resolve().parents[1] / "src" / "brace_api" / "templates"
    en = yaml.safe_load((folder / "eligibility.en.yaml").read_text(encoding="utf-8"))
    ta = yaml.safe_load((folder / "eligibility.ta.yaml").read_text(encoding="utf-8"))
    assert set(en) == set(ta)
    assert all(v.strip() for v in [*en.values(), *ta.values()])
