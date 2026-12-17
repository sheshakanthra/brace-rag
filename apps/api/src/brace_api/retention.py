"""Storage limits (docs/09 §1): feedback for 90 days, the LLM cache for 7. Runs at startup and then
once a day; logs only how many rows went."""

import asyncio
from pathlib import Path

import structlog
from fastapi import FastAPI

from brace_api.feedback import FeedbackStore
from brace_api.runtime import AskRuntime
from brace_api.settings import Settings

EVERY_S = 24 * 3600.0

log = structlog.get_logger("brace.retention")


def purge_once(app: FastAPI) -> dict[str, int]:
    """Delete expired feedback and cached LLM replies; return the counts."""
    settings: Settings = app.state.settings
    runtime: AskRuntime | None = app.state.ask
    counts = {
        "feedback": FeedbackStore(Path(settings.sqlite_path)).purge(),
        "llm_cache": 0 if runtime is None else runtime.purge_cache(),
    }
    log.info("retention", **counts)
    return counts


async def keep_purging(app: FastAPI, every_s: float = EVERY_S) -> None:
    """Purge now and then every ``every_s`` seconds, until cancelled."""
    while True:
        try:
            await asyncio.to_thread(purge_once, app)
        except Exception as exc:  # a locked database must not stop the next run
            log.error("retention_failed", exc_type=type(exc).__name__)
        await asyncio.sleep(every_s)
