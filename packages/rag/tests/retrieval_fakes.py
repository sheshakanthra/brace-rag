"""Chunk factory and a tiny invented corpus for index/retrieval tests (no real scheme facts)."""

import hashlib

from brace_rag.ingest.models import Chunk


def make_chunk(
    text: str,
    doc_id: str = "doc-a-en",
    page: int = 1,
    section: str = "general",
    lang: str = "en",
    scheme_ids: tuple[str, ...] = (),
    doc_status: str = "active",
) -> Chunk:
    """A valid Chunk with a deterministic id; embed_text = header + text."""
    cid = hashlib.sha1(f"{doc_id}|{page}|{text}".encode(), usedforsecurity=False).hexdigest()[:16]
    return Chunk(
        chunk_id=cid,
        doc_id=doc_id,
        scheme_ids=list(scheme_ids),
        section=section,  # type: ignore[arg-type]
        lang=lang,
        page_start=page,
        page_end=page,
        heading_path=[],
        text=text,
        embed_text=f"[{doc_id} | {section} | p.{page}]\n{text}",
        numbers=[],
        tokens=len(text.split()),
        extraction_methods=["text"],
        min_quality=1.0,
        doc_status=doc_status,  # type: ignore[arg-type]
    )


def corpus() -> list[Chunk]:
    """Invented placeholder passages across three documents."""
    return [
        make_chunk(
            "alpha grant helps farmers buy seeds every season",
            "doc-a-en",
            1,
            "benefits",
            scheme_ids=("alpha",),
        ),
        make_chunk(
            "alpha grant eligibility requires land records and residence",
            "doc-a-en",
            2,
            "eligibility",
            scheme_ids=("alpha",),
        ),
        make_chunk(
            "alpha grant application form at the village office",
            "doc-a-en",
            3,
            "process",
            scheme_ids=("alpha",),
        ),
        make_chunk(
            "alpha grant documents list identity proof bank passbook",
            "doc-a-en",
            4,
            "documents",
            scheme_ids=("alpha",),
        ),
        make_chunk(
            "beta pension supports elderly persons monthly",
            "doc-b-en",
            5,
            "benefits",
            scheme_ids=("beta",),
        ),
        make_chunk(
            "beta pension eligibility age and income ceiling",
            "doc-b-en",
            6,
            "eligibility",
            scheme_ids=("beta",),
        ),
        make_chunk(
            "பீட்டா ஓய்வூதியம் முதியோருக்கு மாதந்தோறும் வழங்கப்படும்",
            "doc-b-ta",
            7,
            "benefits",
            lang="ta",
            scheme_ids=("beta",),
        ),
        make_chunk(
            "gamma loan for fishermen boats nets", "doc-c-en", 8, "benefits", scheme_ids=("gamma",)
        ),
        make_chunk(
            "old superseded alpha grant text seeds farmers",
            "doc-old-en",
            9,
            "benefits",
            scheme_ids=("alpha",),
            doc_status="superseded",
        ),
    ]
