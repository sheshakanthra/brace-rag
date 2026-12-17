"""Feedback in SQLite: trace id, helpful, reason, a PII-scrubbed comment and, only when the server
allows it and the person ticked the box, their PII-scrubbed question. Kept for 90 days."""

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
    created_at REAL NOT NULL, question TEXT
)
"""


class FeedbackStore:
    """One short connection per write, so any thread may call it."""

    def __init__(self, path: Path, clock: Callable[[], float] = time.time) -> None:
        self._path = path
        self._clock = clock

    def add(
        self,
        trace_id: str,
        helpful: bool,
        reason: str | None,
        comment: Scrubbed | None,
        question: Scrubbed | None = None,
    ) -> None:
        """Store one answer and drop the expired ones."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        now = self._clock()
        with closing(sqlite3.connect(self._path, timeout=5)) as db, db:
            _migrate(db)
            db.execute(
                "INSERT INTO feedback (trace_id, helpful, reason, comment, created_at, question) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (trace_id, int(helpful), reason, comment, now, question),
            )
            self._expire(db, now)

    def purge(self) -> int:
        """Drop feedback older than the retention period; return how many rows went."""
        if not self._path.exists():
            return 0
        with closing(sqlite3.connect(self._path, timeout=5)) as db, db:
            _migrate(db)
            return self._expire(db, self._clock())

    @staticmethod
    def _expire(db: sqlite3.Connection, now: float) -> int:
        cutoff = now - RETENTION_DAYS * 86_400
        return db.execute("DELETE FROM feedback WHERE created_at < ?", (cutoff,)).rowcount


def _migrate(db: sqlite3.Connection) -> None:
    """Create the table, or add the ``question`` column to one from before Phase 08."""
    db.execute(_SCHEMA)
    columns = {row[1] for row in db.execute("PRAGMA table_info(feedback)")}
    if "question" not in columns:
        db.execute("ALTER TABLE feedback ADD COLUMN question TEXT")
