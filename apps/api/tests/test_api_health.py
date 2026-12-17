"""/healthz, /readyz and /v1/meta."""

from collections.abc import Callable

import httpx
import pytest
from fastapi import FastAPI

pytestmark = pytest.mark.anyio


async def test_healthz_ok_with_trace_header(client: httpx.AsyncClient) -> None:
    r = await client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
    assert len(r.headers["X-Trace-Id"]) == 26


async def test_readyz_skips_qdrant_when_not_configured(client: httpx.AsyncClient) -> None:
    r = await client.get("/readyz")
    assert r.status_code == 200
    assert r.json() == {
        "status": "ready",
        "checks": {"rules": "ok", "qdrant": "skipped", "models": "skipped"},
    }


async def test_readyz_ok_when_qdrant_answers(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    app = make_app(qdrant_url="http://qdrant:6333")
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text="all shards are ready")

    app.state.http_transport = httpx.MockTransport(handler)
    app.state.ask = object()  # loaded
    async with client_for(app) as c:
        r = await c.get("/readyz")
    assert r.status_code == 200
    assert r.json()["checks"] == {"rules": "ok", "qdrant": "ok", "models": "ok"}
    assert seen == ["http://qdrant:6333/readyz"]


async def test_readyz_503_problem_when_qdrant_down(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    app = make_app(qdrant_url="http://qdrant:6333")

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    app.state.http_transport = httpx.MockTransport(handler)
    async with client_for(app) as c:
        r = await c.get("/readyz?lang=ta")
    assert r.status_code == 503
    assert r.headers["content-type"] == "application/problem+json"
    assert r.headers["Retry-After"] == "5"
    body = r.json()
    assert body["type"].endswith("/not-ready")
    assert body["checks"] == {"rules": "ok", "qdrant": "fail", "models": "fail"}
    assert body["trace_id"] == r.headers["X-Trace-Id"]
    assert body["title_localized"]


async def test_meta_versions(client: httpx.AsyncClient) -> None:
    r = await client.get("/v1/meta")
    assert r.status_code == 200
    body = r.json()
    assert body["thresholds_version"] >= 1
    assert body["prompt_versions"].keys() == {"understand", "answer"}
    for key in ("corpus_version", "index"):
        assert body[key] == "dev"
    assert len(body["rules_version"]) == 12
    assert body["features"] == {"streaming": True, "voice": False, "share_question": False}
    assert body["models"]["embed"] == "BAAI/bge-m3"
    assert body["eval"] is None


async def test_meta_reflects_streaming_flag(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    async with client_for(make_app(streaming_enabled=False)) as c:
        r = await c.get("/v1/meta")
    assert r.json()["features"]["streaming"] is False


async def test_openapi_is_served(client: httpx.AsyncClient) -> None:
    r = await client.get("/openapi.json")
    assert r.status_code == 200
    assert "/v1/meta" in r.json()["paths"]


async def test_swagger_ui_only_in_dev(
    make_app: Callable[..., FastAPI], client_for: Callable[[FastAPI], httpx.AsyncClient]
) -> None:
    async with client_for(make_app(app_env="prod")) as c:
        assert (await c.get("/docs")).status_code == 404
    async with client_for(make_app(app_env="dev")) as c:
        assert (await c.get("/docs")).status_code == 200
