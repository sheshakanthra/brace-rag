"""Shared fixtures: an app built from explicit settings (never reads .env) and an async client."""

from collections.abc import AsyncIterator, Callable
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

import brace_api.main
from brace_api.log import configure_logging
from brace_api.main import create_app
from brace_api.settings import Settings

AppFactory = Callable[..., FastAPI]
REPO = Path(__file__).resolve().parents[3]


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def _no_logger_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """A prod app caches structlog loggers for the rest of the process, which would hide later
    tests' logs from ``capture_logs`` (the privacy log test). Tests never cache."""

    def configure(level: str = "INFO", *, cache: bool = False) -> None:
        del cache
        configure_logging(level, cache=False)

    monkeypatch.setattr(brace_api.main, "configure_logging", configure)


@pytest.fixture
def make_app() -> AppFactory:
    def _make(**overrides: object) -> FastAPI:
        base: dict[str, object] = {
            "app_env": "test",
            "cors_origins": ["http://localhost:3000"],
            "rules_dir": str(REPO / "rules"),
            "manifest_path": str(REPO / "data" / "manifest.yaml"),
            "thresholds_path": str(REPO / "config" / "thresholds.yaml"),
        }
        base.update(overrides)
        return create_app(Settings(_env_file=None, **base))  # type: ignore[call-arg]

    return _make


@pytest.fixture
async def client(make_app: AppFactory) -> AsyncIterator[httpx.AsyncClient]:
    app = make_app()
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


ClientFor = Callable[[FastAPI], httpx.AsyncClient]


@pytest.fixture
def client_for() -> ClientFor:
    """Async client for a custom app (raise_app_exceptions=False so 500 handlers are exercised)."""

    def _client(app: FastAPI) -> httpx.AsyncClient:
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        return httpx.AsyncClient(transport=transport, base_url="http://test")

    return _client
