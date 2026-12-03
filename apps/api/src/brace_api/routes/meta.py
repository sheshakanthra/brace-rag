"""``GET /v1/meta``: versions and feature flags. Phase 00 stub: every version is "dev"."""

from fastapi import APIRouter, Request

from brace_api.schemas import Features, MetaResponse
from brace_api.settings import Settings

router = APIRouter(tags=["meta"])

DEV = "dev"


@router.get("/meta")
async def meta(request: Request) -> MetaResponse:
    """Return corpus/rules/index/thresholds versions (stubbed) and runtime features."""
    settings: Settings = request.app.state.settings
    return MetaResponse(
        corpus_version=DEV,
        rules_version=DEV,
        index=DEV,
        models={"embed": settings.embed_model, "rerank": settings.rerank_model},
        thresholds_version=DEV,
        features=Features(streaming=settings.streaming_enabled),
    )
