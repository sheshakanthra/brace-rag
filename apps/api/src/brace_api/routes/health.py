"""Liveness and readiness probes."""

import httpx
from fastapi import APIRouter, Request

from brace_api.errors import ProblemError
from brace_api.schemas import CheckState, HealthResponse, ReadyResponse
from brace_api.settings import Settings

router = APIRouter(tags=["health"])

QDRANT_TIMEOUT_S = 2.0


async def ping_qdrant(url: str, transport: httpx.AsyncBaseTransport | None = None) -> bool:
    """Return True if Qdrant answers ``GET /readyz`` with 200 within the timeout."""
    try:
        async with httpx.AsyncClient(timeout=QDRANT_TIMEOUT_S, transport=transport) as client:
            response = await client.get(f"{url.rstrip('/')}/readyz")
    except httpx.HTTPError:
        return False
    return response.status_code == 200


@router.get("/healthz")
async def healthz() -> HealthResponse:
    """Liveness: always 200 while the process serves requests."""
    return HealthResponse()


@router.get("/readyz", responses={503: {"description": "Not ready (problem+json)"}})
async def readyz(request: Request) -> ReadyResponse:
    """Readiness: the rules are loaded and, when Qdrant is configured, it answers and the index
    and models are loaded."""
    settings: Settings = request.app.state.settings
    rules_ok = request.app.state.eligibility is not None
    checks: dict[str, CheckState] = {"rules": "ok" if rules_ok else "fail"}
    if settings.qdrant_url:
        ok = await ping_qdrant(settings.qdrant_url, request.app.state.http_transport)
        checks["qdrant"] = "ok" if ok else "fail"
    else:
        checks["qdrant"] = "skipped"
    if request.app.state.ask is not None:
        checks["models"] = "ok"
    else:
        checks["models"] = "fail" if settings.qdrant_url or settings.qdrant_path else "skipped"
    if "fail" in checks.values():
        raise ProblemError(
            503, "not-ready", extensions={"checks": checks}, headers={"Retry-After": "5"}
        )
    return ReadyResponse(checks=checks)
