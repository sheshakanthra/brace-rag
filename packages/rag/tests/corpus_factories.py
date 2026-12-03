"""Builders for small, valid corpus fixtures shared by the corpus tests."""

from typing import Any


def doc_dict(doc_id: str = "doc-a-en", **over: Any) -> dict[str, Any]:
    """A valid manifest document entry; override any field with keyword arguments."""
    base: dict[str, Any] = {
        "doc_id": doc_id,
        "scheme_ids": ["scheme-a"],
        "title": {"en": "Doc A (English)", "ta": None},
        "lang": "en",
        "doc_type": "policy_note",
        "source_url": f"https://cms.tn.gov.in/docs/{doc_id}.pdf",
        "landing_url": None,
        "publisher": "Government of Tamil Nadu",
        "published_on": None,
        "retrieved_on": None,
        "sha256": None,
        "pages": None,
        "status": "active",
        "supersedes": [],
        "notes": "",
    }
    base.update(over)
    return base


def manifest_dict(*docs: dict[str, Any]) -> dict[str, Any]:
    """A manifest mapping with the given documents (one default document if none)."""
    return {"version": 1, "documents": list(docs) or [doc_dict()]}


def scheme_dict(scheme_id: str = "scheme-a", **over: Any) -> dict[str, Any]:
    """A valid registry scheme entry."""
    base: dict[str, Any] = {
        "scheme_id": scheme_id,
        "names": {"en": f"Scheme {scheme_id}", "ta": "திட்டம்"},
        "aliases": {"en": [], "ta": [], "tanglish": []},
        "level": "state",
        "department": {"en": "Dept", "ta": "துறை"},
        "categories": ["pension"],
        "beneficiary_tags": ["elderly"],
        "doc_ids": ["doc-a-en"],
        "scheme_status": "active",
        "status_evidence": [],
        "eligibility_pages": [],
        "needs_review": False,
        "notes": "",
    }
    base.update(over)
    return base
