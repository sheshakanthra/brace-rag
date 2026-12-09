"""``brace rules review <scheme_id>``: the HUMAN verifies a rule, one citation at a time.

This is the only code that writes ``status: verified``. It needs an interactive terminal and a
``REVIEWER_NAME``, so nothing can pipe its way through. The logic takes its terminal as an argument
and is tested with scripted answers on invented rules only.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal, Protocol

from brace_engine.facts import FactsRegistry
from brace_engine.render import condition_text
from brace_engine.rules import Cite, CondNode, SchemeRule
from brace_engine.ruleset import RuleSchemaError, RuleSet, build_ruleset, check_rule, parse_rule
from brace_engine.scenarios import ScenarioFile, run_scenarios
from brace_rag.corpus.manifest import Document
from brace_rag.quotes import PageText
from brace_rag.rulekit import check_rule_quotes, dump_rule
from brace_rag.yamlio import YamlFileError, read_yaml, write_text_atomic

Action = Literal["accept", "edit", "unclear", "skip", "quit"]
CONTEXT_CHARS = 300
CONFIRM = "VERIFY"


class Terminal(Protocol):
    """What the review needs from the screen. The Rich version is in ``rules_cmd``."""

    def show(self, text: str) -> None:
        """Print a paragraph."""
        ...

    def choose(self, actions: list[Action]) -> Action:
        """Ask for one of ``actions``."""
        ...

    def ask(self, prompt: str) -> str:
        """Ask for free text."""
        ...

    def edit(self, path: Path) -> None:
        """Open ``path`` in the reviewer's editor and wait."""
        ...


@dataclass(frozen=True, slots=True)
class Review:
    """Everything one review needs. ``scenarios`` is re-read after edits."""

    rule_path: Path
    tests_path: Path
    facts: FactsRegistry
    docs: dict[str, Document] | None
    pages: PageText
    reviewer: str
    today: date


@dataclass(frozen=True, slots=True)
class Step:
    """One thing to review: a condition, an unclear node or a display line."""

    path: str
    text_en: str
    text_ta: str
    cite: Cite | None
    can_mark_unclear: bool


def _steps(rule: SchemeRule, facts: FactsRegistry) -> list[Step]:
    steps: list[Step] = []
    for path, leaf in rule.leaves():
        if isinstance(leaf, CondNode):
            t = condition_text(leaf.cond, facts)
            steps.append(Step(path, t.en, t.ta, leaf.cite, can_mark_unclear=True))
        else:
            about = leaf.unclear.about
            steps.append(
                Step(
                    path,
                    f"UNCLEAR: {about.en}",
                    f"தெளிவில்லை: {about.ta}",
                    leaf.unclear.cite,
                    can_mark_unclear=False,
                )
            )
    for path, item in rule.display.items():
        steps.append(Step(path, item.en, item.ta, item.cite, can_mark_unclear=False))
    return steps


def context(cite: Cite, pages: PageText) -> str:
    """The page text around the quote (the whole page if the exact quote is not found)."""
    text = pages(cite.doc_id, cite.page)
    if text is None:
        return "(no page text available)"
    flat, quote = " ".join(text.split()), " ".join(cite.quote.split())
    at = flat.casefold().find(quote.casefold())
    if at < 0:
        return flat
    end = at + len(quote)
    before, after = flat[max(0, at - CONTEXT_CHARS) : at], flat[end : end + CONTEXT_CHARS]
    return f"…{before}>>>{flat[at:end]}<<<{after}…"


def _load(review: Review) -> tuple[SchemeRule | None, str, list[str]]:
    text = review.rule_path.read_text(encoding="utf-8")
    try:
        rule = parse_rule(read_yaml(review.rule_path))
    except (YamlFileError, RuleSchemaError) as exc:
        return None, text, [str(exc)]
    problems = check_rule(rule, review.facts)
    # Page text must be present: a human cannot verify a quote nobody could check.
    problems += [
        f"{i.where}: {i.message}"
        for i in check_rule_quotes(rule, review.docs, review.pages)
        if i.level == "error" or i.message.startswith("quote not checked")
    ]
    if rule.scheme_id != review.rule_path.stem:
        problems.append("scheme_id does not match the file name")
    return rule, text, problems


def mark_unclear(rule: SchemeRule, path: str, facts: FactsRegistry) -> SchemeRule:
    """``rule`` with the condition at ``path`` turned into an ``unclear`` node (same cite)."""
    data = rule.model_dump(mode="json", by_alias=True)
    node: Any = data
    keys = re.findall(r"[a-z_]+|\d+", path)
    for key in keys[:-1]:
        node = node[int(key) if key.isdigit() else key]
    last = int(keys[-1]) if keys[-1].isdigit() else keys[-1]
    old = node[last]
    fact = facts.facts[old["cond"]["fact"]]
    node[last] = {"unclear": {"about": fact.label.model_dump(), "cite": old["cite"]}}
    data |= {"status": "draft", "verified_by": None, "verified_on": None}
    return parse_rule(data)


def _header(text: str) -> str:
    """The file's own leading comments (minus the schema line, which ``dump_rule`` writes)."""
    lines: list[str] = []
    for line in text.splitlines():
        if not line.startswith("#"):
            break
        if "yaml-language-server" not in line:
            lines.append(line + "\n")
    return "".join(lines)


def stamp(text: str, reviewer: str, today: date) -> str:
    """``text`` marked verified. Only the status lines change; comments and layout stay."""
    body = re.sub(r"(?m)^verified_(by|on):.*\n", "", text)
    name = reviewer.replace("\\", "\\\\").replace('"', '\\"')
    lines = f'status: verified\nverified_by: "{name}"\nverified_on: {today.isoformat()}'
    out, n = re.subn(r"(?m)^status:.*$", lambda _: lines, body, count=1)
    if n != 1:
        raise ValueError("no top-level status line")
    return out


def _scenario_failures(review: Review, rule: SchemeRule) -> list[str]:
    ruleset: RuleSet = build_ruleset(review.facts, [rule])
    try:
        file = ScenarioFile.model_validate(read_yaml(review.tests_path))
    except (YamlFileError, ValueError) as exc:
        return [f"scenario file: {exc}"]
    return run_scenarios(file, ruleset)


def _walk(review: Review, rule: SchemeRule, text: str, ui: Terminal) -> str:
    """Go through every step. ``accepted``, ``changed`` (start again), ``skipped`` or ``quit``."""
    skipped = False
    steps = _steps(rule, review.facts)
    for n, step in enumerate(steps, start=1):
        ui.show(f"[{n}/{len(steps)}] {step.path}\nEN: {step.text_en}\nTA: {step.text_ta}")
        if step.cite is None:
            ui.show("No citation.")
        else:
            ui.show(f"{step.cite.doc_id} p{step.cite.page}: {context(step.cite, review.pages)}")
        actions: list[Action] = ["accept", "edit", "skip", "quit"]
        if step.can_mark_unclear:
            actions.insert(2, "unclear")
        action = ui.choose(actions)
        if action == "quit":
            return "quit"
        if action == "edit":
            ui.edit(review.rule_path)
            return "changed"
        if action == "unclear":
            changed = mark_unclear(rule, step.path, review.facts)
            write_text_atomic(review.rule_path, dump_rule(changed, _header(text)))
            return "changed"
        skipped = skipped or action == "skip"
    return "skipped" if skipped else "accepted"


def review_rule(review: Review, ui: Terminal) -> bool:
    """Run a review. True only if the rule was verified."""
    while True:
        rule, text, problems = _load(review)
        if rule is None or problems:
            ui.show("The rule file has problems:\n" + "\n".join(f"- {p}" for p in problems))
            if ui.choose(["edit", "quit"]) == "quit":
                return False
            ui.edit(review.rule_path)
            continue
        ui.show(f"{rule.scheme_id}: {rule.status}")
        for question in rule.open_questions:
            ui.show(f"Open question: {question}")
        outcome = _walk(review, rule, text, ui)
        if outcome == "changed":
            ui.show("The file changed, so the review starts again.")
            continue
        if outcome != "accepted":
            ui.show("Not verified: not every item was accepted.")
            return False
        return _finish(review, rule, text, ui)


def _finish(review: Review, rule: SchemeRule, text: str, ui: Terminal) -> bool:
    failures = _scenario_failures(review, rule)
    if failures:
        ui.show("Not verified: scenario tests fail.\n" + "\n".join(f"- {f}" for f in failures))
        return False
    ui.show("Every item accepted. Scenario tests pass.")
    if ui.ask(f"Type {CONFIRM} to verify {rule.scheme_id} as {review.reviewer}") != CONFIRM:
        ui.show("Not verified.")
        return False
    if review.rule_path.read_text(encoding="utf-8") != text:
        ui.show("Not verified: the file changed during the review. Run the review again.")
        return False
    write_text_atomic(review.rule_path, stamp(text, review.reviewer, review.today))
    ui.show(f"Verified: {review.rule_path.name}")
    return True


def check_reviewer(
    is_tty: bool, name: str, warn: Callable[[str], None], command: str = "brace rules review"
) -> bool:
    """A person at a keyboard, with a name?"""
    if not is_tty:
        warn(f"`{command}` is for a person: run it in an interactive terminal.")
        return False
    if not name.strip():
        warn("Set REVIEWER_NAME first (for example in your shell): it is stored with the review.")
        return False
    return True
