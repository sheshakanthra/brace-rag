"""A chain of models behind one call: cache, budget, circuit breaker, retries, JSON repair."""

import copy
import hashlib
import json
import random
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ValidationError

from brace_rag.llm.prompts import Prompt
from brace_rag.llm.providers import Call, Link, LLMError, ProviderError, Reply
from brace_rag.llm.store import LLMStore

MAX_TRIES = 2
BACKOFF_S = 0.5
PATIENT_BACKOFF_S = 2.0  # eval runs: 2, 4, 8, 16 s ... while the question's patience lasts
BREAKER_FAILURES = 3
BREAKER_COOLDOWN_S = 60.0
MAX_REPORTED_ERRORS = 8

Outcome = Literal["ok", "cached", "error", "invalid"]


@dataclass(frozen=True, slots=True)
class CallRecord:
    """What gets logged about a call. Never any content."""

    provider: str
    model: str
    prompt: str  # name@version
    outcome: Outcome
    latency_ms: float = 0.0
    tokens_in: int | None = None
    tokens_out: int | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class Completion[T]:
    """A validated reply and where it came from."""

    value: T
    provider: str
    model: str
    cached: bool


class _InvalidReplyError(Exception):
    """The reply does not fit. ``problems`` go back to the model once."""

    def __init__(self, problems: str) -> None:
        super().__init__("invalid reply")
        self.problems = problems


@dataclass(slots=True)
class Patience:
    """Eval runs only: how long one question may wait for busy providers (HTTP 429 / 503,
    timeouts, server errors) before the chain moves on. Call :meth:`start` before each question;
    every LLM sharing this object draws on the same deadline. The live API never uses it: there a
    person is waiting, so it fails over at once."""

    budget_s: float
    clock: Callable[[], float] = time.monotonic
    deadline: float = 0.0

    def start(self) -> None:
        """A new question: the full budget again."""
        self.deadline = self.clock() + self.budget_s

    def allows(self, wait: float) -> bool:
        """True when waiting ``wait`` seconds still ends before the deadline."""
        return self.clock() + wait <= self.deadline


@dataclass(slots=True)
class _Breaker:
    failures: int = 0
    open_until: float = 0.0


@dataclass(slots=True)
class _State:
    lock: threading.Lock = field(default_factory=threading.Lock)
    breakers: dict[tuple[str, str], _Breaker] = field(default_factory=dict)


def model_family(model: str) -> str:
    """The family a model belongs to, so a judge never grades its own kind: ``gemini``,
    ``gpt-oss``, ``qwen``, ``llama`` …, else the model id itself."""
    name = model.rsplit("/", 1)[-1].casefold()
    for family in ("gemini", "gemma", "gpt-oss", "qwen", "llama", "mistral", "deepseek"):
        if family in name:
            return family
    return name


def extract_json(text: str) -> object:
    """The JSON object in ``text``, tolerating code fences and stray prose around it."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise _InvalidReplyError("the reply is not a JSON object")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise _InvalidReplyError(f"the reply is not valid JSON: {exc.msg}") from None


def _validated[T: BaseModel](schema: type[T], text: str) -> T:
    try:
        return schema.model_validate(extract_json(text))
    except ValidationError as exc:
        # include_input=False: the reply may quote the user.
        errors = exc.errors(include_input=False, include_url=False)[:MAX_REPORTED_ERRORS]
        lines = [f"- {'.'.join(str(p) for p in e['loc']) or 'reply'}: {e['msg']}" for e in errors]
        raise _InvalidReplyError("\n".join(lines)) from None


class LLM:
    """Tries each chain step in order. Thread-safe."""

    def __init__(
        self,
        chain: tuple[Link, ...],
        store: LLMStore | None = None,
        *,
        budgets: Mapping[str, int] | None = None,
        scope: str = "",
        timeout_s: float = 180.0,
        max_wait_s: float = 5.0,
        cache: bool = True,
        read_cache: bool = True,
        retry_same_provider: bool = False,
        patience: Patience | None = None,
        on_call: Callable[[CallRecord], None] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """``scope`` is part of every cache key (prod: corpus and rules versions). ``max_wait_s``:
        a provider that asks us to wait longer is skipped instead. ``cache=False`` stores no
        replies, only the daily counters; ``read_cache=False`` still stores them but always asks
        (for latency runs). A rate limit (429), an overload (503) or a timeout moves on to the next
        provider at once; ``retry_same_provider=True`` asks the same one again first (the Phase 05
        behaviour, kept for before/after measurements). ``patience`` (eval runs) instead retries
        the same provider with backoff while the question's :class:`Patience` lasts, and the
        circuit breaker stays out of it."""
        self._chain = chain
        self._store = store or LLMStore()
        self._budgets = budgets or {}
        self._scope = scope
        self._timeout = timeout_s
        self._max_wait = max_wait_s
        self._cache = cache
        self._read_cache = read_cache
        self._retry_same = retry_same_provider
        self._patience = patience
        self._on_call = on_call
        self._sleep = sleep
        self._clock = clock
        self._state = _State()

    @property
    def available(self) -> bool:
        """False when no provider is configured."""
        return bool(self._chain)

    @property
    def primary(self) -> str:
        """``provider:model`` of the first step ("none" without one)."""
        return f"{self._chain[0].name}:{self._chain[0].model}" if self._chain else "none"

    @property
    def families(self) -> tuple[str, ...]:
        """:func:`model_family` of every step, in order."""
        return tuple(model_family(link.model) for link in self._chain)

    def excluding(self, family: str) -> "LLM":
        """The same chain without the steps of ``family`` (shares cache, budgets and breakers)."""
        other = copy.copy(self)
        other._chain = tuple(link for link in self._chain if model_family(link.model) != family)
        return other

    def complete(self, prompt: Prompt, user: str) -> str:
        """The first provider's reply as text (raises :class:`LLMError` when all fail)."""
        return self._run(prompt, user, lambda text: text, "", 0.0).value

    def complete_json[T: BaseModel](
        self, prompt: Prompt, user: str, schema: type[T], *, temperature: float = 0.0
    ) -> Completion[T]:
        """A validated reply. A reply that does not fit is repaired once, then the next provider is
        tried. Raises :class:`LLMError` when all fail."""
        shape = json.dumps(schema.model_json_schema(), sort_keys=True)
        return self._run(prompt, user, lambda text: _validated(schema, text), shape, temperature)

    # ------------------------------------------------------------------ one request
    def _run[T](
        self,
        prompt: Prompt,
        user: str,
        parse: Callable[[str], T],
        shape: str,
        temperature: float,
    ) -> Completion[T]:
        failures: list[str] = []
        for link in self._chain:
            key = self._key(link, prompt, user, shape, temperature)
            cached = self._store.get(key) if self._cache and self._read_cache else None
            if cached is not None:
                try:
                    value = parse(cached)
                except _InvalidReplyError:
                    pass  # written by an older schema: ask again
                else:
                    self._record(link, prompt, "cached")
                    return Completion(value, link.name, link.model, cached=True)
            call = Call(link.model, prompt.text, user, temperature, self._timeout)
            try:
                value, text = self._ask(link, prompt, call, parse)
            except LLMError as exc:
                failures.append(f"{link.name}: {exc}")
                continue
            if self._cache:
                self._store.put(key, text)
            return Completion(value, link.name, link.model, cached=False)
        raise LLMError("; ".join(failures) or "no provider is configured")

    def _ask[T](
        self, link: Link, prompt: Prompt, call: Call, parse: Callable[[str], T]
    ) -> tuple[T, str]:
        """One validated reply from one provider, with one repair attempt."""
        text = self._send(link, prompt, call).text
        try:
            return parse(text), text
        except _InvalidReplyError as exc:
            problems = exc.problems
        self._record(link, prompt, "invalid")
        again = (
            f"{call.user}\n\nYour last reply was rejected:\n{problems}\n"
            "Reply again with one corrected JSON object and nothing else."
        )
        text = self._send(
            link, prompt, Call(call.model, call.system, again, call.temperature, call.timeout_s)
        ).text
        try:
            return parse(text), text
        except _InvalidReplyError:
            self._record(link, prompt, "invalid")
            raise LLMError("invalid reply") from None

    def _send(self, link: Link, prompt: Prompt, call: Call) -> Reply:
        """One reply. Server errors are retried once on the same provider; rate limits, overloads
        and timeouts go straight to the next provider (unless ``retry_same_provider``)."""
        if self._patience is not None:
            return self._send_patiently(link, prompt, call, self._patience)
        error = ProviderError("circuit open")
        for attempt in range(MAX_TRIES):
            if self._is_open(link):
                raise error
            if not self._store.spend(link.name, self._budgets.get(link.name, 0)):
                raise ProviderError("daily budget used up")
            start = self._clock()
            try:
                reply = link.provider.complete(call)
            except ProviderError as exc:
                error = exc
                self._record(link, prompt, "error", start=start, error=str(exc))
                if exc.failover and not self._retry_same:
                    # A stated wait keeps the next requests away from this provider meanwhile.
                    self._failed(link, pause=exc.retry_after or 0.0)
                    raise
                # Jitter keeps parallel requests from retrying in step.
                wait = BACKOFF_S * 2**attempt * (0.5 + random.random())  # noqa: S311
                wait = max(wait, exc.retry_after or 0.0)
                self._failed(link, pause=wait if wait > self._max_wait else 0.0)
                if not exc.retryable or wait > self._max_wait or attempt + 1 == MAX_TRIES:
                    raise
                self._sleep(wait)
                continue
            self._succeeded(link)
            self._record(link, prompt, "ok", start=start, reply=reply)
            return reply
        raise error  # pragma: no cover - the loop always returns or raises

    def _send_patiently(self, link: Link, prompt: Prompt, call: Call, patience: Patience) -> Reply:
        """Eval runs: ask the same provider again after 2, 4, 8 … s (or its stated wait) while the
        question's patience lasts, then let the chain move on."""
        attempt = 0
        while True:
            if not self._store.spend(link.name, self._budgets.get(link.name, 0)):
                raise ProviderError("daily budget used up")
            start = self._clock()
            try:
                reply = link.provider.complete(call)
            except ProviderError as exc:
                self._record(link, prompt, "error", start=start, error=str(exc))
                wait = max(PATIENT_BACKOFF_S * 2**attempt, exc.retry_after or 0.0)
                if not (exc.retryable or exc.failover) or not patience.allows(wait):
                    raise
                self._sleep(wait)
                attempt += 1
                continue
            self._record(link, prompt, "ok", start=start, reply=reply)
            return reply

    # ------------------------------------------------------------------ circuit breaker
    def _breaker(self, link: Link) -> _Breaker:
        return self._state.breakers.setdefault((link.name, link.model), _Breaker())

    def _is_open(self, link: Link) -> bool:
        with self._state.lock:
            return self._clock() < self._breaker(link).open_until

    def _failed(self, link: Link, pause: float) -> None:
        with self._state.lock:
            b = self._breaker(link)
            b.failures += 1
            if b.failures >= BREAKER_FAILURES:
                pause = max(pause, BREAKER_COOLDOWN_S)
                b.failures = 0
            if pause:
                b.open_until = max(b.open_until, self._clock() + pause)

    def _succeeded(self, link: Link) -> None:
        with self._state.lock:
            self._breaker(link).failures = 0

    # ------------------------------------------------------------------ bookkeeping
    def _key(self, link: Link, prompt: Prompt, user: str, shape: str, temperature: float) -> str:
        parts = [link.name, link.model, f"{prompt.name}@{prompt.version}", prompt.text, user]
        blob = json.dumps([*parts, shape, temperature, self._scope])
        return hashlib.sha256(blob.encode()).hexdigest()

    def _record(
        self,
        link: Link,
        prompt: Prompt,
        outcome: Outcome,
        *,
        start: float | None = None,
        reply: Reply | None = None,
        error: str | None = None,
    ) -> None:
        if self._on_call is None:
            return
        self._on_call(
            CallRecord(
                provider=link.name,
                model=link.model,
                prompt=f"{prompt.name}@{prompt.version}",
                outcome=outcome,
                latency_ms=0.0 if start is None else round((self._clock() - start) * 1000, 1),
                tokens_in=None if reply is None else reply.tokens_in,
                tokens_out=None if reply is None else reply.tokens_out,
                error=error,
            )
        )
