"""Row-per-chunk tables (Phase 06, ADR-036). Pure.

On configured pages (:class:`~brace_rag.ingest.config.RowTableRule`), every table row becomes a
chunk of its own, with the table's header row repeated. A multi-row chunk of a scheme table mixes
four or five schemes, so a question about one of them matches it weakly; and a table that breaks
across pages leaves the rows on the next page without a header.

* **Stitching.** A table that follows another one with nothing but a page number in between, with
  the same number of columns, continues it: its rows join the open table, which keeps its header.
* **Row groups.** A row whose first cell is not a serial number (``1.``, ``2``, ``(3)``) belongs to
  the row before it: a row broken by a page end, or a sub-row such as "80 years & above". The
  group is one chunk; nothing is merged or rewritten, so the text stays as extracted.
* **Flowed tables.** A table extracted as plain text (no cells) is recognised by its header
  paragraph (``flowed_header``). The paragraphs after it are split into rows at lines that start
  with the next serial number (1, 2, 3 …), and stop at the first paragraph that does not.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from brace_rag.ingest.config import RowTableRule
from brace_rag.ingest.repair import table_markdown
from brace_rag.ingest.structure import Unit

_SERIAL = re.compile(r"^\(?\d{1,2}[.)]?$")
_PAGE_NUMBER = re.compile(r"^\d{1,3}$")
_ROW_START = re.compile(r"^(\d{1,2})\s+\S")

Row = tuple[str, ...]


def _flat(text: str) -> str:
    return " ".join(text.split())


def _serial(row: Row) -> bool:
    return bool(row) and _SERIAL.match(row[0].strip()) is not None


def _in(unit: Unit, rule: RowTableRule) -> bool:
    return rule.first_page <= unit.page <= rule.last_page


# --------------------------------------------------------------------------- flowed tables
def _flowed_rows(text: str, expected: int) -> tuple[list[Row], int] | None:
    """Rows of a flowed-text paragraph that starts with serial ``expected``; None if it does not.
    A row ends where the next serial number (``expected`` + 1, as a word before a capital letter)
    starts, so numbers such as "Age: 40 years" are not taken for rows."""
    text = _flat(text)
    m = _ROW_START.match(text)
    if m is None or int(m.group(1)) != expected:
        return None
    starts = [0]
    while True:
        nxt = re.search(rf"(?<=\s){expected + 1}\s+(?=[A-Z])", text[starts[-1] + 1 :])
        expected += 1
        if nxt is None:
            break
        starts.append(starts[-1] + 1 + nxt.start())
    rows: list[Row] = []
    for a, b in zip(starts, [*starts[1:], len(text)], strict=True):
        serial, _, rest = text[a:b].strip().partition(" ")
        rows.append((serial, rest))
    return rows, expected


def unflow(units: Sequence[Unit], rule: RowTableRule) -> list[Unit]:
    """Turn a table extracted as plain paragraphs into table units (one per paragraph)."""
    if rule.flowed_header is None:
        return list(units)
    header_re = re.compile(rule.flowed_header)
    out: list[Unit] = []
    header: Row | None = None
    expected = 1
    for u in units:
        if not _in(u, rule) or u.kind == "table":
            header = None
            out.append(u)
            continue
        m = header_re.search(_flat(u.text))
        if m:
            cells = [g for g in m.groups() if g] or [m.group(0)]
            header = (cells[0], " ".join(cells[1:])) if len(cells) > 1 else (cells[0], "")
            expected = 1
            continue  # the header travels with every row from now on
        found = _flowed_rows(u.text, expected) if header is not None else None
        if header is None or found is None:
            header = None
            out.append(u)
            continue
        rows, expected = found
        out.append(
            replace(
                u,
                kind="table",
                text=table_markdown([list(header), *[list(r) for r in rows]]),
                rows=(header, *rows),
            )
        )
    return out


# --------------------------------------------------------------------------- row chunks
@dataclass(slots=True)
class _Table:
    header: Row | None
    width: int
    groups: list[list[tuple[Row, Unit]]] = field(default_factory=lambda: [])


def _start(unit: Unit) -> _Table:
    rows = list(unit.rows)
    header = None if _serial(rows[0]) else rows.pop(0)
    table = _Table(header, len(unit.rows[0]))
    _add(table, rows, unit)
    return table


def _add(table: _Table, rows: list[Row], unit: Unit) -> None:
    for row in rows:
        if _serial(row) or not table.groups:
            table.groups.append([(row, unit)])
        else:
            table.groups[-1].append((row, unit))


def _emit(table: _Table, gid: str) -> list[Unit]:
    out: list[Unit] = []
    for i, group in enumerate(table.groups):
        for j, (row, unit) in enumerate(group):
            first = j == 0
            rows = [list(table.header), list(row)] if first and table.header else [list(row)]
            text = table_markdown(rows) if first else _row_line(row, table.width)
            out.append(
                replace(unit, text=text, rows=tuple(tuple(r) for r in rows), group=f"{gid}.{i}")
            )
    return out


def _row_line(row: Row, width: int) -> str:
    cells = [_flat(c).replace("|", "\\|") for c in row] + [""] * (width - len(row))
    return "| " + " | ".join(cells) + " |"


def row_chunks(units: Sequence[Unit], rule: RowTableRule) -> list[Unit]:
    """Stitch the tables on the rule's pages and give every row group its own chunk."""
    out: list[Unit] = []
    table: _Table | None = None
    at = 0  # where the open table's rows go in ``out``
    gap: list[Unit] = []  # page numbers between two parts of one table
    n = 0

    def flush() -> None:
        nonlocal table, n
        if table is not None:
            out[at:at] = _emit(table, f"rt{rule.first_page}-{n}")
            n += 1
        table = None

    for u in units:
        if table is not None and u.kind != "table" and _PAGE_NUMBER.match(u.text.strip()):
            gap.append(u)
            continue
        if u.kind == "table" and _in(u, rule) and u.rows:
            if table is not None and len(u.rows[0]) == table.width:
                rows = list(u.rows)
                if table.header is not None and _flat(" ".join(rows[0])) == _flat(
                    " ".join(table.header)
                ):
                    rows.pop(0)  # the header repeated on the next page
                _add(table, rows, u)
            else:
                flush()
                out.extend(gap)
                gap = []
                at = len(out)
                table = _start(u)
            continue
        flush()
        out.extend(gap)
        gap = []
        out.append(u)
    flush()
    out.extend(gap)
    return out


def apply_row_tables(
    units: Sequence[Unit], doc_id: str, rules: Sequence[RowTableRule]
) -> list[Unit]:
    """Every rule for ``doc_id``, in order."""
    out = list(units)
    for rule in rules:
        if rule.doc_id == doc_id:
            out = row_chunks(unflow(out, rule), rule)
    return out
