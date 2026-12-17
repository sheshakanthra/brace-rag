"""RFC 9457 ``application/problem+json`` errors with localized titles (ta / en)."""

from collections.abc import Mapping
from functools import cache
from http import HTTPStatus
from importlib.resources import files
from typing import Any, Literal, cast

import structlog
import yaml
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from brace_api.trace import TRACE_HEADER, accept_or_new

PROBLEM_BASE = "https://brace.example/problems"
PROBLEM_MEDIA_TYPE = "application/problem+json"
Lang = Literal["ta", "en"]
LANGS: tuple[Lang, ...] = ("ta", "en")

_SLUG_BY_STATUS = {
    400: "bad-request",
    404: "not-found",
    405: "method-not-allowed",
    413: "payload-too-large",
    422: "validation-error",
    429: "rate-limited",
    503: "service-unavailable",
    504: "timeout",
}

log = structlog.get_logger("brace.errors")


class ProblemError(Exception):
    """Typed application error, rendered as problem+json by one handler."""

    def __init__(
        self,
        status: int,
        slug: str,
        detail: str | None = None,
        *,
        extensions: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(slug)
        self.status = status
        self.slug = slug
        self.detail = detail
        self.extensions = extensions or {}
        self.headers = headers or {}


@cache
def error_titles(lang: Lang) -> dict[str, str]:
    """Load ``templates/errors.<lang>.yaml`` (slug -> title)."""
    text = files("brace_api").joinpath(f"templates/errors.{lang}.yaml").read_text("utf-8")
    data: dict[str, str] = yaml.safe_load(text)
    return data


def _requested_lang(request: Request) -> Lang | None:
    """``?lang=``, else the body's ``lang`` when the route has parsed one."""
    lang = request.query_params.get("lang") or getattr(request.state, "lang", None)
    return lang if lang in LANGS else None


def problem_body(
    request: Request, status: int, slug: str | None = None, detail: str | None = None
) -> dict[str, Any]:
    """A problem+json object that always carries the request's trace id."""
    slug = slug or _SLUG_BY_STATUS.get(status, "internal-error" if status >= 500 else "bad-request")
    trace_id = getattr(request.state, "trace_id", None) or accept_or_new(None)
    titles = error_titles("en")
    body: dict[str, Any] = {
        "type": f"{PROBLEM_BASE}/{slug}",
        "title": titles.get(slug) or HTTPStatus(status).phrase,
        "status": status,
        "trace_id": trace_id,
    }
    if detail:
        body["detail"] = detail
    lang = _requested_lang(request)
    if lang is not None and slug in error_titles(lang):
        body["title_localized"] = error_titles(lang)[slug]
    return body


def problem_response(
    request: Request,
    status: int,
    slug: str | None = None,
    detail: str | None = None,
    *,
    extensions: dict[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """:func:`problem_body` as a response."""
    body = problem_body(request, status, slug, detail) | (extensions or {})
    return JSONResponse(
        body,
        status_code=status,
        media_type=PROBLEM_MEDIA_TYPE,
        headers={**(headers or {}), TRACE_HEADER: body["trace_id"]},
    )


async def _problem_error(request: Request, exc: Exception) -> JSONResponse:
    err = cast(ProblemError, exc)  # Starlette dispatches by type; handlers are typed on Exception
    return problem_response(
        request, err.status, err.slug, err.detail, extensions=err.extensions, headers=err.headers
    )


async def _http_error(request: Request, exc: Exception) -> JSONResponse:
    err = cast(StarletteHTTPException, exc)
    detail = err.detail if isinstance(err.detail, str) else None
    if detail == HTTPStatus(err.status_code).phrase:
        detail = None
    return problem_response(request, err.status_code, detail=detail, headers=err.headers)


async def _validation_error(request: Request, exc: Exception) -> JSONResponse:
    err = cast(RequestValidationError, exc)
    # Never echo submitted input back (it may hold personal facts): location, message, type only.
    errors = [
        {"loc": [str(p) for p in e.get("loc", ())], "msg": e.get("msg", ""), "type": e.get("type")}
        for e in err.errors()
    ]
    return problem_response(request, 422, extensions={"errors": errors})


async def _unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    log.error("unhandled_exception", exc_type=type(exc).__name__)
    return problem_response(request, 500, "internal-error")


def register_error_handlers(app: FastAPI) -> None:
    """Map every error to problem+json in one place."""
    app.add_exception_handler(ProblemError, _problem_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _unhandled_error)
