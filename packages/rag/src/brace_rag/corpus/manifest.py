"""``data/manifest.yaml``: the versioned list of official source documents (docs/05-RAG-PIPELINE.md
§2).

The manifest is the corpus's source of truth. Humans and Claude edit URLs and metadata; ``brace
corpus fetch`` fills ``sha256``, ``pages`` and ``retrieved_on``. Only official government hosts are
accepted.
"""

import re
from datetime import date
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from brace_rag.issues import Issue, error, from_validation_error, warning
from brace_rag.yamlio import YamlFileError, read_yaml, write_yaml

KEBAB_ID = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
SHA256_HEX = r"^[0-9a-f]{64}$"
PAGE_RANGE = r"(\d+)(?:-(\d+))?"

# Official government hosts only (docs/01-PRD.md §8, docs/05 §2). Matching is on the host suffix.
OFFICIAL_HOST_SUFFIXES: tuple[str, ...] = (".gov.in", ".nic.in")

DocLang = Literal["ta", "en", "bi"]
DocType = Literal["guidelines", "go", "policy_note", "faq", "form", "notification", "brochure"]
DocStatus = Literal["active", "superseded"]

MANIFEST_HEADER = (
    "# Corpus manifest (docs/05-RAG-PIPELINE.md §2). Official government documents only.\n"
    "# sha256, pages and retrieved_on are filled by `uv run brace corpus fetch`; do not edit them "
    "by hand.\n"
    "# Validate with `uv run brace corpus validate`. JSON Schema: "
    "data/schema/manifest.schema.json\n"
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DocTitle(_Strict):
    """Document title in both UI languages. ``ta`` may be null until a Tamil speaker supplies it."""

    en: str = Field(min_length=1)
    ta: str | None = Field(default=None, min_length=1)


def expand_ranges(ranges: list[str]) -> list[int]:
    """``['22-24', '30']`` -> ``[22, 23, 24, 30]`` (sorted, unique)."""
    pages: set[int] = set()
    for r in ranges:
        m = re.fullmatch(PAGE_RANGE, r)
        if m is None:
            raise ValueError(f"bad page range {r!r}")
        start = int(m.group(1))
        pages.update(range(start, int(m.group(2) or start) + 1))
    return sorted(pages)


def compress_ranges(pages: list[int]) -> list[str]:
    """``[22, 23, 24, 30]`` -> ``['22-24', '30']``."""
    out: list[list[int]] = []
    for p in sorted(set(pages)):
        if out and p == out[-1][1] + 1:
            out[-1][1] = p
        else:
            out.append([p, p])
    return [f"{a}-{b}" if a != b else str(a) for a, b in out]


def is_official_url(url: str) -> bool:
    """True if ``url`` is https and its host is an official Indian government domain."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and any(
        host.endswith(s) or host == s[1:] for s in OFFICIAL_HOST_SUFFIXES
    )


class Document(_Strict):
    """One source document (a PDF) and the schemes it supports."""

    doc_id: str = Field(pattern=KEBAB_ID, description="kebab-case, stable forever")
    scheme_ids: list[str] = Field(min_length=1)
    title: DocTitle
    lang: DocLang
    doc_type: DocType
    source_url: str = Field(
        description="Direct link to the official PDF (https, *.gov.in / *.nic.in)"
    )
    landing_url: str | None = None
    publisher: str = Field(min_length=1)
    published_on: date | None = Field(
        default=None, description="Date printed in the document itself; null if unknown"
    )
    retrieved_on: date | None = None
    sha256: str | None = Field(default=None, pattern=SHA256_HEX)
    pages: int | None = Field(default=None, ge=1)
    status: DocStatus = "active"
    supersedes: list[str] = Field(default_factory=list)
    notes: str = ""
    ingest_pages: list[str] | None = Field(
        default=None,
        description=(
            "1-based PDF page ranges to ingest, e.g. ['22-33', '56']; null = every page. "
            "Written by `brace corpus scope` from rules/registry.yaml (ADR-021)."
        ),
    )

    @field_validator("ingest_pages")
    @classmethod
    def _page_ranges(cls, ranges: list[str] | None) -> list[str] | None:
        if ranges is None:
            return None
        for r in ranges:
            m = re.fullmatch(PAGE_RANGE, r)
            if not m or int(m.group(1)) < 1 or int(m.group(2) or m.group(1)) < int(m.group(1)):
                raise ValueError(f"bad page range {r!r} (use 'N' or 'N-M' with 1 <= N <= M)")
        return ranges

    @model_validator(mode="after")
    def _ranges_within_pages(self) -> Self:
        if self.ingest_pages and self.pages is not None:
            over = [p for p in expand_ranges(self.ingest_pages) if p > self.pages]
            if over:
                raise ValueError(f"ingest_pages beyond the {self.pages}-page document: {over[:5]}")
        return self

    def pages_to_ingest(self) -> list[int]:
        """Sorted 1-based pages to ingest (every page when ``ingest_pages`` is null)."""
        if self.ingest_pages is None:
            return list(range(1, (self.pages or 0) + 1))
        return expand_ranges(self.ingest_pages)

    @field_validator("scheme_ids", "supersedes")
    @classmethod
    def _kebab_ids(cls, ids: list[str]) -> list[str]:
        bad = [i for i in ids if not re.fullmatch(KEBAB_ID, i)]
        if bad:
            raise ValueError(f"ids must be kebab-case: {bad}")
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate ids")
        return ids

    @field_validator("source_url")
    @classmethod
    def _official_source(cls, url: str) -> str:
        if not is_official_url(url):
            raise ValueError(
                f"source_url must be https on an official host "
                f"({', '.join(OFFICIAL_HOST_SUFFIXES)})"
            )
        return url

    @field_validator("landing_url")
    @classmethod
    def _official_landing(cls, url: str | None) -> str | None:
        if url is not None and not is_official_url(url):
            raise ValueError("landing_url must be https on an official host")
        return url

    @property
    def filename(self) -> str:
        """File name under ``data/raw/``."""
        return f"{self.doc_id}.pdf"


class Manifest(_Strict):
    """Schema of ``data/manifest.yaml``."""

    version: int = Field(ge=1)
    documents: list[Document]

    @model_validator(mode="after")
    def _cross_refs(self) -> Self:
        ids = [d.doc_id for d in self.documents]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate doc_id: {dupes}")
        known = set(ids)
        for d in self.documents:
            unknown = [s for s in d.supersedes if s not in known]
            if unknown:
                raise ValueError(f"{d.doc_id}: supersedes unknown doc_id {unknown}")
            if d.doc_id in d.supersedes:
                raise ValueError(f"{d.doc_id}: a document cannot supersede itself")
        return self

    def by_id(self) -> dict[str, Document]:
        """Documents keyed by ``doc_id``."""
        return {d.doc_id: d for d in self.documents}

    def scheme_ids(self) -> set[str]:
        """Every scheme id referenced by any document."""
        return {s for d in self.documents for s in d.scheme_ids}


def load_manifest(path: Path) -> Manifest:
    """Read and validate ``data/manifest.yaml``.

    Raises ``YamlFileError`` for unreadable YAML and ``pydantic.ValidationError`` for schema errors.
    """
    return Manifest.model_validate(read_yaml(path))


def save_manifest(path: Path, manifest: Manifest) -> None:
    """Write the manifest back (atomic, key order kept, Unicode kept)."""
    data = manifest.model_dump(mode="python")
    write_yaml(path, data, header=MANIFEST_HEADER)


def check_manifest(
    path: Path, known_scheme_ids: set[str] | None = None, label: str | None = None
) -> list[Issue]:
    """Validate the manifest file and return findings instead of raising.

    Errors: unreadable YAML, schema violations, scheme ids that the registry does not know (when
    ``known_scheme_ids`` is given). Warnings: missing Tamil titles, unknown publication dates, and
    documents not fetched yet.
    """
    where = label or path.as_posix()
    try:
        manifest = load_manifest(path)
    except YamlFileError as exc:
        return [error(where, str(exc))]
    except ValidationError as exc:
        return from_validation_error(where, exc)

    issues: list[Issue] = []
    for d in manifest.documents:
        loc = f"{where}#{d.doc_id}"
        if known_scheme_ids is not None:
            unknown = sorted(set(d.scheme_ids) - known_scheme_ids)
            if unknown:
                issues.append(error(loc, f"scheme_ids not in rules/registry.yaml: {unknown}"))
        if d.title.ta is None:
            issues.append(warning(loc, "title.ta is missing (bilingual parity)"))
        if d.published_on is None:
            issues.append(warning(loc, "published_on unknown (read it from the document)"))
        if d.sha256 is None:
            issues.append(warning(loc, "not fetched yet (run `uv run brace corpus fetch`)"))
    return issues
