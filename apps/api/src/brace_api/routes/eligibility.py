"""``GET /v1/facts`` and ``POST /v1/eligibility/evaluate``: the wizard. Never calls an LLM."""

from collections.abc import Collection, Mapping, Sequence
from typing import Annotated

from fastapi import APIRouter, Query, Request, Response

from brace_api import eligibility
from brace_api.eligibility import EligibilityService
from brace_api.errors import Lang, ProblemError
from brace_api.schemas import EvaluateRequest, EvaluateResponse, FactsResponse
from brace_engine.facts import FactValue, validate_facts

router = APIRouter(tags=["eligibility"])

PROBLEMS: dict[int | str, dict[str, object]] = {
    422: {"description": "Invalid facts (problem+json)"},
    503: {"description": "Rules are not loaded (problem+json)"},
}


def get_service(request: Request) -> EligibilityService:
    """The loaded rules, or 503."""
    service: EligibilityService | None = request.app.state.eligibility
    if service is None:
        raise ProblemError(503, "service-unavailable", headers={"Retry-After": "60"})
    return service


def checked_input(
    service: EligibilityService,
    facts: Mapping[str, object],
    scheme_ids: Sequence[str] | None,
    known_schemes: Collection[str],
) -> dict[str, FactValue]:
    """Validated facts, or 422 with one error per field.

    Messages never contain the submitted value. An unknown key is not echoed either: it could be
    anything the caller typed."""
    values, issues = validate_facts(service.book.ruleset.facts, facts)
    errors = [
        {
            "loc": ["body", "facts", i.fact_id if i.code != "unknown_fact" else "?"],
            "msg": i.message,
            "type": i.code,
        }
        for i in issues
    ]
    errors += [
        {"loc": ["body", "scheme_ids", str(n)], "msg": "unknown scheme", "type": "unknown_scheme"}
        for n, scheme_id in enumerate(scheme_ids or ())
        if scheme_id not in known_schemes
    ]
    if errors:
        raise ProblemError(422, "validation-error", extensions={"errors": errors})
    return values


@router.get("/facts", responses={503: PROBLEMS[503]})
async def facts(request: Request, lang: Annotated[Lang, Query()] = "ta") -> FactsResponse:
    """Fact definitions with localized questions."""
    return eligibility.facts_response(get_service(request), lang)


@router.post("/eligibility/evaluate", responses=PROBLEMS)
async def evaluate(request: Request, response: Response, body: EvaluateRequest) -> EvaluateResponse:
    """Engine verdicts for every scheme (or ``scheme_ids``) and the next best questions."""
    request.state.lang = body.lang  # localizes errors raised below
    service = get_service(request)
    known = {r.scheme_id for r in service.book.ruleset.rules}
    values = checked_input(service, body.facts, body.scheme_ids, known)
    response.headers["Cache-Control"] = "no-store"  # personal facts: keep them out of any cache
    return eligibility.evaluate(
        service,
        values,
        scheme_ids=body.scheme_ids,
        as_of=body.as_of or eligibility.today_ist(),
        lang=body.lang,
        asked=body.asked,
        declined=body.declined,
    )
