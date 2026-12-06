"""Rule files on disk: load, validate and write ``rules/`` (docs/04-ELIGIBILITY-ENGINE.md §3, §8).

The engine is pure, so all file I/O for it lives here (ADR-017, ADR-026). The CLI uses
:func:`check_rules`, which reports every problem; the API uses :func:`load_rulebook`, which refuses
to start on any.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import ValidationError

from brace_engine.facts import FactsRegistry, parse_facts
from brace_engine.rules import Cite, CondNode, SchemeRule
from brace_engine.ruleset import RuleSchemaError, RuleSet, build_ruleset, check_rule, parse_rule
from brace_engine.scenarios import ScenarioFile, run_scenarios
from brace_rag.corpus.manifest import Document, Manifest
from brace_rag.corpus.registry import SchemeRegistry, load_registry
from brace_rag.ingest.normalize import extract_numbers
from brace_rag.issues import Issue, error, from_validation_error, warning
from brace_rag.quotes import PageText, missing_digits, quote_score
from brace_rag.yamlio import YamlFileError, read_yaml

QUOTE_MIN_SCORE = 95  # docs/04 §8: a rule's quote is on the cited page, fuzzy >= 95
MIN_SCENARIOS = 3
_NUMBER_WORDS = {
    w: n
    for n, w in enumerate(
        ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"), start=1
    )
}


class RulebookError(ValueError):
    """The rule files cannot be loaded."""


@dataclass(frozen=True, slots=True)
class Rulebook:
    """Everything the API needs to evaluate and describe schemes."""

    ruleset: RuleSet
    registry: SchemeRegistry


def load_rulebook(rules_dir: Path) -> Rulebook:
    """Load facts, registry and rules. Raises :class:`RulebookError` on any problem."""
    try:
        facts = parse_facts(read_yaml(rules_dir / "facts.yaml"))
        registry = load_registry(rules_dir / "registry.yaml")
        rules = [parse_rule(read_yaml(p)) for p in sorted((rules_dir / "schemes").glob("*.yaml"))]
        ruleset = build_ruleset(facts, rules)
    except (YamlFileError, ValidationError, RuleSchemaError) as exc:
        raise RulebookError(str(exc)) from exc
    strangers = sorted({r.scheme_id for r in ruleset.rules} - registry.ids())
    if strangers:
        raise RulebookError(f"rules for schemes that are not in the registry: {strangers}")
    return Rulebook(ruleset, registry)


# --------------------------------------------------------------------------- validation
def check_cite(cite: Cite, docs: Mapping[str, Document] | None, pages: PageText) -> list[Issue]:
    """Problems with one citation. ``where`` is left empty for the caller to fill in."""
    ref = f"{cite.doc_id} p{cite.page}"
    if docs is not None:
        doc = docs.get(cite.doc_id)
        if doc is None:
            return [error("", f"doc_id {cite.doc_id!r} is not in the manifest")]
        if doc.pages is not None and cite.page > doc.pages:
            return [error("", f"page {cite.page} > {doc.pages} pages in {cite.doc_id}")]
    text = pages(cite.doc_id, cite.page)
    if text is None:
        return [warning("", f"quote not checked: no extracted text for {ref}")]
    score = quote_score(cite.quote, text)
    if score < QUOTE_MIN_SCORE:
        return [error("", f"quote not on {ref} (best match {score:.0f} < {QUOTE_MIN_SCORE})")]
    wrong = missing_digits(cite.quote, text)
    return [error("", f"numbers {wrong} in the quote are not on {ref}")] if wrong else []


def _unquoted_numbers(node: CondNode) -> list[float]:
    """Numbers the condition tests that its quote does not state (worth a second look)."""
    value = node.cond.value
    values = value if isinstance(value, tuple) else (value,)
    quote = node.cite.quote
    stated = {m.value for m in extract_numbers(quote)}
    stated |= {float(_NUMBER_WORDS[w]) for w in quote.casefold().split() if w in _NUMBER_WORDS}
    numbers = [float(v) for v in values if isinstance(v, int | float) and not isinstance(v, bool)]
    return [n for n in numbers if n not in stated]


def check_rule_quotes(
    rule: SchemeRule, docs: Mapping[str, Document] | None, pages: PageText
) -> list[Issue]:
    """Every citation problem in a rule; ``where`` is the node path."""
    issues: list[Issue] = []
    for path, cite in rule.cites():
        if cite is None:
            issues.append(warning(path, "unclear node without a cite"))
            continue
        issues += [Issue(i.level, path, i.message) for i in check_cite(cite, docs, pages)]
    for path, leaf in rule.leaves():
        if isinstance(leaf, CondNode) and (odd := _unquoted_numbers(leaf)):
            issues.append(warning(path, f"value {odd} is not stated in the quote"))
    return issues


def _read_rule(
    path: Path, where: str, facts: FactsRegistry
) -> tuple[SchemeRule | None, list[Issue]]:
    try:
        rule = parse_rule(read_yaml(path))
    except YamlFileError as exc:
        return None, [error(where, str(exc))]
    except RuleSchemaError as exc:
        return None, [error(where, p) for p in exc.problems]
    problems = [
        error(f"{where}#{p.split(': ', 1)[0]}", p.split(": ", 1)[1])
        for p in check_rule(rule, facts)
    ]
    if rule.scheme_id != path.stem:
        problems.append(error(where, f"scheme_id {rule.scheme_id!r} does not match the file name"))
    return (None if problems else rule), problems


def _check_scenarios(
    tests_dir: Path, scheme_ids: list[str], ruleset: RuleSet, label: str
) -> list[Issue]:
    issues: list[Issue] = []
    for scheme_id in scheme_ids:
        where = f"{label}/{scheme_id}.yaml"
        try:
            file = ScenarioFile.model_validate(read_yaml(tests_dir / f"{scheme_id}.yaml"))
        except YamlFileError:
            issues.append(error(where, "missing or invalid YAML: every rule needs scenario tests"))
            continue
        except ValidationError as exc:
            issues += from_validation_error(where, exc)
            continue
        if file.scheme_id != scheme_id:
            issues.append(error(where, f"scheme_id {file.scheme_id!r} does not match the file"))
        if len(file.cases) < MIN_SCENARIOS:
            issues.append(error(where, f"{len(file.cases)} case(s), need >= {MIN_SCENARIOS}"))
        issues += [error(where, f) for f in run_scenarios(file, ruleset)]
        pending = sum(c.needs_review for c in file.cases)
        if pending:
            issues.append(warning(where, f"{pending} of {len(file.cases)} case(s) need review"))
    return issues


def check_rules(
    rules_dir: Path,
    facts: FactsRegistry,
    registry: SchemeRegistry,
    manifest: Manifest | None,
    pages: PageText,
) -> tuple[RuleSet | None, list[Issue]]:
    """Validate every rule file and scenario file. The rule set is None when any file is broken."""
    issues: list[Issue] = []
    rules: list[SchemeRule] = []
    docs = manifest.by_id() if manifest is not None else None
    for path in sorted((rules_dir / "schemes").glob("*.yaml")):
        where = f"rules/schemes/{path.name}"
        rule, problems = _read_rule(path, where, facts)
        issues += problems
        if rule is None:
            continue
        rules.append(rule)
        if rule.scheme_id not in registry.ids():
            issues.append(error(where, "scheme is not in rules/registry.yaml"))
        for i in check_rule_quotes(rule, docs, pages):
            issues.append(Issue(i.level, f"{where}#{i.where}", i.message))
    have = {p.stem for p in (rules_dir / "schemes").glob("*.yaml")}
    for s in registry.schemes:
        if s.scheme_status == "active" and s.scheme_id not in have:
            issues.append(
                error(f"rules/schemes/{s.scheme_id}.yaml", "active scheme has no rule file")
            )
    if len(rules) != len(have):
        return None, issues
    ruleset = build_ruleset(facts, rules)
    ids = [r.scheme_id for r in ruleset.rules]
    issues += _check_scenarios(rules_dir / "tests", ids, ruleset, "rules/tests")
    return ruleset, issues


# --------------------------------------------------------------------------- writing
class _Flow(dict[str, Any]):
    """A mapping written on one line: ``{fact: age_years, op: gte, value: 60}``."""


class _Dumper(yaml.SafeDumper):
    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:  # noqa: ARG002
        super().increase_indent(flow, False)


def _flow(dumper: yaml.SafeDumper, data: _Flow) -> yaml.Node:
    return dumper.represent_mapping("tag:yaml.org,2002:map", data, flow_style=True)


_Dumper.add_representer(_Flow, _flow)


def _compact(value: object) -> object:
    if isinstance(value, dict):
        data = cast("dict[str, object]", value)
        kids = {k: _compact(v) for k, v in data.items() if v is not None}
        nested = any(isinstance(v, dict | list) and k != "value" for k, v in kids.items())
        return kids if nested else _Flow(kids)
    if isinstance(value, list):
        return [_compact(v) for v in cast("list[object]", value)]
    return value


def dump_compact(data: object) -> str:
    """YAML with leaf mappings on one line, so a condition and its cite read as a unit."""
    return yaml.dump(
        _compact(data), Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=10_000
    )


def dump_rule(rule: SchemeRule, header: str = "") -> str:
    """A rule file. Review fields are written only when set, and only the review tool sets them."""
    data = rule.model_dump(mode="json", by_alias=True)
    for key in ("exclusions", "effective_from", "verified_by", "verified_on", "review_notes"):
        if data[key] is None:
            del data[key]
    if not data["open_questions"]:
        del data["open_questions"]
    data["display"] = {k: v for k, v in data["display"].items() if v}
    lines = [f"# yaml-language-server: $schema=../schema/rule.schema.json\n{header}"]
    for key, value in data.items():
        if key in ("eligibility", "exclusions", "display", "open_questions") and value:
            lines.append("\n" + dump_compact({key: value}))
        elif key != "display":
            lines.append(yaml.safe_dump({key: value}, allow_unicode=True))
    return "".join(lines)
