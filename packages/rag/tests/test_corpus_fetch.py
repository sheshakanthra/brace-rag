"""Fetcher: politeness, retries, content checks, skip-unchanged and MANUAL_DOWNLOADS (all
offline)."""

import hashlib
from collections.abc import Callable
from datetime import date
from pathlib import Path

import httpx
import pytest
from corpus_factories import doc_dict, manifest_dict

from brace_rag.corpus.fetch import (
    DEFAULT_USER_AGENT,
    FetchConfig,
    Fetcher,
    Outcome,
    count_pdf_pages,
    render_manual_downloads,
    sha256_file,
    write_manual_downloads,
)
from brace_rag.corpus.manifest import Manifest

TODAY = date(2026, 12, 3)
PDF = b"%PDF-1.7\n fake body"
PDF_SHA = hashlib.sha256(PDF).hexdigest()


class Clock:
    """Fake monotonic clock advanced by the fake sleep."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.sleeps.append(s)
        self.now += s


Handler = Callable[[httpx.Request], httpx.Response]


def make_fetcher(
    tmp_path: Path, handler: Handler, clock: Clock | None = None
) -> tuple[Fetcher, Clock]:
    clock = clock or Clock()
    client = httpx.Client(transport=httpx.MockTransport(handler))
    fetcher = Fetcher(
        client=client,
        raw_dir=tmp_path / "raw",
        config=FetchConfig(min_delay_s=2.0, max_attempts=3, backoff_base_s=4.0),
        sleep=clock.sleep,
        clock=clock.time,
        page_counter=lambda _p: 7,
    )
    return fetcher, clock


def pdf_response(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, headers={"Content-Type": "application/pdf"}, content=PDF)


def manifest(*docs: dict[str, object]) -> Manifest:
    return Manifest.model_validate(manifest_dict(*docs))


def test_download_records_hash_pages_date_and_identifies_itself(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return pdf_response(request)

    fetcher, _ = make_fetcher(tmp_path, handler)
    updated, results = fetcher.fetch_all(manifest(doc_dict("a")), TODAY)
    assert [r.outcome for r in results] == [Outcome.DOWNLOADED]
    doc = updated.documents[0]
    assert (doc.sha256, doc.pages, doc.retrieved_on) == (PDF_SHA, 7, TODAY)
    assert (tmp_path / "raw" / "a.pdf").read_bytes() == PDF
    assert seen[0].headers["User-Agent"] == DEFAULT_USER_AGENT
    assert "@" not in DEFAULT_USER_AGENT  # no personal contact details


def test_waits_at_least_min_delay_between_requests(tmp_path: Path) -> None:
    fetcher, clock = make_fetcher(tmp_path, pdf_response)
    fetcher.fetch_all(manifest(doc_dict("a"), doc_dict("b"), doc_dict("c")), TODAY)
    assert clock.sleeps == [2.0, 2.0]  # none before the first request


def test_unchanged_local_file_makes_no_request(tmp_path: Path) -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no network expected")

    fetcher, _ = make_fetcher(tmp_path, boom)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "a.pdf").write_bytes(PDF)
    _, results = fetcher.fetch_all(manifest(doc_dict("a", sha256=PDF_SHA, pages=7)), TODAY)
    assert results[0].outcome is Outcome.UNCHANGED


def test_hand_saved_file_is_registered(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, pdf_response)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "a.pdf").write_bytes(PDF)
    updated, results = fetcher.fetch_all(manifest(doc_dict("a")), TODAY)
    assert results[0].outcome is Outcome.REGISTERED
    assert updated.documents[0].sha256 == PDF_SHA


def test_refresh_detects_upstream_change(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, pdf_response)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "a.pdf").write_bytes(b"%PDF-old")
    old_sha = hashlib.sha256(b"%PDF-old").hexdigest()
    old_date = date(2026, 1, 1)
    doc = doc_dict("a", sha256=old_sha, pages=1, retrieved_on=old_date)
    updated, results = fetcher.fetch_all(manifest(doc), TODAY, refresh=True)
    assert results[0].outcome is Outcome.CHANGED
    assert updated.documents[0].sha256 == PDF_SHA
    assert updated.documents[0].retrieved_on == TODAY


def test_refresh_same_content_keeps_retrieved_on(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, pdf_response)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "a.pdf").write_bytes(PDF)
    old_date = date(2026, 1, 1)
    doc = doc_dict("a", sha256=PDF_SHA, pages=7, retrieved_on=old_date)
    updated, results = fetcher.fetch_all(manifest(doc), TODAY, refresh=True)
    assert results[0].outcome is Outcome.UNCHANGED
    assert updated.documents[0].retrieved_on == old_date


def test_stale_local_file_is_restored(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, pdf_response)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "a.pdf").write_bytes(b"%PDF-corrupted")
    _, results = fetcher.fetch_all(manifest(doc_dict("a", sha256=PDF_SHA, pages=7)), TODAY)
    assert results[0].outcome is Outcome.RESTORED
    assert sha256_file(tmp_path / "raw" / "a.pdf") == PDF_SHA


def test_retries_transient_errors_with_backoff_and_retry_after(tmp_path: Path) -> None:
    calls = iter(
        [
            httpx.Response(503),
            httpx.Response(429, headers={"Retry-After": "30"}),
            httpx.Response(200, headers={"Content-Type": "application/pdf"}, content=PDF),
        ]
    )
    fetcher, clock = make_fetcher(tmp_path, lambda _r: next(calls))
    _, results = fetcher.fetch_all(manifest(doc_dict("a")), TODAY)
    assert results[0].outcome is Outcome.DOWNLOADED
    # backoff 4 s, then max(8 s, Retry-After 30 s); the polite 2 s wait is already covered by them.
    assert clock.sleeps == [4.0, 30.0]


def test_network_errors_give_up_into_manual(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("dns", request=request)

    fetcher, _ = make_fetcher(tmp_path, handler)
    _, results = fetcher.fetch_all(manifest(doc_dict("a")), TODAY)
    assert results[0].outcome is Outcome.MANUAL
    assert "gave up after 3 attempts (network error: ConnectError)" in results[0].detail


@pytest.mark.parametrize(
    ("response", "needle"),
    [
        (httpx.Response(403), "access denied"),
        (httpx.Response(404), "may have moved"),
        (httpx.Response(200, headers={"Content-Type": "text/html"}, content=b"<html>"), "CAPTCHA"),
        (httpx.Response(200, headers={"Content-Type": "image/png"}, content=b"png"), "not a PDF"),
        (
            httpx.Response(200, headers={"Content-Type": "application/pdf"}, content=b"<html>"),
            "missing %PDF",
        ),
    ],
)
def test_non_pdf_or_blocked_goes_to_manual(
    tmp_path: Path, response: httpx.Response, needle: str
) -> None:
    fetcher, _ = make_fetcher(tmp_path, lambda _r: response)
    updated, results = fetcher.fetch_all(manifest(doc_dict("a")), TODAY)
    assert results[0].outcome is Outcome.MANUAL
    assert needle in results[0].detail
    assert updated.documents[0].sha256 is None
    assert not (tmp_path / "raw" / "a.pdf").exists()


def test_octet_stream_pdf_is_accepted(tmp_path: Path) -> None:
    resp = httpx.Response(200, headers={"Content-Type": "application/octet-stream"}, content=PDF)
    fetcher, _ = make_fetcher(tmp_path, lambda _r: resp)
    _, results = fetcher.fetch_all(manifest(doc_dict("a")), TODAY)
    assert results[0].outcome is Outcome.DOWNLOADED


def test_too_large_goes_to_manual(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, pdf_response)
    small = Fetcher(
        client=fetcher.client,
        raw_dir=tmp_path / "raw",
        config=FetchConfig(max_bytes=4),
        sleep=lambda _s: None,
        page_counter=lambda _p: 1,
    )
    _, results = small.fetch_all(manifest(doc_dict("a")), TODAY)
    assert "larger than" in results[0].detail


def test_failed_refresh_keeps_local_copy(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, lambda _r: httpx.Response(404))
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / "a.pdf").write_bytes(PDF)
    doc = doc_dict("a", sha256=PDF_SHA, pages=7)
    _, results = fetcher.fetch_all(manifest(doc), TODAY, refresh=True)
    assert results[0].outcome is Outcome.REGISTERED
    assert "kept local file" in results[0].detail


def test_only_limits_the_run(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, pdf_response)
    updated, results = fetcher.fetch_all(manifest(doc_dict("a"), doc_dict("b")), TODAY, only={"b"})
    assert [r.doc_id for r in results] == ["b"]
    assert updated.documents[0].sha256 is None


def test_manual_downloads_file(tmp_path: Path) -> None:
    fetcher, _ = make_fetcher(tmp_path, lambda _r: httpx.Response(404))
    m = manifest(doc_dict("a", landing_url="https://cms.tn.gov.in/"))
    updated, results = fetcher.fetch_all(m, TODAY)
    out = tmp_path / "MANUAL_DOWNLOADS.md"
    write_manual_downloads(out, updated, results)
    text = out.read_text(encoding="utf-8")
    assert "`data/raw/a.pdf`" in text
    assert "https://cms.tn.gov.in/docs/a.pdf" in text
    assert "HTTP 404" in text
    assert "Nothing to download" in render_manual_downloads(updated, [])


def test_count_pdf_pages_on_a_real_pdf(tmp_path: Path) -> None:
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    for _ in range(3):
        doc.new_page()
    path = tmp_path / "three.pdf"
    doc.save(path)
    assert count_pdf_pages(path) == 3
