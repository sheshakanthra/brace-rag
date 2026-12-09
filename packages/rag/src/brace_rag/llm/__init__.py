"""The only door to an LLM (docs/05-RAG-PIPELINE.md §12): chains, retries, budgets, cache, JSON.

Every provider speaks the OpenAI chat-completions protocol (Gemini, Groq and Ollama all do). Text
written by a user must be PII-scrubbed (:mod:`brace_rag.pii`) before it reaches this package.
"""

from brace_rag.llm.client import LLM, CallRecord, Completion, Patience
from brace_rag.llm.config import LLMSettings, Task, build_chain, build_llm
from brace_rag.llm.prompts import Prompt, load_prompt
from brace_rag.llm.providers import (
    Call,
    FakeProvider,
    Link,
    LLMError,
    OpenAICompatible,
    Provider,
    ProviderError,
    Reply,
)
from brace_rag.llm.store import LLMStore

__all__ = [
    "LLM",
    "Call",
    "CallRecord",
    "Completion",
    "FakeProvider",
    "LLMError",
    "LLMSettings",
    "LLMStore",
    "Link",
    "OpenAICompatible",
    "Patience",
    "Prompt",
    "Provider",
    "ProviderError",
    "Reply",
    "Task",
    "build_chain",
    "build_llm",
    "load_prompt",
]
