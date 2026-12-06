"""``GET /v1/meta``: versions and feature flags. Versions not wired up yet are "dev"."""

from fastapi import APIRouter, Request

from brace_api.eligibility import EligibilityService
from brace_api.schemas import Features, MetaResponse
from brace_api.settings import Settings

router = APIRouter(tags=["meta"])

DEV = "dev"


@router.get("/meta")
async def meta(request: Request) -> MetaResponse:
    """Return corpus/rules/index/thresholds versions and runtime features."""
    settings: Settings = request.app.state.settings
    service: EligibilityService | None = request.app.state.eligibility
    return MetaResponse(
        corpus_version=DEV,
        rules_version=DEV if service is None else service.book.ruleset.version,
        index=DEV,
        models={"embed": settings.embed_model, "rerank": "none"},
        thresholds_version=DEV,
        features=Features(streaming=settings.streaming_enabled),
    )
