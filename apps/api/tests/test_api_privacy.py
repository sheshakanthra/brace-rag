"""Privacy (Phase 08.4, docs/09 §1): what the API logs and stores, and for how long."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from structlog.testing import capture_logs

from brace_api.feedback import RETENTION_DAYS, FeedbackStore
from brace_api.retention import purge_once
from brace_api.runtime import AskRuntime
from brace_rag.pii import scrub

pytestmark = pytest.mark.anyio
Client = Callable[[FastAPI], httpx.AsyncClient]
AGE, INCOME = 117, 987_654  # values that appear nowhere else in a log line
FEEDBACK = {"trace_id": "01JETESTTESTTEST", "helpful": False, "reason": "unclear"}
QUESTION = "I am a widow, call me on 9876543210, can I get the pension?"


async def test_wizard_logs_hold_no_fact_values(
    make_app: Callable[..., FastAPI], client_for: Client
) -> None:
    facts = {"age_years": AGE, "annual_family_income_inr": INCOME, "gender": "female"}
    app = make_app()  # before capture_logs: building the app configures logging
    with capture_logs() as logs:
        async with client_for(app) as c:
            r = await c.post("/v1/eligibility/evaluate", json={"facts": facts, "lang": "en"})
    assert r.status_code == 200
    text = repr(logs)
    assert any(e["event"] == "request" for e in logs)
    for secret in (str(AGE), "987654", "987,654", "9,87,654", "female"):
        assert secret not in text


def _rows(app: FastAPI) -> list[tuple[object, ...]]:
    with sqlite3.connect(app.state.settings.sqlite_path) as db:
        rows = db.execute("SELECT comment, question FROM feedback").fetchall()
    db.close()
    return rows


async def test_a_shared_question_is_dropped_by_default(
    make_app: Callable[..., FastAPI], client_for: Client, tmp_path: Path
) -> None:
    app = make_app(sqlite_path=str(tmp_path / "brace.sqlite"))
    with capture_logs() as logs:
        async with client_for(app) as c:
            meta = (await c.get("/v1/meta")).json()
            r = await c.post("/v1/feedback", json=FEEDBACK | {"question": QUESTION})
    assert meta["features"]["share_question"] is False  # the web app hides the box
    assert r.status_code == 204
    assert _rows(app) == [(None, None)]
    assert "9876543210" not in repr(logs)


async def test_store_question_text_keeps_it_scrubbed(
    make_app: Callable[..., FastAPI], client_for: Client, tmp_path: Path
) -> None:
    app = make_app(sqlite_path=str(tmp_path / "brace.sqlite"), store_question_text=True)
    async with client_for(app) as c:
        meta = (await c.get("/v1/meta")).json()
        shared = await c.post("/v1/feedback", json=FEEDBACK | {"question": QUESTION})
        kept_back = await c.post("/v1/feedback", json=FEEDBACK)  # box not ticked
        too_long = await c.post("/v1/feedback", json=FEEDBACK | {"question": "x" * 1001})
    assert meta["features"]["share_question"] is True
    assert (shared.status_code, kept_back.status_code, too_long.status_code) == (204, 204, 422)
    assert _rows(app) == [(None, scrub(QUESTION)), (None, None)]
    assert "[PHONE]" in scrub(QUESTION)


def test_feedback_expires_after_90_days(tmp_path: Path) -> None:
    now = [1_000_000_000.0]
    store = FeedbackStore(tmp_path / "f.sqlite", clock=lambda: now[0])
    store.add("01JEOLDOLDOLD000", True, None, None, scrub("old question"))
    now[0] += 30 * 86_400
    store.add("01JENEWNEWNEW000", False, "wrong", None)
    assert store.purge() == 0
    now[0] += (RETENTION_DAYS - 30) * 86_400 + 1
    assert store.purge() == 1  # the first one, 90 days and a second old
    with sqlite3.connect(tmp_path / "f.sqlite") as db:
        assert [r[0] for r in db.execute("SELECT trace_id FROM feedback")] == ["01JENEWNEWNEW000"]
    db.close()


def test_a_feedback_table_from_before_phase_08_gains_the_column(tmp_path: Path) -> None:
    path = tmp_path / "f.sqlite"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE feedback (trace_id TEXT NOT NULL, helpful INTEGER NOT NULL, "
            "reason TEXT, comment TEXT, created_at REAL NOT NULL)"
        )
        db.execute("INSERT INTO feedback VALUES ('01JEOLDOLDOLD000', 1, NULL, NULL, 1.0)")
    db.close()
    store = FeedbackStore(path)
    store.add("01JENEWNEWNEW000", True, None, None, scrub("q"))
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT count(*) FROM feedback").fetchone() == (1,)  # the 1970 row went
    db.close()


def test_retention_purges_feedback_and_the_llm_cache(
    make_app: Callable[..., FastAPI], tmp_path: Path
) -> None:
    app = make_app(sqlite_path=str(tmp_path / "brace.sqlite"))
    assert purge_once(app) == {"feedback": 0, "llm_cache": 0}  # nothing stored, nothing loaded
    purged: list[str] = []
    app.state.ask = AskRuntime(
        pipeline=None,  # type: ignore[arg-type]  # retention never touches it
        find_chunk=lambda _: None,
        index="i",
        purge_cache=lambda: purged.append("llm") or 3,
    )
    with capture_logs() as logs:
        assert purge_once(app) == {"feedback": 0, "llm_cache": 3}
    assert purged == ["llm"]
    assert logs[-1] == {"event": "retention", "feedback": 0, "llm_cache": 3, "log_level": "info"}
