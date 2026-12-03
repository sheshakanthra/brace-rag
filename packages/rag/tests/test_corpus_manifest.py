"""Manifest model, official-host policy, round-trip writes and ``check_manifest`` findings."""

from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml
from corpus_factories import doc_dict, manifest_dict
from pydantic import ValidationError

from brace_rag.corpus.manifest import (
    Manifest,
    check_manifest,
    is_official_url,
    load_manifest,
    save_manifest,
)
from brace_rag.issues import has_errors
from brace_rag.yamlio import YamlFileError, read_yaml


@pytest.mark.parametrize(
    ("url", "ok"),
    [
        ("https://cms.tn.gov.in/x.pdf", True),
        ("https://pmkisan.gov.in/Documents/a.pdf", True),
        ("https://tiruvallur.nic.in/a.pdf", True),
        ("http://cms.tn.gov.in/x.pdf", False),  # not https
        ("https://example.com/x.pdf", False),
        ("https://gov.in.evil.com/x.pdf", False),  # suffix trick
        ("https://notgov.in/x.pdf", False),
    ],
)
def test_official_url_policy(url: str, ok: bool) -> None:
    assert is_official_url(url) is ok


def test_valid_manifest_parses() -> None:
    m = Manifest.model_validate(manifest_dict(doc_dict("a-en"), doc_dict("b-ta", lang="ta")))
    assert set(m.by_id()) == {"a-en", "b-ta"}
    assert m.scheme_ids() == {"scheme-a"}
    assert m.documents[0].filename == "a-en.pdf"


@pytest.mark.parametrize(
    ("override", "needle"),
    [
        ({"doc_id": "Bad_ID"}, "doc_id"),
        ({"lang": "hi"}, "lang"),
        ({"source_url": "https://example.com/a.pdf"}, "official host"),
        ({"landing_url": "https://example.com/"}, "landing_url"),
        ({"sha256": "abc"}, "sha256"),
        ({"pages": 0}, "pages"),
        ({"scheme_ids": []}, "scheme_ids"),
        ({"scheme_ids": ["Not-Kebab"]}, "kebab"),
        ({"scheme_ids": ["a", "a"]}, "duplicate"),
        ({"surprise": 1}, "surprise"),
    ],
)
def test_document_rejects_bad_fields(override: dict[str, Any], needle: str) -> None:
    with pytest.raises(ValidationError) as exc:
        Manifest.model_validate(manifest_dict(doc_dict(**override)))
    assert needle in str(exc.value)


def test_manifest_cross_refs() -> None:
    with pytest.raises(ValidationError, match="duplicate doc_id"):
        Manifest.model_validate(manifest_dict(doc_dict("a"), doc_dict("a")))
    with pytest.raises(ValidationError, match="supersedes unknown"):
        Manifest.model_validate(manifest_dict(doc_dict("a", supersedes=["zzz"])))
    with pytest.raises(ValidationError, match="cannot supersede itself"):
        Manifest.model_validate(manifest_dict(doc_dict("a", supersedes=["a"])))


def test_save_and_load_round_trip_keeps_unicode_and_dates(tmp_path: Path) -> None:
    path = tmp_path / "manifest.yaml"
    m = Manifest.model_validate(
        manifest_dict(
            doc_dict(
                "a", title={"en": "A", "ta": "கொள்கை விளக்கக் குறிப்பு"}, published_on="2026-03-01"
            )
        )
    )
    save_manifest(path, m)
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Corpus manifest")
    assert "கொள்கை விளக்கக் குறிப்பு" in text  # not \u-escaped
    assert "published_on: 2026-03-01" in text  # a YAML date, not a quoted string
    assert load_manifest(path) == m
    assert not (tmp_path / "manifest.yaml.tmp").exists()


def test_check_manifest_reports_instead_of_raising(tmp_path: Path) -> None:
    path = tmp_path / "manifest.yaml"
    assert check_manifest(path)[0].message.endswith("file not found")

    path.write_text("version: [unclosed", encoding="utf-8")
    assert "invalid YAML" in check_manifest(path)[0].message

    path.write_text(yaml.safe_dump(manifest_dict(doc_dict(lang="xx"))), encoding="utf-8")
    issues = check_manifest(path, label="data/manifest.yaml")
    assert has_errors(issues)
    assert issues[0].where.startswith("data/manifest.yaml.documents.0.lang")


def test_check_manifest_cross_checks_and_warns(tmp_path: Path) -> None:
    path = tmp_path / "manifest.yaml"
    path.write_text(yaml.safe_dump(manifest_dict(doc_dict(scheme_ids=["ghost"]))), encoding="utf-8")
    issues = check_manifest(path, known_scheme_ids={"scheme-a"})
    errors = [i for i in issues if i.level == "error"]
    assert len(errors) == 1
    assert "ghost" in errors[0].message
    warnings = {i.message for i in issues if i.level == "warning"}
    assert any("title.ta" in w for w in warnings)
    assert any("published_on" in w for w in warnings)
    assert any("not fetched" in w for w in warnings)

    complete = doc_dict(
        title={"en": "A", "ta": "அ"}, published_on=date(2026, 3, 1), sha256="0" * 64, pages=3
    )
    path.write_text(yaml.safe_dump(manifest_dict(complete)), encoding="utf-8")
    assert check_manifest(path, known_scheme_ids={"scheme-a"}) == []


def test_read_yaml_errors(tmp_path: Path) -> None:
    with pytest.raises(YamlFileError, match="not found"):
        read_yaml(tmp_path / "missing.yaml")
