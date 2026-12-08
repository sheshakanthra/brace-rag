"""Feedback in SQLite: trace id, helpful, reason and a PII-scrubbed comment. Kept for 90 days."""

import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

from brace_rag.pii import Scrubbed

RETENTION_DAYS = 90
_SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback (
    trace_id TEXT NOT NULL, helpful INTEGER NOT NULL, reason TEXT, comment TEXT,
    created_at REAL NOT NULL
)
"""


class FeedbackStore:
    """One short connection per write, so any thread may call it."""

    def __init__(self, path: Path, clock: Callable[[], float] = time.time) -> None:
        self._path = path
        self._clock = clock

    def add(
        self, trace_id: str, helpful: bool, reason: str | None, comment: Scrubbed | None
    ) -> None:
        """Store one answer and drop the expired ones."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        now = self._clock()
        with closing(sqlite3.connect(self._path, timeout=5)) as db, db:
            db.execute(_SCHEMA)
            db.execute(
                "INSERT INTO feedback VALUES (?, ?, ?, ?, ?)",
                (trace_id, int(helpful), reason, comment, now),
            )
            db.execute(
                "DELETE FROM feedback WHERE created_at < ?", (now - RETENTION_DAYS * 86_400,)
            )
