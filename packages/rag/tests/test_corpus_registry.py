"""Scheme registry and D1 selection models, and their cross-checks with the manifest."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from corpus_factories import doc_dict, manifest_dict, scheme_dict
from pydantic import ValidationError

from brace_rag.corpus.manifest import Manifest
from brace_rag.corpus.registry import SchemeRegistry, check_registry, load_selected
from brace_rag.issues import Issue, error, from_validation_error, has_errors, warning


def write(path: Path, data: Any) -> Path:
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return path


def registry(*schemes: dict[str, Any]) -> dict[str, Any]:
    return {"version": 1, "schemes": list(schemes) or [scheme_dict()]}


MANIFEST = Manifest.model_validate(manifest_dict(doc_dict("doc-a-en", pages=10)))


def test_valid_registry_has_no_issues(tmp_path: Path) -> None:
    path = write(tmp_path / "registry.yaml", registry())
    reg, issues = check_registry(path, MANIFEST, {"scheme-a"})
    assert reg is not None
    assert reg.ids() == {"scheme-a"}
    assert issues == []


@pytest.mark.parametrize(
    ("override", "needle"),
    [
        ({"level": "district"}, "level"),
        ({"categories": ["fun"]}, "categories"),
        ({"beneficiary_tags": []}, "beneficiary_tags"),
        ({"doc_ids": []}, "doc_ids"),
        ({"scheme_status": "maybe"}, "scheme_status"),
        ({"names": {"en": ""}}, "names"),
    ],
)
def test_schema_errors(tmp_path: Path, override: dict[str, Any], needle: str) -> None:
    path = write(tmp_path / "registry.yaml", registry(scheme_dict(**override)))
    reg, issues = check_registry(path, None, None)
    assert reg is None
    assert has_errors(issues)
    assert any(needle in i.where for i in issues)


def test_duplicate_scheme_ids() -> None:
    with pytest.raises(ValidationError, match="duplicate scheme_id"):
        SchemeRegistry.model_validate(registry(scheme_dict(), scheme_dict()))


def test_cross_checks(tmp_path: Path) -> None:
    bad = scheme_dict(
        "scheme-b",
        names={"en": "B", "ta": None},
        department={"en": "Dept", "ta": None},
        doc_ids=["doc-a-en", "ghost-doc"],
        status_evidence=[{"doc_id": "doc-a-en", "page": 99}, {"doc_id": "nope", "page": 1}],
        aliases={"en": ["Scheme scheme-a"], "ta": [], "tanglish": []},
        needs_review=True,
    )
    path = write(tmp_path / "registry.yaml", registry(scheme_dict(), bad))
    _, issues = check_registry(
        path, MANIFEST, {"scheme-a", "scheme-c"}, label="rules/registry.yaml"
    )
    text = [str(i) for i in issues]

    def has(level: str, needle: str) -> bool:
        return any(t.startswith(level.upper()) and needle in t for t in text)

    assert has("error", "'ghost-doc' is not in data/manifest.yaml")
    assert has("error", "doc-a-en does not list scheme-b")
    assert has("error", "page 99 > 10 pages")
    assert has("error", "unknown doc_id 'nope'")
    assert has("error", "selected scheme 'scheme-c' is missing")
    assert has("warning", "names.ta missing")
    assert has("warning", "department.ta missing")
    assert has("warning", "not in data/schemes.selected.yaml")
    assert has("warning", "also used by scheme-a")
    assert has("warning", "1 scheme(s) still need review")
    assert all(i.where.startswith("rules/registry.yaml") for i in issues)


def test_unreadable_registry(tmp_path: Path) -> None:
    _, issues = check_registry(tmp_path / "missing.yaml", None, None)
    assert "file not found" in issues[0].message


def test_selected_schemes(tmp_path: Path) -> None:
    path = write(
        tmp_path / "selected.yaml",
        {
            "version": 1,
            "decided_on": "2026-12-03",
            "decision": "x",
            "schemes": [{"candidate": 1, "scheme_id": "scheme-a", "name_en": "A"}],
        },
    )
    assert load_selected(path).ids() == {"scheme-a"}


def test_issue_helpers() -> None:
    issues: list[Issue] = [warning("w", "careful"), error("e", "broken")]
    assert has_errors(issues)
    assert not has_errors(issues[:1])
    assert str(issues[1]) == "ERROR   e: broken"
    with pytest.raises(ValidationError) as exc:
        SchemeRegistry.model_validate({"version": 0, "schemes": []})
    assert from_validation_error("file", exc.value)[0].where == "file.version"
