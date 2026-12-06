"""`brace rules ...`: the commands, and the review logic with scripted answers.

The review tests use an invented rule in a temporary folder. Nothing here touches rules/schemes.
"""

import shutil
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from brace_cli.main import app
from brace_cli.paths import find_root
from brace_cli.rules_review import (
    CONFIRM,
    Action,
    Review,
    check_reviewer,
    context,
    mark_unclear,
    review_rule,
    stamp,
)
from brace_engine.facts import parse_facts
from brace_engine.rules import Cite, UnclearNode
from brace_engine.ruleset import parse_rule
from brace_rag.rulekit import dump_rule

runner = CliRunner()
REPO = find_root(Path(__file__).resolve().parent)


# --------------------------------------------------------------------------- commands
@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    """The committed rules without page text (as in CI): quotes are warnings, not errors."""
    (tmp_path / "pyproject.toml").write_text("[tool.uv.workspace]\nmembers = []\n")
    for rel in ("data/manifest.yaml", "data/schemes.selected.yaml", "config/thresholds.yaml"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, tmp_path / rel)
    shutil.copytree(REPO / "rules", tmp_path / "rules")
    return tmp_path


def invoke(*args: str) -> tuple[int, str]:
    result = runner.invoke(app, ["rules", *args])
    return result.exit_code, result.output


def test_validate_without_page_text(scratch: Path) -> None:
    code, out = invoke("validate", "--root", str(scratch))
    assert code == 0, out
    assert "quote not checked" in out
    assert "22 rule(s)" in out


def test_validate_fails_on_a_wrong_scenario(scratch: Path) -> None:
    path = scratch / "rules/tests/cmchis.yaml"
    data = yaml.safe_load(path.read_text("utf-8"))
    data["cases"][0]["expect"] = "NOT_ELIGIBLE"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    code, out = invoke("validate", "--root", str(scratch))
    assert code == 1
    assert "rules/tests/cmchis.yaml" in out


def test_draft_all_keeps_existing_rules_and_writes_the_summary(scratch: Path) -> None:
    before = {p: p.read_bytes() for p in (scratch / "rules").rglob("*.yaml")}
    code, out = invoke("draft", "--all", "--chain", "", "--root", str(scratch))
    assert code == 0, out
    assert out.count("kept     ") == 22
    assert (scratch / "docs/reports/RULES_DRAFT_SUMMARY.md").exists()
    assert {p: p.read_bytes() for p in before} == before


def test_draft_without_a_provider_fails_clearly(scratch: Path) -> None:
    (scratch / "rules/schemes/cmchis.yaml").unlink()
    code, out = invoke("draft", "cmchis", "--chain", "", "--root", str(scratch))
    assert code == 1
    assert "FAILED   cmchis" in out


def test_draft_force_never_touches_a_verified_rule(scratch: Path) -> None:
    path = scratch / "rules/schemes/cmchis.yaml"  # a temporary copy
    text = stamp(path.read_text("utf-8"), "Test Fixture", date(2026, 1, 1))
    path.write_text(text, encoding="utf-8", newline="\n")
    code, out = invoke("draft", "cmchis", "--force", "--chain", "", "--root", str(scratch))
    assert code == 0, out
    assert "kept     cmchis (verified)" in out
    assert path.read_text("utf-8") == text


@pytest.mark.parametrize("args", [(), ("cmchis", "--all"), ("ghost",)])
def test_draft_needs_one_scheme_or_all(scratch: Path, args: tuple[str, ...]) -> None:
    code, _ = invoke("draft", *args, "--root", str(scratch))
    assert code == 2


def test_render(scratch: Path) -> None:
    code, out = invoke("render", "--root", str(scratch))
    assert code == 0, out
    text = (scratch / "docs/reports/RULES_RENDERED.md").read_text("utf-8")
    assert text.count("Who qualifies:") == text.count("யார் தகுதியுடையவர்:") == 22


def test_render_refuses_broken_rules(scratch: Path) -> None:
    (scratch / "rules/schemes/cmchis.yaml").write_text("a: [", encoding="utf-8")
    code, out = invoke("render", "--root", str(scratch))
    assert code == 1
    assert "rules have errors" in out


def test_bench(scratch: Path) -> None:
    code, out = invoke("bench", "--n", "20", "--root", str(scratch))
    assert code == 0, out
    assert "endpoint 22 rules, n=20: p50" in out


def test_review_refuses_without_a_terminal(scratch: Path) -> None:
    before = (scratch / "rules/schemes/cmchis.yaml").read_bytes()
    result = runner.invoke(
        app,
        ["rules", "review", "cmchis", "--root", str(scratch)],
        input="a\n" * 9 + f"{CONFIRM}\n",
        env={"REVIEWER_NAME": "Robot"},
    )
    assert result.exit_code == 1
    assert "for a person" in result.output
    assert (scratch / "rules/schemes/cmchis.yaml").read_bytes() == before


def test_check_reviewer() -> None:
    said: list[str] = []
    assert check_reviewer(True, "A Person", said.append)
    assert not check_reviewer(False, "A Person", said.append)
    assert not check_reviewer(True, "  ", said.append)
    assert "REVIEWER_NAME" in said[-1]


# --------------------------------------------------------------------------- review logic
TEXT = {"en": "Age", "ta": "வயது"}
FACTS = parse_facts(
    {
        "version": 1,
        "facts": {
            "age": {
                "type": "integer",
                "sensitivity": "low",
                "label": TEXT,
                "ask": TEXT,
                "why": TEXT,
            }
        },
    }
)
PAGE = "Before. Persons of age 60 years and above qualify. Persons above 90 do not. After."
CITE = {"doc_id": "doc-a", "page": 1, "quote": "age 60 years and above"}
RULE = parse_rule(
    {
        "scheme_id": "example",
        "version": 1,
        "status": "draft",
        "eligibility": {
            "all": [
                {"cond": {"fact": "age", "op": "gte", "value": 60}, "cite": CITE},
                {
                    "not": {
                        "cond": {"fact": "age", "op": "gt", "value": 90},
                        "cite": CITE | {"quote": "Persons above 90 do not"},
                    }
                },
            ]
        },
        "display": {"benefit": {"en": "Money", "ta": "பணம்", "cite": CITE}},
        "open_questions": ["Is this right?"],
    }
)
CASE = {"name": "59", "facts": {"age": 59}, "expect": "NOT_ELIGIBLE", "origin": "generated"}


class Script:
    """Scripted answers instead of a keyboard."""

    def __init__(self, *actions: Action, confirm: str = CONFIRM) -> None:
        self.actions = list(actions)
        self.confirm = confirm
        self.shown: list[str] = []
        self.on_edit: Any = None

    def show(self, text: str) -> None:
        self.shown.append(text)

    def choose(self, actions: list[Action]) -> Action:
        action = self.actions.pop(0)
        assert action in actions
        return action

    def ask(self, prompt: str) -> str:
        self.shown.append(prompt)
        return self.confirm

    def edit(self, path: Path) -> None:
        if self.on_edit is not None:
            self.on_edit(path)

    @property
    def text(self) -> str:
        return "\n".join(self.shown)


@pytest.fixture
def review(tmp_path: Path) -> Review:
    rule_path, tests_path = tmp_path / "example.yaml", tmp_path / "tests.yaml"
    rule_path.write_text(dump_rule(RULE, "# My comment.\n"), encoding="utf-8", newline="\n")
    tests = {"scheme_id": "example", "as_of": "2026-12-01", "cases": [CASE]}
    tests_path.write_text(yaml.safe_dump(tests), encoding="utf-8")
    return Review(
        rule_path=rule_path,
        tests_path=tests_path,
        facts=FACTS,
        docs=None,
        pages=lambda _doc, _page: PAGE,
        reviewer='A "B" Person',
        today=date(2026, 12, 6),
    )


def status(review: Review) -> str:
    return parse_rule(yaml.safe_load(review.rule_path.read_text("utf-8"))).status


def test_accepting_everything_verifies(review: Review) -> None:
    ui = Script("accept", "accept", "accept")
    assert review_rule(review, ui)
    text = review.rule_path.read_text("utf-8")
    rule = parse_rule(yaml.safe_load(text))
    assert (rule.status, rule.verified_by) == ("verified", 'A "B" Person')
    assert rule.verified_on == date(2026, 12, 6)
    assert "# My comment." in text
    assert rule.eligibility == RULE.eligibility
    assert "EN: Age is 60 or more" in ui.text
    assert ">>>age 60 years and above<<<" in ui.text
    assert "Open question: Is this right?" in ui.text


@pytest.mark.parametrize(
    "ui",
    [
        Script("accept", "skip", "accept"),
        Script("accept", "quit"),
        Script("accept", "accept", "accept", confirm="yes"),
    ],
)
def test_anything_less_does_not(review: Review, ui: Script) -> None:
    assert not review_rule(review, ui)
    assert status(review) == "draft"


def test_marking_unclear_restarts_the_review(review: Review) -> None:
    ui = Script("accept", "unclear", "accept", "accept", "accept")
    assert review_rule(review, ui)
    rule = parse_rule(yaml.safe_load(review.rule_path.read_text("utf-8")))
    leaf = dict(rule.leaves())["eligibility.all[1].not"]
    assert isinstance(leaf, UnclearNode)
    assert leaf.unclear.cite is not None
    assert "starts again" in ui.text
    assert "# My comment." in review.rule_path.read_text("utf-8")


def test_marking_a_verified_rule_unclear_demotes_it() -> None:
    stamped = parse_rule(yaml.safe_load(stamp(dump_rule(RULE), "X", date(2026, 1, 1))))
    assert stamped.status == "verified"
    changed = mark_unclear(stamped, "eligibility.all[0]", FACTS)
    assert (changed.status, changed.verified_by, changed.verified_on) == ("draft", None, None)


def test_editing_restarts_and_bad_edits_must_be_fixed(review: Review) -> None:
    good = review.rule_path.read_text("utf-8")
    edits = iter([good.replace("value: 60", "value: 61"), "a: [", good])

    ui = Script("edit", "edit", "edit", "accept", "accept", "accept")
    ui.on_edit = lambda path: path.write_text(next(edits), encoding="utf-8", newline="\n")
    assert review_rule(review, ui)
    assert "has problems" in ui.text


def test_problem_file_can_be_left(review: Review) -> None:
    review.rule_path.write_text("a: [", encoding="utf-8")
    assert not review_rule(review, Script("quit"))


@pytest.mark.parametrize("page", [None, "Something else entirely."])
def test_unchecked_or_wrong_quotes_block_the_review(review: Review, page: str | None) -> None:
    blocked = Review(
        review.rule_path, review.tests_path, FACTS, None, lambda _d, _p: page, "P", review.today
    )
    ui = Script("quit")
    assert not review_rule(blocked, ui)
    assert "quote not" in ui.text


@pytest.mark.parametrize("tests", [None, {"expect": "ELIGIBLE"}])
def test_failing_scenarios_block_verification(review: Review, tests: Any) -> None:
    if tests is None:
        review.tests_path.unlink()
    else:
        data = {"scheme_id": "example", "as_of": "2026-12-01", "cases": [CASE | tests]}
        review.tests_path.write_text(yaml.safe_dump(data), encoding="utf-8")
    ui = Script("accept", "accept", "accept")
    assert not review_rule(review, ui)
    assert "scenario" in ui.text
    assert status(review) == "draft"


def test_a_file_changed_behind_the_reviewer_is_not_verified(review: Review) -> None:
    class Sneaky(Script):
        def ask(self, prompt: str) -> str:
            path = review.rule_path
            path.write_text(path.read_text("utf-8") + "# sneaky\n", encoding="utf-8")
            return CONFIRM

    ui = Sneaky("accept", "accept", "accept")
    assert not review_rule(review, ui)
    assert "changed during the review" in ui.text
    assert status(review) == "draft"


def test_stamp_replaces_old_stamps_and_needs_a_status() -> None:
    once = stamp(dump_rule(RULE), "One", date(2026, 1, 1))
    twice = stamp(once, "Two", date(2026, 2, 2))
    assert twice.count("verified_by") == 1
    assert "Two" in twice
    with pytest.raises(ValueError, match="no top-level status"):
        stamp("scheme_id: x\n", "One", date(2026, 1, 1))


def test_context_falls_back_to_the_whole_page() -> None:
    cite = Cite(doc_id="d", page=1, quote="not there at all")
    assert context(cite, lambda _d, _p: PAGE) == PAGE
    assert "no page text" in context(cite, lambda _d, _p: None)
