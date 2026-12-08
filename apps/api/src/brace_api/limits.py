"""Request limits: per-IP rate limits, body size and the number of questions in flight.

Everything is in memory and nothing links an IP address to content (docs/09 §1). One API process is
assumed; several would each count for themselves.
"""

import math
import time
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from typing import Literal

from fastapi import Request, Response
from limits import RateLimitItem, parse_many
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from brace_api.errors import ProblemError, problem_response
from brace_api.settings import Settings

Bucket = Literal["default", "ask", "sources", "feedback"]


class RateLimiter:
    """Moving-window limits per bucket and IP address."""

    def __init__(self, settings: Settings) -> None:
        self._storage = MemoryStorage()
        self._strategy = MovingWindowRateLimiter(self._storage)
        specs: dict[Bucket, str] = {
            "default": settings.rate_limit_default,
            "ask": settings.rate_limit_ask,
            "sources": settings.rate_limit_sources,
            "feedback": settings.rate_limit_feedback,
        }
        self._items: dict[Bucket, list[RateLimitItem]] = {
            bucket: parse_many(spec) for bucket, spec in specs.items()
        }

    def hit(self, bucket: Bucket, ip: str) -> dict[str, str]:
        """Count one request and return the rate-limit headers, or raise 429. A refused request is
        not counted."""
        items = self._items[bucket]
        for item in items:
            if not self._strategy.test(item, bucket, ip):
                reset = self._strategy.get_window_stats(item, bucket, ip).reset_time
                wait = max(1, math.ceil(reset - time.time()))
                raise ProblemError(
                    429,
                    "rate-limited",
                    detail=f"Try again in {wait} seconds.",
                    headers={"Retry-After": str(wait), **self._headers(item, 0, wait)},
                )
        for item in items:
            self._strategy.hit(item, bucket, ip)
        # Report the limit that is closest to running out.
        stats = {item: self._strategy.get_window_stats(item, bucket, ip) for item in items}
        tightest = min(items, key=lambda i: stats[i].remaining)
        left = stats[tightest]
        wait = max(0, math.ceil(left.reset_time - time.time()))
        return self._headers(tightest, left.remaining, wait)

    @staticmethod
    def _headers(item: RateLimitItem, remaining: int, reset_s: int) -> dict[str, str]:
        return {
            "X-RateLimit-Limit": str(item.amount),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(reset_s),
        }


def rate_limit(bucket: Bucket) -> Callable[[Request, Response], Awaitable[None]]:
    """A route dependency that applies ``bucket``'s limit."""

    async def check(request: Request, response: Response) -> None:
        limiter: RateLimiter = request.app.state.rate_limiter
        ip = request.client.host if request.client else "unknown"
        headers = limiter.hit(bucket, ip)
        request.state.rate_headers = headers  # for routes that build their own response
        response.headers.update(headers)

    return check


class InFlight:
    """At most ``limit`` questions at a time. Used from the event loop only."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._now = 0

    def check(self) -> None:
        """Raise 503 when full."""
        if self._now >= self._limit:
            raise ProblemError(503, "service-unavailable", headers={"Retry-After": "5"})

    @contextmanager
    def slot(self) -> Iterator[None]:
        """Take a place (503 when full) and give it back."""
        self.check()
        self._now += 1
        try:
            yield
        finally:
            self._now -= 1


class BodyLimitMiddleware:
    """Refuse request bodies over ``max_bytes`` with 413, whatever Content-Length says."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self._max = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Handle one ASGI connection."""
        headers = Headers(scope=scope) if scope["type"] == "http" else Headers()
        if "content-length" not in headers and "transfer-encoding" not in headers:
            await self.app(scope, receive, send)
            return
        length = headers.get("content-length", "")
        if length.isdecimal() and int(length) > self._max:
            await self._refuse(scope, receive, send)
            return
        body = b""
        more = True
        while more:
            message = await receive()
            if message["type"] != "http.request":  # the client left
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)
            if len(body) > self._max:
                await self._refuse(scope, receive, send)
                return
        sent = False

        async def replay() -> Message:
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send)

    @staticmethod
    async def _refuse(scope: Scope, receive: Receive, send: Send) -> None:
        response = problem_response(Request(scope), 413)
        await response(scope, receive, send)
