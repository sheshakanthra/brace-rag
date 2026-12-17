"""App factory. Run: ``uvicorn --factory brace_api.main:create_app --no-access-log``.

``--no-access-log`` matters: uvicorn's access log prints full URLs including query strings,
which may contain personal data. ``TraceMiddleware`` writes a privacy-safe access line instead.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from brace_api import __version__
from brace_api.eligibility import EligibilityService, load_service
from brace_api.errors import register_error_handlers
from brace_api.limits import BodyLimitMiddleware, InFlight, RateLimiter, rate_limit
from brace_api.log import configure_logging
from brace_api.retention import keep_purging
from brace_api.routes import ask, eligibility, health, meta, schemes
from brace_api.runtime import AskRuntime, keep_loading
from brace_api.settings import Settings
from brace_api.trace import TRACE_HEADER, TraceMiddleware

MAX_IN_FLIGHT = 8  # questions at a time; more get 503


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load the index and the models in the background, and keep the storage limits."""
    settings: Settings = app.state.settings
    loading: asyncio.Task[None] | None = None
    if (settings.qdrant_url or settings.qdrant_path) and app.state.eligibility is not None:
        loading = asyncio.create_task(keep_loading(app))
    purging = asyncio.create_task(keep_purging(app))
    yield
    purging.cancel()
    if loading is not None:
        loading.cancel()
    runtime: AskRuntime | None = app.state.ask
    if runtime is not None:
        runtime.close()


def create_app(
    settings: Settings | None = None, service: EligibilityService | None = None
) -> FastAPI:
    """Build the FastAPI app. Tests pass explicit ``Settings`` so no ``.env`` is read; the benchmark
    passes a ``service``."""
    settings = settings or Settings()
    configure_logging(settings.log_level, cache=settings.app_env == "prod")
    is_dev = settings.app_env == "dev"

    app = FastAPI(
        title="BRACE API",
        version=__version__,
        docs_url="/docs" if is_dev else None,
        redoc_url=None,
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.eligibility = service or load_service(settings)  # None: rules cannot be loaded
    app.state.ask = None  # an AskRuntime once loaded
    app.state.rate_limiter = RateLimiter(settings)
    app.state.in_flight = InFlight(MAX_IN_FLIGHT)
    app.state.http_transport = None  # tests inject an httpx.MockTransport here

    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.api_max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", TRACE_HEADER],
        expose_headers=[
            TRACE_HEADER,
            "Retry-After",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
        ],
        max_age=600,
    )
    app.add_middleware(TraceMiddleware)  # added last = outermost: every response gets a trace id

    register_error_handlers(app)
    app.include_router(health.router)
    for router in (meta.router, eligibility.router, schemes.router):
        app.include_router(router, prefix="/v1", dependencies=[Depends(rate_limit("default"))])
    app.include_router(ask.router, prefix="/v1")  # its routes have limits of their own
    return app
