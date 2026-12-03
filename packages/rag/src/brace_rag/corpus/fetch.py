"""Polite downloader for ``data/manifest.yaml`` (``brace corpus fetch``).

Etiquette (``.claude/rules/rag.md``, docs/09 §threats): an identifying User-Agent with no personal
details, at least ``min_delay_s`` between requests, retries with exponential backoff on transient
failures only, a content-type and ``%PDF`` magic check, and **no** attempt to get past logins,
CAPTCHAs or JavaScript-only pages. Anything that cannot be fetched is listed in
``data/raw/MANUAL_DOWNLOADS.md`` with exact instructions for the human.

A local file whose hash matches the manifest is skipped without any network request. A PDF the human
saved by hand (``data/raw/<doc_id>.pdf``) is picked up and recorded.
"""

import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path

import httpx

from brace_rag.corpus.manifest import Document, Manifest
from brace_rag.yamlio import write_text_atomic

DEFAULT_USER_AGENT = (
    "BRACE-corpus-fetcher/0.1 (non-commercial welfare information project; polite: 1 request / 2 s)"
)
PDF_MAGIC = b"%PDF-"
RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})


class Outcome(StrEnum):
    """What happened to one document."""

    DOWNLOADED = "downloaded"  # fetched, file was missing before
    UNCHANGED = "unchanged"  # local file matches the manifest hash: no request made
    REGISTERED = "registered"  # a local file (e.g. saved by hand) was hashed into the manifest
    RESTORED = "restored"  # local file was stale; the download matches the manifest again
    CHANGED = "changed"  # the download differs from the manifest hash: re-audit this document
    MANUAL = "manual"  # could not fetch: see MANUAL_DOWNLOADS.md


@dataclass(frozen=True, slots=True)
class FetchConfig:
    """Politeness and retry knobs."""

    user_agent: str = DEFAULT_USER_AGENT
    min_delay_s: float = 2.0
    max_attempts: int = 4
    backoff_base_s: float = 4.0
    backoff_max_s: float = 60.0
    timeout_s: float = 180.0
    max_bytes: int = 100 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class FetchResult:
    """Outcome for one document."""

    doc_id: str
    outcome: Outcome
    detail: str = ""


class ManualDownloadError(Exception):
    """The document cannot be fetched automatically. The message says why."""


def sha256_file(path: Path) -> str:
    """Hex sha256 of a file, streamed."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def count_pdf_pages(path: Path) -> int:
    """Page count via PyMuPDF (``ingest`` extra)."""
    import pymupdf  # optional ingest extra (AGPL): offline only

    with pymupdf.open(path) as doc:
        return doc.page_count


@dataclass
class Fetcher:
    """Downloads manifest documents into ``raw_dir``.

    ``client``, ``sleep``, ``clock`` and ``page_counter`` are injectable so tests run offline and
    instantly.
    """

    client: httpx.Client
    raw_dir: Path
    config: FetchConfig = field(default_factory=FetchConfig)
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    page_counter: Callable[[Path], int] = count_pdf_pages
    _last_request: float | None = None

    def fetch_all(
        self, manifest: Manifest, today: date, only: set[str] | None = None, refresh: bool = False
    ) -> tuple[Manifest, list[FetchResult]]:
        """Fetch every document (or those in ``only``) and return the updated manifest and results.

        ``refresh`` re-downloads even when the local file matches the manifest, to detect upstream
        changes.
        """
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        docs: list[Document] = []
        results: list[FetchResult] = []
        for doc in manifest.documents:
            if only is not None and doc.doc_id not in only:
                docs.append(doc)
                continue
            new_doc, result = self.fetch_one(doc, today, refresh=refresh)
            docs.append(new_doc)
            results.append(result)
        return manifest.model_copy(update={"documents": docs}), results

    def fetch_one(
        self, doc: Document, today: date, refresh: bool = False
    ) -> tuple[Document, FetchResult]:
        """Fetch one document. Never raises for network or server problems: those become MANUAL."""
        target = self.raw_dir / doc.filename
        local_sha = sha256_file(target) if target.exists() else None

        if local_sha is not None and not refresh:
            if doc.sha256 == local_sha:
                return self._with_pages(doc, target), FetchResult(doc.doc_id, Outcome.UNCHANGED)
            if doc.sha256 is None:
                updated = self._record(
                    doc, target, local_sha, retrieved_on=doc.retrieved_on or today
                )
                return updated, FetchResult(doc.doc_id, Outcome.REGISTERED, "hashed the local file")

        try:
            body = self._download(doc.source_url)
        except ManualDownloadError as exc:
            if local_sha is not None:
                # Keep the local copy; refresh / stale check just could not reach the server.
                updated = self._record(
                    doc, target, local_sha, retrieved_on=doc.retrieved_on or today
                )
                return updated, FetchResult(
                    doc.doc_id, Outcome.REGISTERED, f"kept local file ({exc})"
                )
            return doc, FetchResult(doc.doc_id, Outcome.MANUAL, str(exc))

        new_sha = hashlib.sha256(body).hexdigest()
        part = target.with_name(target.name + ".part")
        part.write_bytes(body)
        part.replace(target)

        if doc.sha256 is None:
            outcome, detail = Outcome.DOWNLOADED, ""
        elif doc.sha256 == new_sha:
            outcome = Outcome.UNCHANGED if local_sha == new_sha else Outcome.RESTORED
            detail = "" if outcome is Outcome.UNCHANGED else "local file was stale"
        else:
            outcome, detail = Outcome.CHANGED, f"sha256 {doc.sha256[:12]}… → {new_sha[:12]}…"
        retrieved = doc.retrieved_on if outcome is Outcome.UNCHANGED else today
        updated = self._record(doc, target, new_sha, retrieved_on=retrieved)
        return updated, FetchResult(doc.doc_id, outcome, detail)

    # ------------------------------------------------------------------ internals
    def _record(self, doc: Document, path: Path, sha: str, retrieved_on: date | None) -> Document:
        return doc.model_copy(
            update={"sha256": sha, "pages": self.page_counter(path), "retrieved_on": retrieved_on}
        )

    def _with_pages(self, doc: Document, path: Path) -> Document:
        if doc.pages is not None:
            return doc
        return doc.model_copy(update={"pages": self.page_counter(path)})

    def _polite_wait(self) -> None:
        if self._last_request is not None:
            remaining = self.config.min_delay_s - (self.clock() - self._last_request)
            if remaining > 0:
                self.sleep(remaining)
        self._last_request = self.clock()

    def _backoff(self, attempt: int, retry_after: str | None) -> None:
        delay = self.config.backoff_base_s * (2 ** (attempt - 1))
        if retry_after is not None and retry_after.strip().isdigit():
            delay = max(delay, float(retry_after.strip()))
        self.sleep(min(delay, self.config.backoff_max_s))

    def _download(self, url: str) -> bytes:
        last_problem = "no attempt made"
        for attempt in range(1, self.config.max_attempts + 1):
            self._polite_wait()
            try:
                response = self.client.get(
                    url,
                    headers={"User-Agent": self.config.user_agent, "Accept": "application/pdf"},
                    timeout=self.config.timeout_s,
                    follow_redirects=True,
                )
            except httpx.TransportError as exc:
                last_problem = f"network error: {type(exc).__name__}"
                if attempt < self.config.max_attempts:
                    self._backoff(attempt, None)
                continue

            if response.status_code in RETRYABLE_STATUS:
                last_problem = f"HTTP {response.status_code}"
                if attempt < self.config.max_attempts:
                    self._backoff(attempt, response.headers.get("Retry-After"))
                continue
            return self._check_pdf(response)
        raise ManualDownloadError(
            f"gave up after {self.config.max_attempts} attempts ({last_problem})"
        )

    def _check_pdf(self, response: httpx.Response) -> bytes:
        status = response.status_code
        if status in (401, 403):
            raise ManualDownloadError(
                f"HTTP {status}: access denied (login or blocking): do not bypass"
            )
        if status >= 400:
            raise ManualDownloadError(f"HTTP {status}: the URL may have moved")
        ctype = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        body = response.content
        if len(body) > self.config.max_bytes:
            raise ManualDownloadError(f"file larger than {self.config.max_bytes} bytes")
        if ctype == "text/html" or (
            ctype and "pdf" not in ctype and ctype != "application/octet-stream"
        ):
            raise ManualDownloadError(
                f"server returned {ctype or 'no content type'}, not a PDF "
                "(login, CAPTCHA or JavaScript page?)"
            )
        if not body.startswith(PDF_MAGIC):
            raise ManualDownloadError("response is not a PDF (missing %PDF header)")
        return body


def render_manual_downloads(manifest: Manifest, results: list[FetchResult]) -> str:
    """Markdown instructions for every document that still needs a manual download."""
    docs = manifest.by_id()
    manual = [r for r in results if r.outcome is Outcome.MANUAL]
    lines = [
        "# Manual downloads",
        "",
        "Written by `uv run brace corpus fetch`. These documents could not be fetched "
        "automatically.",
        "Claude never bypasses logins, CAPTCHAs or JavaScript checks: please download them "
        "yourself.",
        "",
    ]
    if not manual:
        lines.append("Nothing to download by hand: every manifest document is present.")
        return "\n".join(lines) + "\n"
    lines += [
        "For each document:",
        "1. Open the **source URL** (or the landing page) in your browser.",
        "2. Save the PDF exactly as `data/raw/<doc_id>.pdf` (the path is given below).",
        "3. Run `uv run brace corpus fetch` again: it hashes your file and records sha256 and "
        "pages.",
        "",
        "| doc_id | Save as | Source URL | Landing page | Why it failed |",
        "|---|---|---|---|---|",
    ]
    for r in manual:
        d = docs[r.doc_id]
        lines.append(
            f"| `{d.doc_id}` | `data/raw/{d.filename}` | {d.source_url} | {d.landing_url or '—'} | "
            f"{r.detail} |"
        )
    return "\n".join(lines) + "\n"


def write_manual_downloads(path: Path, manifest: Manifest, results: list[FetchResult]) -> None:
    """Write ``MANUAL_DOWNLOADS.md`` (always, so a stale list never lingers)."""
    write_text_atomic(path, render_manual_downloads(manifest, results))


def system_trust_client() -> httpx.Client:
    """An HTTP client that verifies TLS against the operating system's trust store.

    Some official servers (e.g. pmkisan.gov.in on 2026-12-03) omit their intermediate certificate.
    The OS store (Windows CryptoAPI, macOS Keychain) completes such chains the way browsers and curl
    do, while certifi alone fails with ``unable to get local issuer certificate``. Verification
    stays fully on: this never disables certificate checks.
    """
    import ssl

    import truststore

    return httpx.Client(verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
