"""One HTTP call to one model. Errors never contain keys, prompts or replies."""

import re
import ssl
from dataclasses import dataclass
from functools import cached_property
from typing import Any, Protocol

import httpx
import truststore
from pydantic import SecretStr

RETRYABLE_STATUS = frozenset({408, 409, 429, 500, 502, 503, 504})
# Overloaded or rate-limited: asking the same provider again soon rarely helps, the next one might.
FAILOVER_STATUS = frozenset({429, 503})
_RETRY_DELAY = re.compile(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"')  # Gemini puts it in the body


class LLMError(RuntimeError):
    """No provider in the chain gave an answer. Messages never contain keys or prompts."""


class ProviderError(LLMError):
    """One call failed. ``retryable``: the same call may work later. ``failover``: go to the next
    provider at once (HTTP 429 / 503 or a timeout), without trying this one again."""

    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
        retry_after: float | None = None,
        failover: bool = False,
    ) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.retry_after = retry_after
        self.failover = failover


@dataclass(frozen=True, slots=True)
class Call:
    """One chat completion request that must come back as a JSON object."""

    model: str
    system: str
    user: str
    temperature: float = 0.0
    timeout_s: float = 180.0


@dataclass(frozen=True, slots=True)
class Reply:
    """The model's text and its token counts (when the provider reports them)."""

    text: str
    tokens_in: int | None = None
    tokens_out: int | None = None


class Provider(Protocol):
    """Sends one prompt to one model."""

    def complete(self, call: Call) -> Reply:
        """The model's reply, expected to be a JSON object (raises :class:`ProviderError`)."""
        ...


@dataclass(frozen=True, slots=True)
class Link:
    """One ``provider:model`` step of a chain."""

    name: str
    model: str
    provider: Provider


def _retry_after(response: httpx.Response) -> float | None:
    """Seconds to wait, from the ``Retry-After`` header or Gemini's error body."""
    header = response.headers.get("retry-after", "")
    try:
        return max(0.0, float(header))
    except ValueError:
        found = _RETRY_DELAY.search(response.text)
        return float(found.group(1)) if found else None


class OpenAICompatible:
    """A provider behind the OpenAI chat-completions protocol."""

    def __init__(
        self,
        base_url: str,
        api_key: SecretStr,
        transport: httpx.BaseTransport | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._key = api_key
        self._transport = transport
        self._extra = extra or {}

    @cached_property
    def _client(self) -> httpx.Client:
        verify = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        return httpx.Client(verify=verify, transport=self._transport)

    def complete(self, call: Call) -> Reply:
        """Ask for a JSON object."""
        body = {
            "model": call.model,
            "temperature": call.temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": call.system},
                {"role": "user", "content": call.user},
            ],
            **self._extra,
        }
        key = self._key.get_secret_value()
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        try:
            response = self._client.post(
                self._url, json=body, headers=headers, timeout=call.timeout_s
            )
        except httpx.HTTPError as exc:  # timeouts and connection failures
            timed_out = isinstance(exc, httpx.TimeoutException)
            raise ProviderError(type(exc).__name__, retryable=True, failover=timed_out) from None
        if response.status_code != httpx.codes.OK:
            raise ProviderError(
                f"HTTP {response.status_code}",
                retryable=response.status_code in RETRYABLE_STATUS,
                retry_after=_retry_after(response),
                failover=response.status_code in FAILOVER_STATUS,
            )
        try:
            data = response.json()
            text = data["choices"][0]["message"]["content"]
            if not isinstance(text, str):
                raise ProviderError("empty reply", retryable=True)
            usage = data.get("usage") or {}
            return Reply(text, usage.get("prompt_tokens"), usage.get("completion_tokens"))
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ProviderError(type(exc).__name__) from None


class FakeProvider:
    """Canned replies for tests, in order. An exception in the list is raised instead."""

    def __init__(self, *replies: str | Exception) -> None:
        self._replies = list(replies)
        self.calls: list[Call] = []

    @property
    def prompts(self) -> list[str]:
        """The user text of every call so far."""
        return [c.user for c in self.calls]

    def complete(self, call: Call) -> Reply:
        """The next canned reply."""
        self.calls.append(call)
        if not self._replies:
            raise ProviderError("no canned reply left")
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Reply(reply, len(call.user), len(reply))
