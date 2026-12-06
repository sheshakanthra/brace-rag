"""Markdown review aids for the rules: RULES_DRAFT_SUMMARY.md and RULES_RENDERED.md."""

from collections.abc import Mapping

from brace_engine.render import RenderedNode, render_rule
from brace_engine.rules import (
    AllNode,
    AnyNode,
    CondNode,
    DisplayItem,
    Node,
    NotNode,
    SchemeRule,
    UnclearNode,
)
from brace_engine.ruleset import RuleSet
from brace_engine.scenarios import ScenarioFile
from brace_rag.corpus.registry import Scheme, SchemeRegistry


def reachable(node: Node) -> tuple[bool, bool]:
    """Can the node ever be TRUE, and can it ever be FALSE? (``unclear`` is never either.)"""
    if isinstance(node, CondNode):
        return True, True
    if isinstance(node, UnclearNode):
        return False, False
    if isinstance(node, NotNode):
        true, false = reachable(node.not_)
        return false, true
    kids = [reachable(c) for c in (node.all if isinstance(node, AllNode) else node.any)]
    if isinstance(node, AnyNode):
        return any(t for t, _ in kids), all(f for _, f in kids)
    return all(t for t, _ in kids), any(f for _, f in kids)


def can_be_eligible(rule: SchemeRule) -> bool:
    """True if some answers could give ELIGIBLE once the rule is verified."""
    ok = reachable(rule.eligibility)[0]
    return ok and (rule.exclusions is None or reachable(rule.exclusions)[1])


def _counts(rule: SchemeRule) -> tuple[int, int]:
    leaves = [leaf for _, leaf in rule.leaves()]
    conds = sum(isinstance(leaf, CondNode) for leaf in leaves)
    return conds, len(leaves) - conds


def _by_id(registry: SchemeRegistry) -> dict[str, Scheme]:
    return {s.scheme_id: s for s in registry.schemes}


def draft_summary(
    ruleset: RuleSet, registry: SchemeRegistry, scenarios: Mapping[str, ScenarioFile]
) -> str:
    """Per scheme: status, conditions, unclear nodes, scenario counts and open questions."""
    names = _by_id(registry)
    reach = [can_be_eligible(r) for r in ruleset.rules]
    verified = sum(r.status == "verified" for r in ruleset.rules)
    lines = [
        "# Rule drafts: summary",
        "",
        "Written by `uv run brace rules draft`. Do not edit by hand.",
        "",
        f"- Rules version `{ruleset.version}`: {len(ruleset.rules)} rules, {verified} verified.",
        f"- **{sum(reach)} of {len(reach)} rules can reach ELIGIBLE.** The others always stop at"
        " UNKNOWN (RULE_UNCLEAR) or NOT_ELIGIBLE, because the documents leave something undefined."
        " Their open questions say what.",
        "",
        "| Scheme | Status | Conditions | Unclear | Can be ELIGIBLE | Cases: human / generated |",
        "|---|---|---|---|---|---|",
    ]
    for rule, ok in zip(ruleset.rules, reach, strict=True):
        conds, unclear = _counts(rule)
        file = scenarios.get(rule.scheme_id)
        cases = file.cases if file is not None else ()
        human = sum(c.origin == "human" for c in cases)
        lines.append(
            f"| `{rule.scheme_id}` | {rule.status} | {conds} | {unclear} | "
            f"{'yes' if ok else 'no'} | {human} / {len(cases) - human} |"
        )
    lines += ["", "## Open questions", ""]
    for rule in ruleset.rules:
        if rule.open_questions:
            lines.append(f"**{names[rule.scheme_id].names.en}** (`{rule.scheme_id}`)")
            lines += [f"- {q}" for q in rule.open_questions] + [""]
    return "\n".join(lines).rstrip() + "\n"


def _tree(node: RenderedNode, depth: int, *, tamil: bool) -> list[str]:
    text = node.text.ta if tamil else node.text.en
    ref = "" if node.cite is None else f" `{node.cite.doc_id} p{node.cite.page}`"
    lines = [f"{'  ' * depth}- {text}{ref}"]
    for child in node.children:
        lines += _tree(child, depth + 1, tamil=tamil)
    return lines


def _display_lines(items: tuple[tuple[str, DisplayItem], ...], *, tamil: bool) -> list[str]:
    return [
        f"- {path.removeprefix('display.')}: {item.ta if tamil else item.en} "
        f"`{item.cite.doc_id} p{item.cite.page}`"
        for path, item in items
    ]


def rendered_rules(ruleset: RuleSet, registry: SchemeRegistry) -> str:
    """Every rule as readable English and Tamil, with the quotes behind it."""
    names = _by_id(registry)
    lines = [
        "# Rules in plain language",
        "",
        "Written by `uv run brace rules render`. Do not edit by hand.",
        f"Rules version `{ruleset.version}`.",
        "",
    ]
    for rule in ruleset.rules:
        s = names[rule.scheme_id]
        r = render_rule(rule, ruleset.facts)
        lines += [f"## {s.names.en}", "", f"`{rule.scheme_id}` · {rule.status}", ""]
        for tamil, title, eligible, excluded, shown in (
            (False, s.names.en, "Who qualifies", "Who is excluded", "Shown on the scheme page"),
            (True, s.names.ta or "", "யார் தகுதியுடையவர்", "யாருக்கு இல்லை", "திட்டப் பக்கத்தில்"),
        ):
            lines += [f"**{title}**", "", f"{eligible}:", ""]
            lines += _tree(r.eligibility, 0, tamil=tamil)
            if r.exclusions is not None:
                lines += ["", f"{excluded}:", "", *_tree(r.exclusions, 0, tamil=tamil)]
            items = rule.display.items()
            if items:
                lines += ["", f"{shown}:", "", *_display_lines(items, tamil=tamil)]
            lines.append("")
        cites = dict.fromkeys(c for _, c in rule.cites() if c is not None)
        lines += ["Quotes:", ""]
        lines += [f'- `{c.doc_id} p{c.page}`: "{c.quote}"' for c in cites]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
