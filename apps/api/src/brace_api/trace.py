"""Trace ids: one per request, returned as ``X-Trace-Id`` and bound into every log line."""

import re
import secrets
import time

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

TRACE_HEADER = "X-Trace-Id"
_VALID_INCOMING = re.compile(r"[A-Za-z0-9._-]{8,64}")
_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"

log = structlog.get_logger("brace.http")


def new_trace_id(now_ms: int | None = None) -> str:
    """Return a 26-char ULID (48-bit ms timestamp + 80 random bits, Crockford base32).

    Lexicographically sortable by time, which keeps log searches simple.
    """
    ts = int(time.time() * 1000) if now_ms is None else now_ms
    value = (ts << 80) | secrets.randbits(80)
    return "".join(_CROCKFORD[(value >> shift) & 31] for shift in range(125, -1, -5))


def route_template(scope: Scope) -> str:
    """Return the matched route template (``/v1/schemes/{scheme_id}``), never the raw path.

    Routes from ``include_router(prefix=...)`` report a path relative to their router, so the static
    prefix is recovered from the request path: the longest tail that the route's regex matches.
    """
    route = scope.get("route")
    template: str | None = getattr(route, "path", None)
    regex: re.Pattern[str] | None = getattr(route, "path_regex", None)
    if template is None or regex is None:
        return "<unmatched>"
    path: str = scope.get("path", "")
    for i, char in enumerate(path):
        if char == "/" and regex.fullmatch(path[i:]):
            return path[:i] + template
    return template


def accept_or_new(incoming: str | None) -> str:
    """Reuse a well-formed incoming trace id, otherwise mint a new one."""
    if incoming and _VALID_INCOMING.fullmatch(incoming):
        return incoming
    return new_trace_id()


class TraceMiddleware:
    """Pure ASGI middleware (safe for SSE): trace id, response header, one access log line."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Handle one ASGI connection."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        trace_id = accept_or_new(Headers(scope=scope).get(TRACE_HEADER))
        scope.setdefault("state", {})["trace_id"] = trace_id
        status = 500
        start = time.perf_counter()

        async def send_with_trace(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                if TRACE_HEADER not in headers:
                    headers.append(TRACE_HEADER, trace_id)
            await send(message)

        with structlog.contextvars.bound_contextvars(trace_id=trace_id):
            try:
                await self.app(scope, receive, send_with_trace)
            finally:
                # Route template only (e.g. /v1/schemes/{scheme_id}); never the query string.
                log.info(
                    "request",
                    method=scope["method"],
                    route=route_template(scope),
                    status=status,
                    duration_ms=round((time.perf_counter() - start) * 1000, 1),
                )
