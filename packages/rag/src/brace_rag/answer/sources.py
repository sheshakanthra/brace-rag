"""A retrieved chunk as a numbered source of an answer."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from brace_rag.corpus.manifest import Document
from brace_rag.retrieve.hybrid import Candidate


@dataclass(frozen=True, slots=True)
class Source:
    """Source ``[n]``: the chunk and its document (None if the manifest does not list it)."""

    n: int
    chunk_id: str
    doc_id: str
    page_start: int
    page_end: int
    section: str
    text: str
    scheme_ids: tuple[str, ...]
    published_on: date | None
    doc: Document | None

    @property
    def page_url(self) -> str | None:
        """The official PDF, opened at the right page."""
        return None if self.doc is None else f"{self.doc.source_url}#page={self.page_start}"

    @property
    def title(self) -> str:
        """The English title, for prompts."""
        return self.doc_id if self.doc is None else self.doc.title.en


def make_source(n: int, payload: Mapping[str, Any], docs: Mapping[str, Document]) -> Source:
    """A source from an index payload."""
    doc = docs.get(str(payload["doc_id"]))
    stated = payload.get("published_on")
    if isinstance(stated, str):
        published = date.fromisoformat(stated)
    else:
        published = None if doc is None else doc.published_on
    return Source(
        n=n,
        chunk_id=str(payload["chunk_id"]),
        doc_id=str(payload["doc_id"]),
        page_start=int(payload["page_start"]),
        page_end=int(payload["page_end"]),
        section=str(payload.get("section", "general")),
        text=str(payload["text"]),
        scheme_ids=tuple(payload.get("scheme_ids") or ()),
        published_on=published,
        doc=doc,
    )


def number_sources(
    candidates: Sequence[Candidate], docs: Mapping[str, Document]
) -> tuple[Source, ...]:
    """Retrieved chunks as ``[1]``, ``[2]`` and so on."""
    return tuple(make_source(i, c.payload, docs) for i, c in enumerate(candidates, start=1))
