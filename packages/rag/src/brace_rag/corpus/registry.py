"""``rules/registry.yaml`` (scheme names, aliases, docs) and ``data/schemes.selected.yaml`` (D1
outcome).

The registry is how retrieval resolves a scheme mention (including Tanglish spellings) to a scheme
id and its documents. It holds no eligibility logic: that lives in ``rules/schemes/<id>.yaml``
(Phase 04).
"""

from datetime import date
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from brace_rag.corpus.manifest import KEBAB_ID, Document, Manifest
from brace_rag.issues import Issue, error, from_validation_error, warning
from brace_rag.yamlio import YamlFileError, read_yaml

Level = Literal["central", "state", "central_state"]
SchemeStatus = Literal["active", "suspended", "closed", "unknown"]
Category = Literal[
    "pension",
    "social_security",
    "income_support",
    "education",
    "scholarship",
    "health",
    "maternity",
    "agriculture",
    "fisheries",
    "housing",
    "disability",
    "employment",
    "livelihood",
]
BeneficiaryTag = Literal[
    "elderly",
    "women",
    "widows",
    "deserted_women",
    "unmarried_women",
    "students",
    "girl_students",
    "boy_students",
    "transgender_persons",
    "farmers",
    "agricultural_labourers",
    "persons_with_disabilities",
    "workers",
    "fishers",
    "families",
    "pregnant_women",
    "bpl_households",
    "rural_households",
    "backward_classes",
    "refugees",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BilingualName(_Strict):
    """A name in English and Tamil. ``ta`` may be null until read from the Tamil edition."""

    en: str = Field(min_length=1)
    ta: str | None = Field(default=None, min_length=1)


class Aliases(_Strict):
    """Other ways people name the scheme: old names, short forms, Tanglish spellings."""

    en: list[str] = Field(default_factory=list)
    ta: list[str] = Field(default_factory=list)
    tanglish: list[str] = Field(default_factory=list)

    def all(self) -> list[str]:
        """Every alias in every script."""
        return [*self.en, *self.ta, *self.tanglish]


class PageRef(_Strict):
    """A page in a manifest document (1-based PDF page index)."""

    doc_id: str = Field(pattern=KEBAB_ID)
    page: int = Field(ge=1)
    note: str = ""


class Scheme(_Strict):
    """One scheme in the registry."""

    scheme_id: str = Field(pattern=KEBAB_ID)
    names: BilingualName
    aliases: Aliases = Field(default_factory=Aliases)
    level: Level
    department: BilingualName
    categories: list[Category] = Field(min_length=1)
    beneficiary_tags: list[BeneficiaryTag] = Field(min_length=1)
    doc_ids: list[str] = Field(min_length=1)
    scheme_status: SchemeStatus
    status_evidence: list[PageRef] = Field(
        default_factory=list, description="Where the documents show the scheme is running"
    )
    eligibility_pages: list[PageRef] = Field(
        default_factory=list,
        description="Pages that state eligibility (Phase 04 rule drafting input)",
    )
    needs_review: bool = Field(
        default=True, description="Tamil names, aliases and tags await a Tamil-speaking reviewer"
    )
    notes: str = ""


class SchemeRegistry(_Strict):
    """Schema of ``rules/registry.yaml``."""

    version: int = Field(ge=1)
    schemes: list[Scheme]

    @model_validator(mode="after")
    def _unique(self) -> Self:
        ids = [s.scheme_id for s in self.schemes]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate scheme_id: {dupes}")
        return self

    def ids(self) -> set[str]:
        """All scheme ids."""
        return {s.scheme_id for s in self.schemes}


class SelectedScheme(_Strict):
    """One row of ``data/schemes.selected.yaml``."""

    candidate: int = Field(ge=1)
    scheme_id: str = Field(pattern=KEBAB_ID)
    name_en: str = Field(min_length=1)


class SelectedSchemes(_Strict):
    """Schema of ``data/schemes.selected.yaml`` (the human's D1 decision)."""

    version: int = Field(ge=1)
    decided_on: date
    decision: str
    schemes: list[SelectedScheme] = Field(min_length=1)

    def ids(self) -> set[str]:
        """Selected scheme ids."""
        return {s.scheme_id for s in self.schemes}


def load_registry(path: Path) -> SchemeRegistry:
    """Read and validate ``rules/registry.yaml`` (raises on YAML or schema errors)."""
    return SchemeRegistry.model_validate(read_yaml(path))


def load_selected(path: Path) -> SelectedSchemes:
    """Read and validate ``data/schemes.selected.yaml`` (raises on YAML or schema errors)."""
    return SelectedSchemes.model_validate(read_yaml(path))


def check_registry(
    path: Path,
    manifest: Manifest | None,
    selected_ids: set[str] | None,
    label: str | None = None,
) -> tuple[SchemeRegistry | None, list[Issue]]:
    """Validate the registry and its links to the manifest and the D1 selection.

    Errors: schema problems, unknown doc_ids or page refs, docs that do not list the scheme back,
    selected schemes missing from the registry. Warnings: missing Tamil names, schemes outside the
    selection, aliases shared by two schemes (ambiguous resolution), items still awaiting review.
    """
    where = label or path.as_posix()
    try:
        registry = load_registry(path)
    except YamlFileError as exc:
        return None, [error(where, str(exc))]
    except ValidationError as exc:
        return None, from_validation_error(where, exc)

    issues: list[Issue] = []
    docs = manifest.by_id() if manifest is not None else None
    alias_owner: dict[str, str] = {}
    pending_review = 0
    for s in registry.schemes:
        loc = f"{where}#{s.scheme_id}"
        if docs is not None:
            issues += _check_doc_links(loc, s, docs)
        if s.names.ta is None:
            issues.append(warning(loc, "names.ta missing (bilingual parity)"))
        if s.department.ta is None:
            issues.append(warning(loc, "department.ta missing (bilingual parity)"))
        if selected_ids is not None and s.scheme_id not in selected_ids:
            issues.append(warning(loc, "not in data/schemes.selected.yaml (D1)"))
        for alias in {a.casefold() for a in [s.names.en, *s.aliases.all()]}:
            other = alias_owner.setdefault(alias, s.scheme_id)
            if other != s.scheme_id:
                issues.append(warning(loc, f"alias {alias!r} is also used by {other}: ambiguous"))
        pending_review += s.needs_review

    if selected_ids is not None:
        for missing in sorted(selected_ids - registry.ids()):
            issues.append(error(where, f"selected scheme {missing!r} is missing from the registry"))
    if pending_review:
        issues.append(
            warning(where, f"{pending_review} scheme(s) still need review by a Tamil speaker")
        )
    return registry, issues


def _check_doc_links(loc: str, s: Scheme, docs: dict[str, Document]) -> list[Issue]:
    issues: list[Issue] = []
    for doc_id in s.doc_ids:
        doc = docs.get(doc_id)
        if doc is None:
            issues.append(error(loc, f"doc_id {doc_id!r} is not in data/manifest.yaml"))
        elif s.scheme_id not in doc.scheme_ids:
            issues.append(error(loc, f"{doc_id} does not list {s.scheme_id} in its scheme_ids"))
    for ref in [*s.status_evidence, *s.eligibility_pages]:
        doc = docs.get(ref.doc_id)
        if doc is None:
            issues.append(error(loc, f"page ref to unknown doc_id {ref.doc_id!r}"))
        elif doc.pages is not None and ref.page > doc.pages:
            issues.append(error(loc, f"page {ref.page} > {doc.pages} pages in {ref.doc_id}"))
    return issues
