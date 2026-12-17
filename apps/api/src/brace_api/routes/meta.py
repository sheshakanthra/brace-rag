"""``GET /v1/meta``: versions and feature flags. Versions not loaded yet are "dev"."""

from fastapi import APIRouter, Request

from brace_api.eligibility import EligibilityService
from brace_api.runtime import AskRuntime
from brace_api.schemas import Features, MetaResponse
from brace_api.settings import Settings
from brace_rag.answer.pipeline import prompt_versions

router = APIRouter(tags=["meta"])

DEV = "dev"


@router.get("/meta")
async def meta(request: Request) -> MetaResponse:
    """Return corpus/rules/index/thresholds versions and runtime features."""
    settings: Settings = request.app.state.settings
    service: EligibilityService | None = request.app.state.eligibility
    runtime: AskRuntime | None = request.app.state.ask
    dates = [] if service is None else [d.retrieved_on for d in service.docs.values()]
    updated = max((d for d in dates if d is not None), default=None)
    return MetaResponse(
        corpus_version=DEV if runtime is None else runtime.pipeline.versions.corpus,
        corpus_updated_on=None if updated is None else updated.isoformat(),
        rules_version=DEV if service is None else service.book.ruleset.version,
        index=DEV if runtime is None else runtime.index,
        models={"embed": settings.embed_model, "rerank": "none"},
        llm={} if runtime is None else runtime.pipeline.models,
        prompt_versions=prompt_versions(),
        thresholds_version=DEV if service is None else service.thresholds_version,
        features=Features(
            streaming=settings.streaming_enabled, share_question=settings.store_question_text
        ),
    )
