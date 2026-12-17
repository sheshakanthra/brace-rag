"""``POST /v1/ask``, ``/v1/ask/stream``, ``GET /v1/sources/{chunk_id}``, ``POST /v1/feedback``."""

import asyncio
import json
import re
from collections.abc import AsyncIterator
from pathlib import Path

import structlog
from fastapi import APIRouter, Depends, Request, Response
from sse_starlette import EventSourceResponse, ServerSentEvent

from brace_api import ask as rendering
from brace_api.eligibility import EligibilityService, today_ist
from brace_api.errors import ProblemError, problem_body
from brace_api.feedback import FeedbackStore
from brace_api.limits import InFlight, rate_limit
from brace_api.routes.eligibility import PROBLEMS, checked_input, get_service
from brace_api.runtime import AskRuntime
from brace_api.schemas import AskRequest, AskResponse, FeedbackRequest, LocalizedName, SourceOut
from brace_api.settings import Settings
from brace_rag.answer.pipeline import AskInput, Outcome, Stage
from brace_rag.answer.sources import make_source
from brace_rag.pii import scrub
from brace_rag.retrieve.hybrid import RetrievalUnavailableError

HEARTBEAT_S = 15
CHUNK_ID = re.compile(r"[0-9a-f]{16}")
ASK_PROBLEMS: dict[int | str, dict[str, object]] = {
    413: {"description": "Body over 16 KB (problem+json)"},
    422: PROBLEMS[422],
    429: {"description": "Rate limit (problem+json, Retry-After)"},
    503: {"description": "Starting up or overloaded (problem+json, Retry-After)"},
    504: {"description": "The question took longer than ASK_TIMEOUT_S (problem+json)"},
}

log = structlog.get_logger("brace.ask")
router = APIRouter(tags=["ask"])


def get_runtime(request: Request) -> AskRuntime:
    """The loaded index and models, or 503 while they load."""
    runtime: AskRuntime | None = request.app.state.ask
    if runtime is None:
        raise ProblemError(503, "not-ready", headers={"Retry-After": "30"})
    return runtime


def _prepare(
    request: Request, body: AskRequest
) -> tuple[AskInput, EligibilityService, AskRuntime, InFlight]:
    """Everything that can be refused before any work (or any event) starts."""
    request.state.lang = body.lang  # localizes errors raised below
    service = get_service(request)
    known = service.book.registry.ids()
    facts = checked_input(service, body.facts, body.scheme_ids, known)
    runtime = get_runtime(request)
    in_flight: InFlight = request.app.state.in_flight
    in_flight.check()
    question = AskInput(
        question=body.question,
        as_of=today_ist(),
        lang=body.lang,
        facts=facts,
        scheme_ids=tuple(body.scheme_ids or ()),
    )
    return question, service, runtime, in_flight


def _log(outcome: Outcome) -> None:
    """How the answer came about: codes, counts and timings, no text."""
    t = outcome.trace
    log.info(
        "ask",
        mode=outcome.mode,
        reason=outcome.reason,
        lang=outcome.lang,
        intent=t.intent,
        understood_by=t.understood_by,
        variants=t.variants,
        targets=len(t.targets),
        confidence=None if t.confidence is None else round(t.confidence, 3),
        guards_failed=[list(g) for g in t.guards],
        models=t.models,
        cached=t.cached,
        timings_ms=t.timings_ms,
    )


@router.post("/ask", responses=ASK_PROBLEMS, dependencies=[Depends(rate_limit("ask"))])
async def ask(request: Request, response: Response, body: AskRequest) -> AskResponse:
    """A grounded answer, the facts still needed, or an abstention with a reason."""
    question, service, runtime, in_flight = _prepare(request, body)
    settings: Settings = request.app.state.settings
    with in_flight.slot():
        try:
            async with asyncio.timeout(settings.ask_timeout_s):
                outcome = await runtime.pipeline.ask(question)
        except TimeoutError:
            raise ProblemError(504, "timeout") from None
        except RetrievalUnavailableError:
            raise _search_down() from None
    _log(outcome)
    response.headers["Cache-Control"] = "no-store"
    return rendering.to_response(outcome, service, runtime, request.state.trace_id)


@router.post(
    "/ask/stream",
    response_class=EventSourceResponse,
    responses={
        **ASK_PROBLEMS,
        200: {"description": "SSE: `progress` events, then `result` or `error`"},
        404: {"description": "Streaming is off; use /v1/ask (problem+json)"},
    },
    dependencies=[Depends(rate_limit("ask"))],
)
async def ask_stream(request: Request, body: AskRequest) -> EventSourceResponse:
    """The same as ``/v1/ask``, with progress events on the way."""
    settings: Settings = request.app.state.settings
    if not settings.streaming_enabled:
        raise ProblemError(404, "not-found")
    question, service, runtime, in_flight = _prepare(request, body)
    lang = body.lang or "ta"

    async def events() -> AsyncIterator[ServerSentEvent]:
        stages: asyncio.Queue[Stage | None] = asyncio.Queue()
        try:
            with in_flight.slot():
                task = asyncio.create_task(runtime.pipeline.ask(question, stages.put_nowait))
                task.add_done_callback(lambda _: stages.put_nowait(None))
                deadline = asyncio.get_running_loop().time() + settings.ask_timeout_s
                try:
                    while (stage := await _next(stages, deadline)) is not None:
                        message = rendering.stage_message(stage, lang)
                        yield _event("progress", {"stage": stage, "message": message})
                    outcome = task.result()
                finally:
                    task.cancel()
            _log(outcome)
            result = rendering.to_response(outcome, service, runtime, request.state.trace_id)
            yield _event("result", result.model_dump(mode="json"))
        except ProblemError as exc:
            yield _event("error", problem_body(request, exc.status, exc.slug))
        except RetrievalUnavailableError:
            down = _search_down()
            yield _event("error", problem_body(request, down.status, down.slug))
        except Exception as exc:
            log.error("ask_stream_failed", exc_type=type(exc).__name__)
            yield _event("error", problem_body(request, 500, "internal-error"))

    return EventSourceResponse(
        events(),
        ping=HEARTBEAT_S,
        ping_message_factory=lambda: ServerSentEvent(comment="ping", sep="\n"),
        headers={"Cache-Control": "no-store", **request.state.rate_headers},
        sep="\n",
    )


def _search_down() -> ProblemError:
    """The vector store is down: a friendly 503 (the wizard still works), logged without content."""
    log.warning("ask_search_unavailable")
    return ProblemError(503, "service-unavailable", headers={"Retry-After": "30"})


async def _next(stages: asyncio.Queue[Stage | None], deadline: float) -> Stage | None:
    """The next stage, or 504 once the question's time is up."""
    left = deadline - asyncio.get_running_loop().time()
    try:
        async with asyncio.timeout(max(left, 0)):
            return await stages.get()
    except TimeoutError:
        raise ProblemError(504, "timeout") from None


def _event(name: str, data: object) -> ServerSentEvent:
    return ServerSentEvent(event=name, data=json.dumps(data, ensure_ascii=False), sep="\n")


@router.get(
    "/sources/{chunk_id}",
    responses={
        404: {"description": "Unknown chunk (problem+json)"},
        429: ASK_PROBLEMS[429],
        503: ASK_PROBLEMS[503],
    },
    dependencies=[Depends(rate_limit("sources"))],
)
async def source(request: Request, chunk_id: str) -> SourceOut:
    """One chunk of an official document."""
    service, runtime = get_service(request), get_runtime(request)
    payload = None
    if CHUNK_ID.fullmatch(chunk_id):
        payload = await asyncio.to_thread(runtime.find_chunk, chunk_id)
    if payload is None:
        raise ProblemError(404, "not-found")
    s = make_source(1, payload, service.docs)
    title = LocalizedName(en=s.title, ta=s.doc.title.ta if s.doc else None)
    return SourceOut(
        chunk_id=s.chunk_id,
        doc_id=s.doc_id,
        title=title,
        published_on=s.published_on,
        page_start=s.page_start,
        page_end=s.page_end,
        section=s.section,
        text=s.text,
        source_url=s.doc.source_url if s.doc else None,
        page_url=s.page_url,
    )


@router.post(
    "/feedback",
    status_code=204,
    responses={422: {"description": "Invalid body (problem+json)"}, 429: ASK_PROBLEMS[429]},
    dependencies=[Depends(rate_limit("feedback"))],
)
async def feedback(request: Request, body: FeedbackRequest) -> None:
    """Was an answer helpful? The comment is PII-scrubbed before it is stored."""
    settings: Settings = request.app.state.settings
    store = FeedbackStore(Path(settings.sqlite_path))
    comment = scrub(body.comment) if body.comment else None
    # STORE_QUESTION_TEXT=false (the default): a shared question is dropped unread.
    shared = body.question if settings.store_question_text else None
    question = scrub(shared) if shared else None
    await asyncio.to_thread(store.add, body.trace_id, body.helpful, body.reason, comment, question)
