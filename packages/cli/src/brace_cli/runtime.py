"""Model and store wiring shared by ``brace index``, ``brace search`` and ``brace eval``.

Model constructors are module-level factories so tests can swap in the fake embedder and reranker
without downloading anything.
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer
from qdrant_client import QdrantClient

from brace_cli.paths import RepoPaths
from brace_rag.index.embed import DEFAULT_MODEL, Embedder
from brace_rag.index.qdrant_store import open_client
from brace_rag.llm import LLM, CallRecord, LLMSettings, LLMStore, Patience, Task, build_llm
from brace_rag.retrieve.rerank import DEFAULT_RERANKER, Reranker

QdrantUrlOption = Annotated[
    str | None,
    typer.Option(
        "--qdrant-url",
        envvar="QDRANT_URL",
        help="Qdrant server URL (server mode). Empty: embedded mode at --qdrant-path.",
    ),
]
QdrantPathOption = Annotated[
    Path | None,
    typer.Option(
        "--qdrant-path",
        envvar="QDRANT_PATH",
        help="Embedded Qdrant folder (default: var/qdrant).",
    ),
]
ModelOption = Annotated[
    str, typer.Option("--model", envvar="EMBED_MODEL", help="Embedding model id.")
]
RerankerOption = Annotated[
    str, typer.Option("--reranker", envvar="RERANK_MODEL", help="Reranker model id.")
]
RerankOption = Annotated[
    bool,
    typer.Option(
        "--rerank/--no-rerank",
        help="Rerank with the cross-encoder. Off by default, as in production (ADR-025).",
    ),
]


def make_embedder(model_id: str = DEFAULT_MODEL) -> Embedder:  # pragma: no cover - loads a model
    """The embedder for ``model_id`` (bge-m3 via FlagEmbedding; others dense-only)."""
    from brace_rag.index.embed import BGEM3Embedder, DenseSTEmbedder

    if "bge-m3" in model_id.lower():
        return BGEM3Embedder(model_id)
    return DenseSTEmbedder(model_id)


def make_reranker(model_id: str = DEFAULT_RERANKER) -> Reranker:  # pragma: no cover - loads a model
    """The reranker for ``model_id``; ``onnx:<dir>`` loads an ONNX int8 export (Phase 08.7)."""
    from brace_rag.retrieve.rerank import BGEReranker, CrossEncoderReranker, OnnxReranker

    if model_id.startswith("onnx:"):
        return OnnxReranker(model_id.removeprefix("onnx:"))
    if "bge-reranker" in model_id.lower():
        return BGEReranker(model_id)
    return CrossEncoderReranker(model_id)


def make_llm(  # pragma: no cover - real providers
    task: Task,
    paths: RepoPaths,
    *,
    scope: str = "",
    fresh: bool = False,
    patience: Patience | None = None,
    timeout_s: float | None = None,
    on_call: Callable[[CallRecord], None] | None = None,
) -> LLM:
    """The real chain for ``task``. Replies are cached for good. ``fresh``: ask anyway (and
    store the reply), to measure latency. ``patience`` / ``timeout_s``: the eval policy."""
    store = LLMStore(paths.root / "eval" / "cache" / "llm.sqlite")
    return build_llm(
        task,
        LLMSettings(),
        store,
        scope=scope,
        max_wait_s=65,
        read_cache=not fresh,
        patience=patience,
        timeout_s=timeout_s,
        on_call=on_call,
    )


@contextmanager
def client_for(paths: RepoPaths, url: str | None, path: Path | None) -> Iterator[QdrantClient]:
    """Server client when ``url`` is set, else embedded at ``path`` (default ``var/qdrant``)."""
    url = url or None
    where = url or str(path or paths.qdrant_path)
    typer.echo(f"qdrant: {'server' if url else 'embedded'} {where}", err=True)
    with open_client(url=url, path=None if url else (path or paths.qdrant_path)) as client:
        yield client


def hf_offline_hint() -> str:
    """Where models are cached (for messages)."""
    return os.environ.get("HF_HOME") or str(Path.home() / ".cache" / "huggingface")
