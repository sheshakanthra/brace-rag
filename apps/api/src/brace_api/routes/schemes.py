"""``GET /v1/schemes`` and ``GET /v1/schemes/{scheme_id}``: the scheme directory."""

import unicodedata
from typing import Annotated

from fastapi import APIRouter, Query, Request

from brace_api import eligibility
from brace_api.errors import Lang, ProblemError
from brace_api.routes.eligibility import PROBLEMS, get_service
from brace_api.schemas import SchemeDetail, SchemeListResponse
from brace_rag.corpus.registry import BeneficiaryTag, Level, Scheme

router = APIRouter(tags=["schemes"])


def _fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _matches(s: Scheme, needle: str) -> bool:
    names = [s.scheme_id, s.names.en, s.names.ta or "", *s.aliases.all()]
    return any(needle in _fold(name) for name in names)


@router.get("/schemes", responses={503: PROBLEMS[503]})
async def list_schemes(
    request: Request,
    q: Annotated[str | None, Query(max_length=200, description="Text in a name or alias")] = None,
    level: Annotated[Level | None, Query()] = None,
    tag: Annotated[BeneficiaryTag | None, Query()] = None,
) -> SchemeListResponse:
    """The scheme directory, filtered by name, level or beneficiary tag."""
    service = get_service(request)
    needle = _fold((q or "").strip())
    found = [
        s
        for s in service.book.registry.schemes
        if (level is None or s.level == level)
        and (tag is None or tag in s.beneficiary_tags)
        and (not needle or _matches(s, needle))
    ]
    return SchemeListResponse(
        schemes=[eligibility.list_item(service, s) for s in found],
        total=len(found),
        rules_version=service.book.ruleset.version,
    )


@router.get(
    "/schemes/{scheme_id}",
    responses={404: {"description": "Unknown scheme (problem+json)"}, 503: PROBLEMS[503]},
)
async def get_scheme(
    request: Request, scheme_id: str, lang: Annotated[Lang, Query()] = "ta"
) -> SchemeDetail:
    """One scheme: rendered rule and cited display fields when its rule is verified."""
    service = get_service(request)
    for s in service.book.registry.schemes:
        if s.scheme_id == scheme_id:
            return eligibility.scheme_detail(service, s, lang)
    raise ProblemError(404, "not-found")
