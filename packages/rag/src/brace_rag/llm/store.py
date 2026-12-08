"""SQLite store for the LLM layer: reply cache and daily request counters.

Only replies are stored, under a hash: never the prompt. Replies come from PII-scrubbed prompts.
"""

import sqlite3
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# Gemini's daily quota resets at midnight Pacific; every other provider is counted per UTC day.
RESET_ZONES = {"gemini": ZoneInfo("America/Los_Angeles")}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_cache (
    key TEXT PRIMARY KEY, reply TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_usage (
    provider TEXT NOT NULL, day TEXT NOT NULL, calls INTEGER NOT NULL,
    PRIMARY KEY (provider, day)
);
"""


class LLMStore:
    """Thread-safe. ``path=None`` keeps everything in memory."""

    def __init__(self, path: Path | None = None, clock: Callable[[], float] = time.time) -> None:
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(
            ":memory:" if path is None else path, check_same_thread=False, isolation_level=None
        )
        self._db.execute("PRAGMA busy_timeout = 5000")
        if path is not None:
            self._db.execute("PRAGMA journal_mode = WAL")
        self._db.executescript(_SCHEMA)
        self._lock = threading.Lock()
        self._clock = clock

    def get(self, key: str) -> str | None:
        """The cached reply, if any."""
        with self._lock:
            row = self._db.execute("SELECT reply FROM llm_cache WHERE key = ?", (key,)).fetchone()
        return None if row is None else str(row[0])

    def put(self, key: str, reply: str) -> None:
        """Cache a reply."""
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO llm_cache VALUES (?, ?, ?)", (key, reply, self._clock())
            )

    def purge(self, older_than_days: float) -> int:
        """Delete cached replies older than that; returns how many."""
        cutoff = self._clock() - older_than_days * 86_400
        with self._lock:
            return self._db.execute(
                "DELETE FROM llm_cache WHERE created_at < ?", (cutoff,)
            ).rowcount

    def _day(self, provider: str) -> str:
        zone = RESET_ZONES.get(provider, UTC)
        return datetime.fromtimestamp(self._clock(), zone).date().isoformat()

    def used_today(self, provider: str) -> int:
        """Calls made to ``provider`` since its last daily reset."""
        with self._lock:
            row = self._db.execute(
                "SELECT calls FROM llm_usage WHERE provider = ? AND day = ?",
                (provider, self._day(provider)),
            ).fetchone()
        return 0 if row is None else int(row[0])

    def spend(self, provider: str, limit: int) -> bool:
        """Count one call. False (and not counted) when today's ``limit`` is used up; 0 = no limit.

        One statement, so two processes sharing the file cannot both take the last call."""
        with self._lock:
            changed = self._db.execute(
                "INSERT INTO llm_usage VALUES (?, ?, 1) ON CONFLICT (provider, day) "
                "DO UPDATE SET calls = calls + 1 WHERE ? = 0 OR calls < ?",
                (provider, self._day(provider), limit, limit),
            ).rowcount
        return changed > 0

    def close(self) -> None:
        """Close the database."""
        with self._lock:
            self._db.close()
