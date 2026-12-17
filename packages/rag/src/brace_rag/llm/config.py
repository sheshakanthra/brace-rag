"""Chains, keys and budgets from the environment and ``.env`` (documented in ``.env.example``)."""

from collections.abc import Callable
from typing import Any, Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from brace_rag.llm.client import LLM, CallRecord, Patience
from brace_rag.llm.providers import Link, LLMError, LoadTestProvider, OpenAICompatible
from brace_rag.llm.store import LLMStore

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GROQ_URL = "https://api.groq.com/openai/v1"
# Both run "thinking" models. Our tasks are short and checked by code, so spend little on it.
LOW_EFFORT: dict[str, Any] = {"reasoning_effort": "low"}

Task = Literal["understand", "generate", "judge", "draft_rules"]


class LLMSettings(BaseSettings):
    """LLM configuration."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", frozen=True
    )

    llm_enabled: bool = True
    qu_chain: str = ""
    gen_chain: str = ""
    judge_chain: str = ""
    draft_chain: str = ""
    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    llm_budget_gemini_rpd: int = 200
    llm_budget_groq_rpd: int = 800
    llm_budget_ollama_rpd: int = 0
    llm_timeout_s: float = 20.0  # judge and rule drafting: nobody is waiting
    # A person is waiting for these two: after this long the next provider is tried.
    llm_timeout_understand_s: float = 6.0
    llm_timeout_generate_s: float = 8.0
    # true = Phase 05 behaviour: retry the same provider on 429/503/timeout (measurements only).
    llm_retry_same_provider: bool = False
    # Eval runs only (`brace eval full | calibrate`): seconds one question may wait for busy
    # providers, retrying with backoff, before the chain moves on. The API fails over at once.
    llm_eval_patience_s: float = 60.0

    def chain(self, task: Task) -> str:
        """The chain spec for ``task``."""
        specs: dict[Task, str] = {
            "understand": self.qu_chain,
            "generate": self.gen_chain,
            "judge": self.judge_chain,
            "draft_rules": self.draft_chain,
        }
        return specs[task]

    def timeout(self, task: Task) -> float:
        """Seconds per request for ``task``."""
        if task == "understand":
            return self.llm_timeout_understand_s
        if task == "generate":
            return self.llm_timeout_generate_s
        return self.llm_timeout_s

    def budgets(self) -> dict[str, int]:
        """Requests per day and provider (0 = unlimited)."""
        return {
            "gemini": self.llm_budget_gemini_rpd,
            "groq": self.llm_budget_groq_rpd,
            "ollama": self.llm_budget_ollama_rpd,
        }


def build_chain(spec: str, settings: LLMSettings) -> tuple[Link, ...]:
    """Parse ``provider:model,provider:model``. Steps without a key or a real model name (the
    ``<placeholders>`` of ``.env.example``) are left out."""
    chain: list[Link] = []
    for step in filter(None, (s.strip() for s in spec.split(","))):
        name, _, model = step.partition(":")
        extra = LOW_EFFORT
        if name == "loadtest":  # load tests only: `loadtest:<ms>` waits that long, no network
            chain.append(
                Link(name, f"{float(model or 0):g}ms", LoadTestProvider(float(model or 0)))
            )
            continue
        if name == "gemini":
            url, key = GEMINI_URL, settings.gemini_api_key
        elif name == "groq":
            url, key = GROQ_URL, settings.groq_api_key
        elif name == "ollama":
            url, key, extra = settings.ollama_base_url, SecretStr(""), {}
        else:
            raise LLMError(f"unknown provider {name!r} in the chain")
        needs_key = name != "ollama" and not key.get_secret_value()
        if model and "<" not in model and not needs_key:
            chain.append(Link(name, model, OpenAICompatible(url, key, extra=extra)))
    return tuple(chain)


def build_llm(
    task: Task,
    settings: LLMSettings,
    store: LLMStore | None = None,
    *,
    scope: str = "",
    max_wait_s: float = 5.0,
    cache: bool = True,
    read_cache: bool = True,
    patience: Patience | None = None,
    timeout_s: float | None = None,
    on_call: Callable[[CallRecord], None] | None = None,
) -> LLM:
    """The chain for ``task`` (empty when ``LLM_ENABLED=false``). ``patience`` and ``timeout_s``:
    eval runs (see :class:`Patience`); the default timeout is the task's."""
    chain = build_chain(settings.chain(task), settings) if settings.llm_enabled else ()
    return LLM(
        chain,
        store,
        budgets=settings.budgets(),
        scope=scope,
        timeout_s=settings.timeout(task) if timeout_s is None else timeout_s,
        max_wait_s=max_wait_s,
        cache=cache,
        read_cache=read_cache,
        retry_same_provider=settings.llm_retry_same_provider,
        patience=patience,
        on_call=on_call,
    )
