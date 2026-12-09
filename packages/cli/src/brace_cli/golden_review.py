"""``brace golden review [--from qNNN]``: the HUMAN verifies golden items, one at a time.

This is the only code that marks a golden item verified. It needs an interactive terminal and a
``REVIEWER_NAME``, so nothing can pipe its way through, and Claude never runs it on the real
``eval/golden/golden.yaml``. The logic takes its terminal as an argument and is tested with scripted
answers on invented items only.

For every unverified item it shows the question, the expected behaviour and verdicts, and each
cited quote highlighted in the processed text of its page. The reviewer accepts, edits, skips or
quits. An accept is written at once (``verified: true`` plus ``verified_by`` and ``verified_on``),
so a review can stop at any point and go on later from where it stopped.
"""

import json
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Literal, Protocol

import yaml
from pydantic import ValidationError
from rapidfuzz import fuzz

from brace_evals.golden import (
    GOLDEN_FILE_ADAPTER,
    Evidence,
    GoldenItem,
    Known,
    validate_golden,
)
from brace_rag.issues import Issue
from brace_rag.quotes import PageText, missing_digits, quote_score
from brace_rag.yamlio import YamlFileError, write_text_atomic

Action = Literal["accept", "edit", "skip", "quit"]
CONTEXT_CHARS = 300
_ITEM_START = re.compile(r"""^- id:\s*["']?([a-z]{1,4}\d{3,})["']?\s*(?:#.*)?$""")
_TOP_LEVEL = re.compile(r"^\S")
_VERIFIED_LINE = re.compile(r"^(\s+)verified:\s*\S+\s*(?:#.*)?$")
_STAMP_LINE = re.compile(r"^\s+verified_(?:by|on):")


class Terminal(Protocol):
    """What the review needs from the screen. The Rich version is in ``golden_cmd``."""

    def show(self, text: str) -> None:
        """Print a paragraph."""
        ...

    def show_quote(self, before: str, quote: str, after: str) -> None:
        """Print page text with ``quote`` highlighted."""
        ...

    def choose(self, actions: list[Action]) -> Action:
        """Ask for one of ``actions`` (typeahead is thrown away first)."""
        ...

    def edit(self, path: Path) -> None:
        """Open ``path`` in the reviewer's editor and wait."""
        ...


class StampError(ValueError):
    """The item cannot be marked verified by a text edit (the reason says what to fix)."""


@dataclass(frozen=True, slots=True)
class GoldenReview:
    """Everything one review session needs."""

    golden_path: Path
    known: Known
    pages: PageText
    reviewer: str
    today: date
    state_path: Path  # where the next item is remembered (gitignored eval/cache/)


@dataclass(slots=True)
class Summary:
    """What one session did."""

    accepted: list[str] = field(default_factory=list[str])
    skipped: list[str] = field(default_factory=list[str])
    stopped_at: str | None = None  # the item shown when the reviewer quit
    unverified_left: int = 0


@dataclass(frozen=True, slots=True)
class QuoteView:
    """Where a quote sits on its page. ``score`` is the fuzzy match (100 = exact)."""

    before: str
    match: str
    after: str
    score: float
    missing_digits: tuple[str, ...]


# --------------------------------------------------------------------------- quotes
def _flat(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def quote_view(ev: Evidence, pages: PageText) -> QuoteView | None:
    """The page text around ``ev.quote`` (None when the page has no extracted text). An exact
    match is found case-insensitively; otherwise the best fuzzy alignment is shown."""
    text = pages(ev.doc_id, ev.page)
    if text is None:
        return None
    flat, quote = _flat(text), _flat(ev.quote)
    folded = flat.casefold()
    shown = flat if len(folded) == len(flat) else folded  # casefold kept the offsets
    at = folded.find(quote.casefold())
    if at >= 0:
        start, end = at, at + len(quote)
    else:
        found = fuzz.partial_ratio_alignment(quote.casefold(), folded)
        start, end = (found.dest_start, found.dest_end) if found else (0, 0)
    return QuoteView(
        before=("…" if start > CONTEXT_CHARS else "")
        + shown[max(0, start - CONTEXT_CHARS) : start],
        match=shown[start:end],
        after=shown[end : end + CONTEXT_CHARS] + ("…" if end + CONTEXT_CHARS < len(shown) else ""),
        score=quote_score(ev.quote, text),
        missing_digits=tuple(missing_digits(ev.quote, text)),
    )


# --------------------------------------------------------------------------- the file
def item_line(text: str, item_id: str) -> int | None:
    """1-based line where ``- id: <item_id>`` starts, or None."""
    for n, line in enumerate(text.splitlines(), start=1):
        found = _ITEM_START.match(line)
        if found and found.group(1) == item_id:
            return n
    return None


def stamp_item(text: str, item_id: str, reviewer: str, today: date) -> str:
    """``text`` with one item marked verified. Only that item's ``verified`` line changes (old
    ``verified_by`` / ``verified_on`` lines are replaced); comments and layout stay."""
    lines = text.splitlines(keepends=True)
    start = item_line(text, item_id)
    if start is None:
        raise StampError(
            f"{item_id}: no line `- id: {item_id}` (flow-style items are not supported)"
        )
    end = next(
        (i for i in range(start, len(lines)) if _TOP_LEVEL.match(lines[i])),
        len(lines),
    )
    block = [ln for ln in lines[start - 1 : end] if not _STAMP_LINE.match(ln)]
    hits = [i for i, ln in enumerate(block) if _VERIFIED_LINE.match(ln)]
    if len(hits) != 1:
        raise StampError(f"{item_id}: needs exactly one `verified:` line, found {len(hits)}")
    found = _VERIFIED_LINE.match(block[hits[0]])
    indent = found.group(1) if found else "  "
    name = reviewer.replace("\\", "\\\\").replace('"', '\\"')
    block[hits[0]] = (
        f"{indent}verified: true\n"
        f'{indent}verified_by: "{name}"\n'
        f"{indent}verified_on: {today.isoformat()}\n"
    )
    return "".join([*lines[: start - 1], *block, *lines[end:]])


def _parse(text: str) -> list[GoldenItem]:
    data = yaml.safe_load(text)
    return GOLDEN_FILE_ADAPTER.validate_python([] if data is None else data)


def checked_stamp(text: str, item: GoldenItem, reviewer: str, today: date) -> str:
    """:func:`stamp_item`, then proof that only ``item`` changed, and only its stamp."""
    out = stamp_item(text, item.id, reviewer, today)
    before = {i.id: i for i in _parse(text)}
    after = {i.id: i for i in _parse(out)}
    expected = before[item.id].model_copy(
        update={"verified": True, "verified_by": reviewer, "verified_on": today}
    )
    if after.keys() != before.keys() or after[item.id] != expected:
        raise StampError(f"{item.id}: the stamp would change more than the item's stamp")
    if any(after[k] != before[k] for k in before if k != item.id):
        raise StampError(f"{item.id}: the stamp would change other items")
    return out


# --------------------------------------------------------------------------- resume state
def _load_state(review: GoldenReview) -> str | None:
    try:
        data = json.loads(review.state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("golden") != str(review.golden_path):
        return None
    next_id = data.get("next_id")
    return next_id if isinstance(next_id, str) else None


def _save_state(review: GoldenReview, next_id: str | None) -> None:
    if next_id is None:
        review.state_path.unlink(missing_ok=True)
        return
    write_text_atomic(
        review.state_path,
        json.dumps({"golden": str(review.golden_path), "next_id": next_id}) + "\n",
    )


# --------------------------------------------------------------------------- showing an item
def _describe(item: GoldenItem, position: str) -> str:
    verdicts = ", ".join(f"{k} = {v}" for k, v in item.expected_verdicts.items()) or "-"
    profile = ", ".join(f"{k} = {v}" for k, v in item.profile.items()) or "-"
    lines = [
        f"{position}  {item.id} · {item.lang} · {item.script} · {item.category}",
        f"Q: {item.question}",
        f"Schemes:   {', '.join(item.scheme_ids) or '-'}",
        f"Profile:   {profile}",
        f"Expected:  {item.expected_behavior}"
        + (f" (reason {item.expected_reason})" if item.expected_reason else ""),
        f"Verdicts:  {verdicts}",
    ]
    if item.key_points:
        lines += ["Key points:", *(f"  - {p}" for p in item.key_points)]
    if item.notes:
        lines.append(f"Notes:     {item.notes}")
    lines.append(f"Author:    {item.author}, {item.created_on.isoformat()}")
    return "\n".join(lines)


def _show_evidence(item: GoldenItem, pages: PageText, ui: Terminal) -> None:
    if not item.gold_evidence:
        ui.show("No gold evidence.")
    for n, ev in enumerate(item.gold_evidence, start=1):
        view = quote_view(ev, pages)
        head = f"Evidence {n}/{len(item.gold_evidence)}: {ev.doc_id} p{ev.page}"
        if view is None:
            ui.show(f"{head}: no page text available. Quote: {ev.quote}")
            continue
        warn = (
            f", digits not on the page: {', '.join(view.missing_digits)}"
            if view.missing_digits
            else ""
        )
        ui.show(f"{head} (match {view.score:.0f}/100{warn})")
        ui.show_quote(view.before, view.match, view.after)


# --------------------------------------------------------------------------- the session
@dataclass(slots=True)
class _Loaded:
    text: str
    items: list[GoldenItem]
    issues: dict[str, list[Issue]]


def _load(review: GoldenReview) -> _Loaded | str:
    """The file and its per-item issues, or the reason it cannot be read."""
    try:
        text = review.golden_path.read_text(encoding="utf-8")
        items = _parse(text)
    except (OSError, YamlFileError, yaml.YAMLError) as exc:
        return str(exc)
    except ValidationError as exc:
        return (
            f"the file does not fit the schema ({exc.error_count()} error(s)): "
            "run `uv run brace golden validate`"
        )
    _, issues = validate_golden(review.golden_path, review.known, review.pages, label="")
    by_item: dict[str, list[Issue]] = defaultdict(list)
    for issue in issues:
        by_item[issue.where.rpartition("#")[2]].append(issue)
    return _Loaded(text, items, by_item)


def _first_id(
    review: GoldenReview, items: list[GoldenItem], start: str | None, ui: Terminal
) -> str | None:
    ids = [i.id for i in items]
    if start is not None:
        if start not in ids:
            ui.show(f"There is no item {start}.")
            return None
        return start
    saved = _load_state(review)
    if saved in ids:
        ui.show(f"Going on from {saved} (use --from {ids[0]} to start at the top).")
        return saved
    return ids[0] if ids else None


def review_golden(review: GoldenReview, ui: Terminal, start: str | None = None) -> Summary:
    """Walk the unverified items from ``start`` (default: where the last session stopped) to the
    end of the file."""
    summary = Summary()
    loaded = _load(review)
    while isinstance(loaded, str):
        ui.show(f"The golden file has problems:\n- {loaded}")
        if ui.choose(["edit", "quit"]) == "quit":
            return summary
        ui.edit(review.golden_path)
        loaded = _load(review)
    current = _first_id(review, loaded.items, start, ui)
    while current is not None:
        ids = [i.id for i in loaded.items]
        item = next(i for i in loaded.items if i.id == current)
        after = ids[ids.index(current) + 1 :]
        following = after[0] if after else None
        if item.verified or item.example:
            current = following
            continue
        _save_state(review, current)
        action = _review_one(review, loaded, item, ui)
        if action == "quit":
            summary.stopped_at = current
            break
        if action == "accept":
            summary.accepted.append(current)
        elif action == "skip":
            summary.skipped.append(current)
        fresh = _reload(review, ui)
        if fresh is None:
            summary.stopped_at = current
            break
        loaded = fresh
        ids = [i.id for i in loaded.items]
        if action == "edit" and current in ids:
            continue  # show the edited item again
        if current not in ids:  # deleted in the editor: go on from where it was
            current = following if following in ids else None
            continue
        current = following
    _save_state(review, summary.stopped_at)
    summary.unverified_left = sum(not i.verified and not i.example for i in loaded.items)
    ui.show(
        f"Accepted {len(summary.accepted)}, skipped {len(summary.skipped)}; "
        f"{summary.unverified_left} item(s) still unverified."
        + (f" Next time it goes on from {summary.stopped_at}." if summary.stopped_at else "")
    )
    return summary


def _reload(review: GoldenReview, ui: Terminal) -> _Loaded | None:
    loaded = _load(review)
    while isinstance(loaded, str):
        ui.show(f"The golden file has problems:\n- {loaded}")
        if ui.choose(["edit", "quit"]) == "quit":
            return None
        ui.edit(review.golden_path)
        loaded = _load(review)
    return loaded


def _review_one(review: GoldenReview, loaded: _Loaded, item: GoldenItem, ui: Terminal) -> Action:
    real = [i for i in loaded.items if not i.example]
    done = sum(i.verified for i in real)
    position = f"[{[i.id for i in real].index(item.id) + 1}/{len(real)} · {done} verified]"
    ui.show(_describe(item, position))
    _show_evidence(item, review.pages, ui)
    issues = loaded.issues.get(item.id, [])
    blocking = [i for i in issues if i.level == "error"]
    if issues:
        ui.show("Checks:\n" + "\n".join(f"- {i.level}: {i.message}" for i in issues))
    actions: list[Action] = (
        ["edit", "skip", "quit"] if blocking else ["accept", "edit", "skip", "quit"]
    )
    if blocking:
        ui.show("Fix the errors before accepting ([e]dit opens the file).")
    action = ui.choose(actions)
    if action == "edit":
        line = item_line(loaded.text, item.id)
        ui.show(f"{item.id} starts at line {line}.")
        ui.edit(review.golden_path)
    elif action == "accept":
        return _accept(review, loaded, item, ui)
    return action


def _accept(review: GoldenReview, loaded: _Loaded, item: GoldenItem, ui: Terminal) -> Action:
    """Stamp the item, unless the file changed behind the reviewer's back."""
    try:
        current = review.golden_path.read_text(encoding="utf-8")
    except OSError as exc:
        ui.show(f"Not verified: {exc}")
        return "skip"
    if current != loaded.text:
        ui.show("Not verified: the file changed while you were reading. It is shown again.")
        return "edit"
    try:
        out = checked_stamp(current, item, review.reviewer, review.today)
    except StampError as exc:
        ui.show(f"Not verified: {exc}")
        return "skip"
    write_text_atomic(review.golden_path, out)
    ui.show(f"Verified {item.id}.")
    return "accept"
