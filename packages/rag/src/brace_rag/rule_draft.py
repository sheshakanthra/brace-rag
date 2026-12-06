"""Draft a rule with an LLM, then check it (docs/04-ELIGIBILITY-ENGINE.md §8).

The model proposes; code disposes. A draft is always ``status: draft``. A condition whose quote is
not on the cited page, or that does not fit the facts registry, is retried once and then replaced
with an ``unclear`` node, so a bad guess can only ever make the engine abstain.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from brace_engine.facts import FactsRegistry
from brace_engine.rules import SchemeRule
from brace_engine.ruleset import RuleSchemaError, check_rule, parse_rule
from brace_rag.corpus.manifest import Document
from brace_rag.corpus.registry import Scheme
from brace_rag.issues import has_errors
from brace_rag.llm import LLM, load_prompt
from brace_rag.quotes import PageText
from brace_rag.rulekit import check_rule_quotes

UNREADABLE = {
    "en": "the eligibility conditions (no usable draft)",
    "ta": "தகுதி நிபந்தனைகள் (வரைவு தயாராகவில்லை)",
}


class DraftError(RuntimeError):
    """There is nothing to draft from."""


@dataclass(frozen=True, slots=True)
class Draft:
    """A checked draft and how it got there."""

    rule: SchemeRule
    retried: bool
    replaced: tuple[str, ...]  # node paths turned into `unclear`


def _facts_text(facts: FactsRegistry) -> str:
    lines: list[str] = []
    for fact_id, f in facts.facts.items():
        extra = f" values={list(f.values)}" if f.values else ""
        extra += f" period={f.period}" if f.period else ""
        lines.append(f"- {fact_id} ({f.type}{extra}): {f.ask.en}")
    return "\n".join(lines)


def source_text(scheme: Scheme, pages: PageText) -> str:
    """The scheme's eligibility pages that have extracted text."""
    blocks: list[str] = []
    for ref in scheme.eligibility_pages:
        text = pages(ref.doc_id, ref.page)
        if text is not None:
            blocks.append(f"### doc_id: {ref.doc_id}, page: {ref.page}\n{text}")
    if not blocks:
        raise DraftError(f"{scheme.scheme_id}: no extracted text for its eligibility pages")
    return "\n\n".join(blocks)


def _assemble(scheme_id: str, reply: object) -> dict[str, Any]:
    """Keep only what a draft may set. Status and review fields never come from a model."""
    body: Mapping[str, Any] = reply if isinstance(reply, dict) else {}
    questions = body.get("open_questions")
    return {
        "scheme_id": scheme_id,
        "version": 1,
        "status": "draft",
        "age_as_of": "application_date",
        "eligibility": body.get("eligibility"),
        "exclusions": body.get("exclusions"),
        "open_questions": [str(q) for q in questions] if isinstance(questions, list) else [],
    }


def _parse(scheme_id: str, reply: str) -> tuple[SchemeRule | None, list[str]]:
    try:
        return parse_rule(_assemble(scheme_id, json.loads(reply))), []
    except json.JSONDecodeError:
        return None, ["the reply is not valid JSON"]
    except RuleSchemaError as exc:
        return None, exc.problems


def _problems(
    rule: SchemeRule,
    facts: FactsRegistry,
    docs: Mapping[str, Document] | None,
    pages: PageText,
) -> dict[str, str]:
    """Node path -> what is wrong with it."""
    out = dict(p.split(": ", 1) for p in check_rule(rule, facts))
    for issue in check_rule_quotes(rule, docs, pages):
        # A draft is made from the page text, so a page without text is a bad cite here.
        if has_errors([issue]) or issue.message.startswith("quote not checked"):
            out.setdefault(issue.where, issue.message)
    return out


def _replace(node: dict[str, Any], path: str, bad: Mapping[str, str], facts: FactsRegistry) -> Any:
    if path in bad:
        if "unclear" in node:
            return {"unclear": {"about": node["unclear"]["about"]}}
        fact = facts.facts.get(node["cond"]["fact"])
        about = UNREADABLE if fact is None else fact.label.model_dump()
        return {"unclear": {"about": about}}
    for kind in ("all", "any"):
        if kind in node:
            kids = [
                _replace(c, f"{path}.{kind}[{i}]", bad, facts) for i, c in enumerate(node[kind])
            ]
            return {kind: kids}
    if "not" in node:
        return {"not": _replace(node["not"], f"{path}.not", bad, facts)}
    return node


def _with_unclear(rule: SchemeRule, bad: Mapping[str, str], facts: FactsRegistry) -> SchemeRule:
    data = rule.model_dump(mode="json", by_alias=True)
    for part in ("eligibility", "exclusions"):
        if data[part] is not None:
            data[part] = _replace(data[part], part, bad, facts)
    data["open_questions"] += [f"Dropped at {path}: {why}" for path, why in bad.items()]
    return parse_rule(data)


def draft_rule(
    scheme: Scheme,
    facts: FactsRegistry,
    docs: Mapping[str, Document] | None,
    pages: PageText,
    llm: LLM,
) -> Draft:
    """Draft one scheme's rule. Raises :class:`DraftError` or ``LLMError``."""
    prompt = load_prompt("rule_draft")
    user = (
        f"Scheme: {scheme.names.en} (scheme_id: {scheme.scheme_id})\n\n"
        f"## Facts\n{_facts_text(facts)}\n\n## Pages\n{source_text(scheme, pages)}\n"
    )
    rule, errors = _parse(scheme.scheme_id, llm.complete(prompt, user))
    bad = _problems(rule, facts, docs, pages) if rule is not None else {}
    retried = rule is None or bool(bad)
    if retried:
        listed = "\n".join(f"- {e}" for e in errors or [f"{p}: {w}" for p, w in bad.items()])
        again = f"{user}\n## Your last reply had these problems. Fix them.\n{listed}\n"
        second, _ = _parse(scheme.scheme_id, llm.complete(prompt, again))
        if second is not None:
            rule, bad = second, _problems(second, facts, docs, pages)
    if rule is None:
        empty = _assemble(scheme.scheme_id, {"eligibility": {"unclear": {"about": UNREADABLE}}})
        return Draft(parse_rule(empty), retried, ("eligibility",))
    if bad:
        rule = _with_unclear(rule, bad, facts)
    return Draft(rule, retried, tuple(bad))
