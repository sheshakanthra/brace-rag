"""`brace golden review`: the human's tool, run here with scripted answers on invented items.

Nothing here reads or writes eval/golden/golden.yaml: every golden file is a temporary fixture.
"""

from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from brace_cli import golden_cmd
from brace_cli.golden_review import (
    Action,
    GoldenReview,
    StampError,
    checked_stamp,
    item_line,
    quote_view,
    review_golden,
    stamp_item,
)
from brace_cli.main import app
from brace_evals.golden import Evidence, Known, load_golden

runner = CliRunner()
TODAY = date(2026, 12, 9)
PAGE = (
    "Intro text. National Family Benefit Scheme: Bread winner of the Below Poverty Line family, "
    "Age: 18 to 59 years. Closing text."
)
KNOWN = Known(
    scheme_ids=frozenset({"nfbs"}),
    doc_pages={"doc-a": 3},
    doc_langs={"doc-a": "en"},
    fact_keys=frozenset({"age_years"}),
)


def _item(item_id: str, quote: str = "Age: 18 to 59 years", **extra: str) -> str:
    lines = [
        f"- id: {item_id}",
        f'  question: "Who can get the family benefit? ({item_id})"',
        "  lang: en",
        "  script: latin",
        "  category: scheme_info",
        "  scheme_ids: [nfbs]",
        "  expected_behavior: answer",
        "  gold_evidence:",
        "    - doc_id: doc-a",
        "      page: 1",
        f'      quote: "{quote}"',
        "  key_points:",
        '    - "Breadwinner aged 18 to 59"',
        '  author: "someone"',
        "  created_on: 2026-12-03",
        *(f"  {k}: {v}" for k, v in extra.items()),
    ]
    if "verified" not in extra:
        lines.append("  verified: false")
    return "\n".join(lines) + "\n"


def golden_text(*items: str) -> str:
    return "# My own comment stays.\n\n" + "\n".join(items)


class Script:
    """Scripted keys instead of a keyboard."""

    def __init__(self, *actions: Action) -> None:
        self.actions = list(actions)
        self.shown: list[str] = []
        self.quotes: list[tuple[str, str, str]] = []
        self.offered: list[list[Action]] = []
        self.on_edit: Any = None

    def show(self, text: str) -> None:
        self.shown.append(text)

    def show_quote(self, before: str, quote: str, after: str) -> None:
        self.quotes.append((before, quote, after))

    def choose(self, actions: list[Action]) -> Action:
        self.offered.append(actions)
        action = self.actions.pop(0)
        assert action in actions
        return action

    def edit(self, path: Path) -> None:
        if self.on_edit is not None:
            self.on_edit(path)

    @property
    def text(self) -> str:
        return "\n".join(self.shown)


@pytest.fixture
def review(tmp_path: Path) -> GoldenReview:
    path = tmp_path / "golden.yaml"
    path.write_text(
        golden_text(_item("q001"), _item("q002"), _item("q003")), encoding="utf-8", newline="\n"
    )
    return GoldenReview(
        golden_path=path,
        known=KNOWN,
        pages=lambda doc, page: PAGE if (doc, page) == ("doc-a", 1) else None,
        reviewer='A "B" Person',
        today=TODAY,
        state_path=tmp_path / "cache" / "golden_review.json",
    )


def verified(review: GoldenReview) -> dict[str, tuple[bool, str | None, date | None]]:
    return {
        i.id: (i.verified, i.verified_by, i.verified_on) for i in load_golden(review.golden_path)
    }


# --------------------------------------------------------------------------- the session
def test_accept_writes_the_stamp_and_nothing_else(review: GoldenReview) -> None:
    before = review.golden_path.read_text("utf-8")
    ui = Script("accept", "skip", "quit")
    summary = review_golden(review, ui)
    assert summary.accepted == ["q001"]
    assert summary.skipped == ["q002"]
    assert summary.stopped_at == "q003"
    assert verified(review) == {
        "q001": (True, 'A "B" Person', TODAY),
        "q002": (False, None, None),
        "q003": (False, None, None),
    }
    after = review.golden_path.read_text("utf-8")
    assert after.startswith("# My own comment stays.")
    assert (
        after.replace(
            'verified: true\n  verified_by: "A \\"B\\" Person"\n  verified_on: 2026-12-09',
            "verified: false",
            1,
        )
        == before
    )


def test_it_shows_what_the_reviewer_must_check(review: GoldenReview) -> None:
    ui = Script("quit")
    review_golden(review, ui)
    shown = ui.text
    assert "Who can get the family benefit? (q001)" in shown
    assert "Expected:  answer" in shown
    assert "Breadwinner aged 18 to 59" in shown
    assert "doc-a p1 (match 100/100)" in shown
    before, quote, after = ui.quotes[0]
    assert quote == "Age: 18 to 59 years"
    assert before.endswith("Below Poverty Line family, ")
    assert after.startswith(". Closing text.")


def test_quitting_is_resumable_and_from_overrides(review: GoldenReview) -> None:
    review_golden(review, Script("skip", "quit"))  # stops on q002
    resumed = Script("quit")
    review_golden(review, resumed)
    assert "Going on from q002" in resumed.text
    assert "(q002)" in resumed.shown[1]
    chosen = Script("quit")
    review_golden(review, chosen, start="q003")
    assert "(q003)" in chosen.shown[0]
    missing = Script()
    review_golden(review, missing, start="q999")
    assert "There is no item q999." in missing.text


def test_finishing_clears_the_resume_point(review: GoldenReview) -> None:
    summary = review_golden(review, Script("skip", "skip", "skip"))
    assert summary.stopped_at is None
    assert summary.unverified_left == 3
    assert not review.state_path.exists()


def test_verified_and_example_items_are_passed_over(tmp_path: Path, review: GoldenReview) -> None:
    review.golden_path.write_text(
        golden_text(
            _item("q001", verified="true", verified_by='"Someone"', verified_on="2026-12-08"),
            _item("q002", example="true"),
            _item("q003"),
        ),
        encoding="utf-8",
    )
    ui = Script("quit")
    review_golden(review, ui)
    assert "(q003)" in ui.shown[0]
    assert "[2/2 · 1 verified]" in ui.shown[0]


def test_an_item_with_errors_cannot_be_accepted(review: GoldenReview) -> None:
    review.golden_path.write_text(
        golden_text(_item("q001", quote="Age: 21 to 65 years")), encoding="utf-8"
    )
    ui = Script("skip")
    review_golden(review, ui)
    assert ui.offered[0] == ["edit", "skip", "quit"]
    assert "quote not found" in ui.text
    assert "digits not on the page: 21, 65" in ui.text


def test_edit_shows_the_item_again(review: GoldenReview) -> None:
    review.golden_path.write_text(
        golden_text(_item("q001", quote="Age: 21 to 65 years")), encoding="utf-8"
    )
    ui = Script("edit", "accept")

    def fix(path: Path) -> None:
        path.write_text(path.read_text("utf-8").replace("21 to 65", "18 to 59"), encoding="utf-8")

    ui.on_edit = fix
    summary = review_golden(review, ui)
    assert summary.accepted == ["q001"]
    assert "q001 starts at line 3." in ui.text
    assert verified(review)["q001"][0]


def test_a_broken_edit_must_be_fixed_or_left(review: GoldenReview) -> None:
    ui = Script("edit", "quit")
    ui.on_edit = lambda path: path.write_text("- id: [", encoding="utf-8")
    summary = review_golden(review, ui)
    assert "The golden file has problems" in ui.text
    assert summary.stopped_at == "q001"


def test_a_file_changed_behind_the_reviewer_is_not_verified(review: GoldenReview) -> None:
    class Sneaky(Script):
        def choose(self, actions: list[Action]) -> Action:
            if len(self.offered) == 0:
                text = review.golden_path.read_text("utf-8")
                review.golden_path.write_text(text.replace("(q001)", "(q001!)"), encoding="utf-8")
            return super().choose(actions)

    ui = Sneaky("accept", "quit")
    summary = review_golden(review, ui)
    assert summary.accepted == []
    assert "the file changed while you were reading" in ui.text
    assert any("(q001!)" in s for s in ui.shown)  # shown again, as edited
    assert not verified(review)["q001"][0]


# --------------------------------------------------------------------------- pieces
def test_stamp_replaces_old_stamps_and_keeps_layout() -> None:
    text = golden_text(_item("q001"), _item("q002", verified_by='"Old"', verified_on="2026-01-01"))
    out = stamp_item(text, "q002", "New", TODAY)
    assert out.count("verified_by") == 1
    assert 'verified_by: "New"' in out
    assert out.split("- id: q002")[0] == text.split("- id: q002")[0]


def test_stamp_needs_the_item_and_one_verified_line() -> None:
    with pytest.raises(StampError, match="no line"):
        stamp_item(golden_text(_item("q001")), "q404", "X", TODAY)
    no_line = golden_text(_item("q001")).replace("  verified: false\n", "")
    with pytest.raises(StampError, match="exactly one"):
        stamp_item(no_line, "q001", "X", TODAY)


def test_checked_stamp_proves_only_the_item_changed() -> None:
    text = golden_text(_item("q001"), _item("q002"))
    item = load_golden_text(text)[0]
    out = checked_stamp(text, item, "X", TODAY)
    assert [i.verified for i in load_golden_text(out)] == [True, False]


def load_golden_text(text: str) -> list[Any]:
    from brace_evals.golden import GOLDEN_FILE_ADAPTER

    return GOLDEN_FILE_ADAPTER.validate_python(yaml.safe_load(text))


def test_item_line() -> None:
    text = golden_text(_item("q001"), _item("q002"))
    assert item_line(text, "q001") == 3
    assert item_line(text, "q404") is None


def test_quote_view_exact_fuzzy_and_missing() -> None:
    def pages(_doc: str, page: int) -> str | None:
        return PAGE if page == 1 else None

    exact = quote_view(Evidence(doc_id="d", page=1, quote="age: 18 TO 59 years"), pages)
    assert exact is not None
    assert exact.match == "Age: 18 to 59 years"
    fuzzy = quote_view(
        Evidence(doc_id="d", page=1, quote="Bread winner of the Below Poverty"), pages
    )
    assert fuzzy is not None
    assert "Below Poverty" in fuzzy.match
    assert quote_view(Evidence(doc_id="d", page=2, quote="x"), pages) is None


def test_validator_rejects_a_stamp_without_verified(tmp_path: Path) -> None:
    from brace_evals.golden import validate_golden

    path = tmp_path / "g.yaml"
    path.write_text(golden_text(_item("q001", verified_by='"X"')), encoding="utf-8")
    _, issues = validate_golden(path, KNOWN, lambda _d, _p: PAGE)
    assert any("not verified" in i.message for i in issues)


# --------------------------------------------------------------------------- the command
def test_review_refuses_without_a_terminal(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.uv.workspace]\nmembers = []\n")
    golden = tmp_path / "eval" / "golden" / "golden.yaml"
    golden.parent.mkdir(parents=True)
    golden.write_text(golden_text(_item("q001")), encoding="utf-8")
    before = golden.read_bytes()
    result = runner.invoke(
        app,
        ["golden", "review", "--root", str(tmp_path)],
        input="a\n" * 5,
        env={"REVIEWER_NAME": "Robot"},
    )
    assert result.exit_code == 1
    assert "`brace golden review` is for a person" in result.output
    assert golden.read_bytes() == before


def test_the_terminal_flushes_typeahead_before_every_prompt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[str] = []
    answers = iter(["", "x", "a"])
    monkeypatch.setattr(golden_cmd, "flush_typeahead", lambda: events.append("flush"))
    monkeypatch.setattr("builtins.input", lambda: events.append("read") or next(answers))
    assert golden_cmd.GoldenTerminal().choose(["accept", "skip"]) == "accept"
    assert events == ["flush", "read"] * 3


def test_flush_typeahead_is_safe_without_a_console() -> None:
    golden_cmd.flush_typeahead()
