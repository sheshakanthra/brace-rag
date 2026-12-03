"""problem+json errors, trace ids, CORS, settings parsing and the no-PII logging policy."""

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel
from structlog.contextvars import merge_contextvars
from structlog.testing import capture_logs

from brace_api.settings import Settings
from brace_api.trace import accept_or_new, new_trace_id

pytestmark = pytest.mark.anyio

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "brace_api" / "templates"


async def test_unknown_route_is_problem_json(client: httpx.AsyncClient) -> None:
    r = await client.get("/nope?lang=ta")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/problem+json"
    body = r.json()
    assert body["type"].endswith("/not-found")
    assert body["title"] == "Not found"
    assert body["status"] == 404
    assert body["title_localized"] == "கிடைக்கவில்லை"
    assert body["trace_id"] == r.headers["X-Trace-Id"]


async def test_method_not_allowed_is_problem_json(client: httpx.AsyncClient) -> None:
    r = await client.post("/healthz")
    assert r.status_code == 405
    assert r.json()["type"].endswith("/method-not-allowed")


async def test_validation_error_never_echoes_input(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    app = make_app()

    class Body(BaseModel):
        age_years: int

    @app.post("/_test/validate")
    async def _validate(body: Body) -> dict[str, int]:
        return {"age_years": body.age_years}

    async with client_for(app) as c:
        r = await c.post("/_test/validate", json={"age_years": "SECRET-9876543210"})
    assert r.status_code == 422
    assert r.headers["content-type"] == "application/problem+json"
    body = r.json()
    assert body["errors"][0]["loc"] == ["body", "age_years"]
    assert "SECRET" not in r.text


async def test_unhandled_exception_is_generic_500(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    app = make_app()

    @app.get("/_test/boom")
    async def _boom() -> None:
        raise RuntimeError("internal detail that must not leak")

    async with client_for(app) as c:
        r = await c.get("/_test/boom")
    assert r.status_code == 500
    assert r.headers["content-type"] == "application/problem+json"
    assert r.json()["type"].endswith("/internal-error")
    assert "must not leak" not in r.text
    assert r.headers["X-Trace-Id"] == r.json()["trace_id"]


async def test_well_formed_incoming_trace_id_is_reused(client: httpx.AsyncClient) -> None:
    r = await client.get("/healthz", headers={"X-Trace-Id": "client-trace-1234"})
    assert r.headers["X-Trace-Id"] == "client-trace-1234"


async def test_malformed_incoming_trace_id_is_replaced(client: httpx.AsyncClient) -> None:
    r = await client.get("/healthz", headers={"X-Trace-Id": "<script>"})
    assert r.headers["X-Trace-Id"] != "<script>"
    assert len(r.headers["X-Trace-Id"]) == 26


async def test_cors_preflight_allows_configured_origin(client: httpx.AsyncClient) -> None:
    r = await client.options(
        "/v1/meta",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


async def test_cors_rejects_unknown_origin(client: httpx.AsyncClient) -> None:
    r = await client.get("/healthz", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


async def test_access_log_has_route_template_but_no_query_string(
    client: httpx.AsyncClient,
) -> None:
    with capture_logs(processors=[merge_contextvars]) as logs:
        await client.get("/v1/meta?q=my+income+is+40000&phone=9876543210")
    request_logs = [e for e in logs if e.get("event") == "request"]
    assert len(request_logs) == 1
    entry = request_logs[0]
    assert entry["route"] == "/v1/meta"
    assert entry["status"] == 200
    assert "trace_id" in entry
    flat = repr(logs)
    assert "40000" not in flat
    assert "9876543210" not in flat


def test_error_templates_have_bilingual_parity() -> None:
    en = yaml.safe_load((TEMPLATES / "errors.en.yaml").read_text(encoding="utf-8"))
    ta = yaml.safe_load((TEMPLATES / "errors.ta.yaml").read_text(encoding="utf-8"))
    assert set(en) == set(ta)
    assert all(isinstance(v, str) and v.strip() for v in [*en.values(), *ta.values()])


def test_trace_ids_are_time_sortable_ulids() -> None:
    a, b = new_trace_id(now_ms=1_000), new_trace_id(now_ms=2_000)
    assert len(a) == len(b) == 26
    assert a < b
    assert accept_or_new(None) != accept_or_new(None)


def test_settings_parse_comma_separated_origins_and_blank_qdrant() -> None:
    s = Settings(_env_file=None, cors_origins="http://a.test, http://b.test", qdrant_url="")  # type: ignore[call-arg, arg-type]
    assert s.cors_origins == ["http://a.test", "http://b.test"]
    assert s.qdrant_url is None


async def test_access_log_uses_template_for_prefixed_param_routes(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    app = make_app()
    router = APIRouter()

    @router.get("/things/{thing_id}")
    async def _thing(thing_id: str) -> dict[str, str]:
        return {"ok": "yes"}

    app.include_router(router, prefix="/v9")
    with capture_logs() as logs:
        async with client_for(app) as c:
            await c.get("/v9/things/raw-value-123")
            await c.get("/no/such/route")
    routes = [e["route"] for e in logs if e.get("event") == "request"]
    assert routes == ["/v9/things/{thing_id}", "<unmatched>"]
    assert "raw-value-123" not in repr(logs)
