"""What ``/v1/ask`` needs: the index, the embedding model and the LLM chains.

Loading takes a while (the model), so it happens in the background: until it is done ``/readyz`` and
``/v1/ask`` answer 503, and the wizard already works.
"""

import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import structlog
from fastapi import FastAPI

from brace_api.eligibility import EligibilityService
from brace_api.settings import Settings
from brace_rag.answer.coverage import corpus_coverage, thin_in_corpus
from brace_rag.answer.pipeline import AnswerPipeline
from brace_rag.answer.resolve import SchemeResolver
from brace_rag.config import load_lexicons, load_thresholds
from brace_rag.index.artifact import META, sync_artifact
from brace_rag.index.qdrant_store import (
    alias_target,
    open_client,
    point_id,
    scroll_all,
    version_from_name,
)
from brace_rag.llm import CallRecord, LLMSettings, LLMStore, build_llm
from brace_rag.retrieve.hybrid import Retriever

RETRY_S = 30.0
LLM_CACHE_DAYS = 7

log = structlog.get_logger("brace.runtime")


class IndexMissingError(RuntimeError):
    """Qdrant has no collection behind the alias yet."""


@dataclass(frozen=True, slots=True)
class AskRuntime:
    """Loaded once."""

    pipeline: AnswerPipeline
    find_chunk: Callable[[str], dict[str, Any] | None]
    index: str
    close: Callable[[], None] = lambda: None
    purge_cache: Callable[[], int] = lambda: 0  # drop cached LLM replies older than 7 days


def log_llm_call(record: CallRecord) -> None:
    """Metadata of one LLM call. A ``CallRecord`` holds no content."""
    log.info(
        "llm_call",
        provider=record.provider,
        model=record.model,
        prompt=record.prompt,
        outcome=record.outcome,
        latency_ms=record.latency_ms,
        tokens_in=record.tokens_in,
        tokens_out=record.tokens_out,
        error=record.error,
    )


def load_runtime(  # pragma: no cover - loads the embedding model
    settings: Settings, service: EligibilityService
) -> AskRuntime:
    """Open the index, load the model and build the chains. Blocking."""
    from brace_rag.index.embed import BGEM3Embedder

    with ExitStack() as stack:
        path = Path(settings.qdrant_path) if settings.qdrant_path else None
        client = stack.enter_context(open_client(url=settings.qdrant_url, path=path))
        artifact = Path(settings.index_dir) if settings.index_dir else None
        if artifact is not None and (artifact / META).is_file():
            # docs/10 §6: a deploy that ships a new data/index makes the server load it and swap
            # the alias (blue/green); with the same artifact this is a no-op.
            loaded = sync_artifact(client, artifact, settings.qdrant_alias)
            log.info("index_synced", loaded=loaded)
        index = alias_target(client, settings.qdrant_alias)
        if index is None:
            raise IndexMissingError(f"no index behind the alias {settings.qdrant_alias!r}")
        corpus = version_from_name(index)
        embedder = BGEM3Embedder(settings.embed_model)
        embedder.encode_query("warm up")

        llm_settings = LLMSettings()
        store = LLMStore(Path(settings.sqlite_path))
        stack.callback(store.close)
        store.purge(LLM_CACHE_DAYS)
        scope = f"{corpus}|{service.book.ruleset.version}"
        # A reply to `understand` restates the question, so it is not written to disk.
        understand_llm = build_llm(
            "understand", llm_settings, store, cache=False, on_call=log_llm_call
        )
        generate_llm = build_llm("generate", llm_settings, store, scope=scope, on_call=log_llm_call)
        for task, llm in (("understand", understand_llm), ("generate", generate_llm)):
            if not llm.available:
                log.warning("llm_chain_empty", task=task)

        def find_chunk(chunk_id: str) -> dict[str, Any] | None:
            found = client.retrieve(settings.qdrant_alias, ids=[point_id(chunk_id)])
            return dict(found[0].payload or {}) if found else None

        thresholds = load_thresholds(Path(settings.thresholds_path))
        inference = ThreadPoolExecutor(settings.inference_workers, thread_name_prefix="inference")
        stack.callback(inference.shutdown, cancel_futures=True)
        coverage = corpus_coverage(
            (r.payload or {} for r in scroll_all(client, index)),
            SchemeResolver(service.book.registry),
        )
        thin = thin_in_corpus(coverage, thresholds.generation.thin_scheme_tokens)
        log.info("thin_schemes", schemes=sorted(thin))
        pipeline = AnswerPipeline(
            book=service.book,
            docs=service.docs,
            retriever=Retriever(
                client, embedder, thresholds.retrieval, collection=settings.qdrant_alias
            ),
            understand_llm=understand_llm,
            generate_llm=generate_llm,
            thresholds=thresholds,
            lexicons=load_lexicons(Path(settings.thresholds_path).parent),
            corpus_version=corpus,
            thin_schemes=thin,
            executor=inference,
        )
        return AskRuntime(
            pipeline,
            find_chunk,
            index,
            close=stack.pop_all().close,
            purge_cache=lambda: store.purge(LLM_CACHE_DAYS),
        )
    raise AssertionError("unreachable")


async def keep_loading(
    app: FastAPI, load: Callable[[Settings, EligibilityService], AskRuntime] = load_runtime
) -> None:
    """Load in a thread; on failure (Qdrant still starting) try again later."""
    while app.state.ask is None:
        try:
            app.state.ask = await asyncio.to_thread(load, app.state.settings, app.state.eligibility)
            log.info("runtime_ready", index=app.state.ask.index)
        except Exception as exc:
            log.error("runtime_not_loaded", exc_type=type(exc).__name__)
            await asyncio.sleep(RETRY_S)
