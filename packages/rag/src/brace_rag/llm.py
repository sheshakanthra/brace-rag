"""The only door to an LLM: provider chain, disk cache, JSON replies.

Phase 04 needs it for offline rule drafting, which sends nothing but official document text. Phase
05 adds PII scrubbing, budgets and retries before any user text goes through here.

Every provider speaks the OpenAI chat-completions protocol (Gemini, Groq and Ollama all do).
"""

import hashlib
import json
import ssl
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Protocol

import httpx
import truststore
import yaml
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from brace_rag.yamlio import write_text_atomic

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GROQ_URL = "https://api.groq.com/openai/v1"
TIMEOUT_S = 180.0


class LLMError(RuntimeError):
    """No provider in the chain gave an answer. Messages never contain keys or prompts."""


class LLMSettings(BaseSettings):
    """Chains and keys from the environment and ``.env`` (documented in ``.env.example``)."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", frozen=True
    )

    draft_chain: str = ""
    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    ollama_base_url: str = "http://127.0.0.1:11434/v1"


@dataclass(frozen=True, slots=True)
class Prompt:
    """A versioned prompt file (``prompts/<name>.md``)."""

    name: str
    version: int
    text: str


def load_prompt(name: str) -> Prompt:
    """Read ``prompts/<name>.md``: YAML front matter with ``prompt_version``, then the text."""
    raw = files("brace_rag").joinpath(f"prompts/{name}.md").read_text("utf-8")
    _, front, text = raw.replace("\r\n", "\n").split("---\n", 2)
    return Prompt(name, int(yaml.safe_load(front)["prompt_version"]), text.strip())


class Provider(Protocol):
    """Sends one prompt to one model."""

    def complete(self, model: str, system: str, user: str) -> str:
        """The model's reply, expected to be a JSON object (raises :class:`LLMError`)."""
        ...


class OpenAICompatible:
    """A provider behind the OpenAI chat-completions protocol."""

    def __init__(
        self, base_url: str, api_key: SecretStr, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._key = api_key
        self._transport = transport

    def complete(self, model: str, system: str, user: str) -> str:
        """Ask for a JSON object at temperature 0."""
        body = {
            "model": model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        key = self._key.get_secret_value()
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        verify = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        try:
            with httpx.Client(
                timeout=TIMEOUT_S, verify=verify, transport=self._transport
            ) as client:
                reply = client.post(self._url, json=body, headers=headers)
                reply.raise_for_status()
                return str(reply.json()["choices"][0]["message"]["content"])
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"HTTP {exc.response.status_code}") from None
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(type(exc).__name__) from None


class FakeProvider:
    """Canned replies for tests, in order."""

    def __init__(self, *replies: str) -> None:
        self._replies = list(replies)
        self.prompts: list[str] = []

    def complete(self, model: str, system: str, user: str) -> str:  # noqa: ARG002
        """The next canned reply."""
        self.prompts.append(user)
        if not self._replies:
            raise LLMError("no canned reply left")
        return self._replies.pop(0)


@dataclass(frozen=True, slots=True)
class Link:
    """One ``provider:model`` step of a chain."""

    name: str
    model: str
    provider: Provider


def build_chain(spec: str, settings: LLMSettings) -> tuple[Link, ...]:
    """Parse ``provider:model,provider:model``. Steps without a key or a real model name (the
    ``<placeholders>`` of ``.env.example``) are left out."""
    chain: list[Link] = []
    for step in filter(None, (s.strip() for s in spec.split(","))):
        name, _, model = step.partition(":")
        if name == "gemini":
            url, key = GEMINI_URL, settings.gemini_api_key
        elif name == "groq":
            url, key = GROQ_URL, settings.groq_api_key
        elif name == "ollama":
            url, key = settings.ollama_base_url, SecretStr("")
        else:
            raise LLMError(f"unknown provider {name!r} in the chain")
        needs_key = name != "ollama" and not key.get_secret_value()
        if model and "<" not in model and not needs_key:
            chain.append(Link(name, model, OpenAICompatible(url, key)))
    return tuple(chain)


class LLM:
    """Tries each chain step in order and caches replies on disk."""

    def __init__(self, chain: tuple[Link, ...], cache_dir: Path | None = None) -> None:
        self._chain = chain
        self._cache = cache_dir

    @property
    def available(self) -> bool:
        """False when no provider is configured."""
        return bool(self._chain)

    def complete(self, prompt: Prompt, user: str) -> str:
        """The first provider's reply (raises :class:`LLMError` when all fail)."""
        failures: list[str] = []
        for link in self._chain:
            path = self._cache_path(link, prompt, user)
            if path is not None and path.exists():
                return str(json.loads(path.read_text(encoding="utf-8"))["reply"])
            try:
                reply = link.provider.complete(link.model, prompt.text, user)
            except LLMError as exc:
                failures.append(f"{link.name}: {exc}")
                continue
            if path is not None:
                record = {"model": link.model, "prompt": prompt.name, "reply": reply}
                write_text_atomic(path, json.dumps(record, ensure_ascii=False))
            return reply
        raise LLMError("; ".join(failures) or "no provider is configured")

    def _cache_path(self, link: Link, prompt: Prompt, user: str) -> Path | None:
        if self._cache is None:
            return None
        key = json.dumps([link.name, link.model, prompt.name, prompt.version, prompt.text, user])
        return self._cache / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.json"
