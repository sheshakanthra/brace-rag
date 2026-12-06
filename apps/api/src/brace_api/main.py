"""App factory. Run: ``uvicorn --factory brace_api.main:create_app --no-access-log``.

``--no-access-log`` matters: uvicorn's access log prints full URLs including query strings,
which may contain personal data. ``TraceMiddleware`` writes a privacy-safe access line instead.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from brace_api import __version__
from brace_api.eligibility import EligibilityService, load_service
from brace_api.errors import register_error_handlers
from brace_api.log import configure_logging
from brace_api.routes import eligibility, health, meta, schemes
from brace_api.settings import Settings
from brace_api.trace import TRACE_HEADER, TraceMiddleware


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
    )
    app.state.settings = settings
    app.state.eligibility = service or load_service(settings)  # None: rules cannot be loaded
    app.state.http_transport = None  # tests inject an httpx.MockTransport here

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", TRACE_HEADER],
        expose_headers=[TRACE_HEADER, "Retry-After"],
        max_age=600,
    )
    app.add_middleware(TraceMiddleware)  # added last = outermost: every response gets a trace id

    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(meta.router, prefix="/v1")
    app.include_router(eligibility.router, prefix="/v1")
    app.include_router(schemes.router, prefix="/v1")
    return app
