"""A table as `tabreport` reads it: ``Table.__tabreport__()``.

All pages stand in one data frame, one row for each printed row. Hidden columns say
which page, row group and value each row stands for, so that ``.blank_lines(after=)``,
``.cells(rows=)`` and ``.page_breaks()`` can name them. The report draws the headings,
the row groups and the pages.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import replace
from typing import Any

from tabreport._build import SAID_STATS

from ._abbreviations import SHORT_FORMS
from ._adjust import listed
from ._arrange import EVERYBODY, PART, Page, Stub
from ._board import NOTHING, Board, Column, Row, Size, rows_called
from ._cells import MISSING
from ._column_words import check_names, name_of, new_labels, with_names
from ._comma import Say, as_it_is, in_words
from ._errors import InputError, nearest
from ._models_beside import ESTIMATES
from ._words import StatName

LABEL, INDENT, KIND = "label", "indent", "kind"
"""The columns of the data frame that are not of the user."""
VARIABLE = "variable"
"""The column of the names that stand beside their levels, in ``layout="tabular"``."""
Placed = tuple[Page, Row]
Step = tuple[str, tuple[Any, ...], dict[str, Any]]
OUR_WORDS = {"NE", "reference", EVERYBODY, MISSING, *SHORT_FORMS}
"""Words that a table writes itself if needed: ``.replace_text({"NE": "NA"})``."""


def told(
    pages: Sequence[Page],
    called: Sequence[Sequence[str]],
    row_groups: Sequence[Sequence[str]],
    labels: Mapping[str, str],
    native: Callable[[dict[str, list[Any]]], Any],
    shown: Sequence[Step],
    n_text: str = "",
    missing: Callable[[str], str] = str,
    mark: str = ".",
    layout: Any = "compact",
    stat_labels: Mapping[str, Any] = SAID_STATS,
    theme_decimals: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """The dictionary for `tabreport`.

    ``called``: the names of each page. ``shown``: the steps of the user.
    ``n_text``: N as the heading itself, where no heading has a text.
    ``missing``: the text that the missing values of a variable have.
    ``mark``: the decimal mark of the numbers.
    ``layout``: what ``ts.table(layout=)`` says. A name in a column of its own is a row
    group of the report.
    ``stat_labels``: what ``.stat_labels()`` says.
    """
    say = as_it_is if mark == "." else in_words(page.board for page in pages)
    first = pages[0].board
    rows = [(page, row) for page in pages for row in page.board.rows if not row.section]
    headed = {row.section for page in pages for row in page.board.rows}
    inside = [name for name in _in_order(row_groups, rows) if name in headed]
    asked = {*inside} if layout == "tabular" else _aside(layout, row_groups, inside)
    rows = _with_sizes(pages, asked) if asked else rows
    of_pages, own_groups = rows, [*inside]
    left: list[str] = []
    about: dict[str, list[str]] = {}
    joined: list[int] = []
    if layout == "tabular":
        known = {*pages[0].values, *inside, *(k for _, row in rows for k in row.at)}
        for _ in range(_steps_aside(pages[0].stub, rows, inside)):
            left.append(_free(VARIABLE, [*known, *left]))
        rows, joined, about = _in_columns(rows, inside, left)
        inside, asked = [*inside, *left], {*inside, *left}
    aside = [*pages[0].values, *inside]
    at = [{**page.values, **row.at} for page, row in rows]
    other = [n for n in dict.fromkeys(k for one in at for k in one) if n not in aside]
    names = _names(first.columns, [*aside, *other])
    given = dict(new_labels(shown))
    # Beside a row group in a column, the heading of the visits names only the visits.
    stub = pages[0].stub
    over = stub.label(inside) if asked else ""
    values = _with_values(first.columns)
    tops = {
        name
        for name, one in zip(names, first.columns, strict=True)
        if over and one.key in values
    }
    shown = with_names(shown, first.columns, names, dict.fromkeys(tops, over))
    used = [*names, *aside, *other]
    lead = {name: _free(name, used) for name in (LABEL, INDENT, KIND)}
    columns: dict[str, list[Any]] = {
        lead[LABEL]: [str(say("" if row.section else row.label)) for _, row in rows],
        lead[INDENT]: [_indent(row, inside) for _, row in rows],
        lead[KIND]: ["size" if row.kind == "block" else row.kind for _, row in rows],
    }
    for name in (*aside, *other):
        columns[name] = [str(one.get(name, "")) for one in at]
    behind = [_size_behind(page, row) for page, row in rows]
    sized: dict[str, list[int | None]] = {lead[LABEL]: behind}
    for name, column in zip(names, first.columns, strict=True):
        cells = [
            "" if n is not None else row.cells.get(column.key, "")
            for n, (_, row) in zip(behind, rows, strict=True)
        ]
        sized[name] = [x.n if isinstance(x, Size) else None for x in cells]
        columns[name] = ["" if isinstance(x, Size) else x for x in cells]
    above = stub.without(over)
    own = _steps(pages, names, lead, n_text, over, say, shown, labels)
    own = _with_groups(own, given, first.columns)
    shown = _with_our_words(shown, say)
    boards = (page.board for page in pages)
    find = _Rows(rows, of_pages, own_groups, [*zip(called, boards, strict=True)])
    number = _free("row", columns)
    check_names(shown, first.columns, names, columns)
    steps = _by_number(shown, find, number)
    if any(number in _wanted(words) for _, _, words in steps):
        columns[number] = [*range(len(rows))]
    out: dict[str, Any] = {
        "data": native(columns),
        "row_labels": lead[LABEL],
        "columns": [name for name in _leaves(own[0][1][0])],
        "indent": lead[INDENT],
        "pages": [*pages[0].values],
        "row_groups": inside,
        "layout": {name: "tabular" for name in inside if name in asked} or "compact",
        "labels": {n: labels.get(n, "") for n in aside if n in labels or n == PART}
        | above.over(asked)
        | dict(zip(left, above.steps(len(left)), strict=True))
        | {lead[LABEL]: above.text(asked, len(left))},
        "variables": {**about, lead[LABEL]: [row.variable for _, row in rows]},
        "numbers": [_numbers(page.board, row, names) for page, row in rows],
        "own_decimals": [_own_decimals(page.board, row, names) for page, row in rows],
        "lines": [row.line for _, row in rows],
        "own_steps": own,
        "row_values": {
            n: missing(n) for n in (*aside, *other) if n not in (PART, *left)
        },
        "find_rows": find,
        "decimal_mark": mark,
        "stat_labels": stat_labels,
        "theme_decimals": [*theme_decimals],
        "steps": _without_unused(steps, columns, own),
    }
    if left:
        out["header_over"] = left[0]
    if joined:
        out["joined_rows"] = joined
    # The report prints the words of .no_data() there, on a page or in a section.
    if empty := [i for i, (_, row) in enumerate(rows) if row.kind == NOTHING]:
        out["empty_rows"] = empty
    if wide := [i for i, (_, row) in enumerate(rows) if _is_wide(row)]:
        out["wide_rows"] = wide
    gaps = {i: row.gap for i, (_, row) in enumerate(rows) if row.gap is not None}
    gaps |= {i + 1: False for i, (_, row) in enumerate(rows[:-1]) if row.section}
    if gaps:
        out["empty_lines"] = gaps
    if sizes := _sizes(pages, rows, names, own_groups, asked):
        out["section_cells"] = sizes
    if any(n is not None for own in sized.values() for n in own):
        out["row_n"] = sized
    return out


def _is_wide(row: Row) -> bool:
    """A line without numbers. It goes over the columns, as the name of a section."""
    named = row.kind in ("heading", "outer", "block")
    return named and not any(row.cells.values())


# ---- the names in columns of their own


def _with_sizes(pages: Sequence[Page], aside: Collection[str]) -> list[Placed]:
    """All rows, and a line for the N of a row group that has its name in a column.

    There is room for one number beside the name, and each treatment has its own.
    """
    return [
        (page, row) for page in pages for row in page.board.rows
        if not row.section or (row.section in aside and _several(row.cells))
    ]  # fmt: skip


def _several(cells: Mapping[str, str]) -> bool:
    return sum(map(bool, cells.values())) > 1


def _steps_aside(stub: Stub, rows: Sequence[Placed], row_groups: Sequence[str]) -> int:
    """How many columns the names above the last one need, in ``layout="tabular"``.

    Classes in classes have one for each variable. Else one holds the variables, if any
    of them has a name beside its levels and statistics.
    """
    own = [text for name, text in stub.names if not name]
    if own:
        return len(own) - 1
    return int(any(_indent(row, row_groups) or _parted(row)[1] for _, row in rows))


def _in_columns(
    rows: Sequence[Placed], row_groups: Sequence[str], names: Sequence[str]
) -> tuple[list[Placed], list[int], dict[str, list[str]]]:
    """Each step of indentation in a column of ``names``, and the rest in the last one.

    Only places change, and no number. Also gives the rows that only name what follows,
    which the report prints on the line of the next row, and the variable of each name.
    """
    out: list[Placed] = []
    joined: list[int] = []
    about: dict[str, list[str]] = {name: [] for name in names}
    above, whose = [""] * len(names), [""] * len(names)
    waiting: list[Row] = []
    seen: Counter[tuple[Any, ...]] = Counter()
    for i, (page, row) in enumerate(rows):
        depth, label = _indent(row, row_groups), row.label
        if row.section:
            above, whose, depth = [""] * len(names), [""] * len(names), 0
        elif depth < len(names):
            name, label = _parted(row)
            # Two blocks of one name stay two blocks: spaces at the end part them.
            block = (id(page), *row.at.items(), *above[:depth], name)
            seen[block] += 1
            name += " " * (seen[block] - 1)
            rest = [""] * (len(names) - depth - 1)
            above = [*above[:depth], name, *rest]
            whose = [*whose[:depth], row.variable, *rest]
        after = rows[i + 1][1] if i + 1 < len(rows) else row
        waits = (
            not row.section and depth < len(names) and not label
            and _indent(after, row_groups) > depth
            and not any(_meets(one, after) for one in (*waiting, row))
        )  # fmt: skip
        joined += [i] if waits else []
        waiting = [*waiting, row] if waits else []
        at = {**row.at, **dict(zip(names, above, strict=True))}
        out.append((page, replace(row, label=label, at=at)))
        for name, variable in zip(names, whose, strict=True):
            about[name].append(variable)
    return out, joined, about


def _parted(row: Row) -> tuple[str, str]:
    """The name of a row with numbers, and its statistic: "Age" and "Mean (SD)"."""
    text = row.label
    if isinstance(text, StatName) and row.kind == "value" and text != text.name:
        return text.name, text.stat
    return text, ""


def _meets(head: Row, first: Row) -> bool:
    """Have both numbers in one column, as a class and its first term?"""
    return any(head.cells[key] and first.cells.get(key) for key in head.cells)


# ---- columns


def _names(columns: Sequence[Column], taken: Sequence[str]) -> list[str]:
    """``"Drug > Grade 1"``: the name by which a user can call a column."""
    out: list[str] = []
    for one in columns:
        out.append(_free(name_of(one) or EVERYBODY, [*out, *taken]))
    return out


def _free(name: str, taken: Iterable[str]) -> str:
    used = {*taken}
    while name in used:
        name = f"{name}_"
    return name


def _with_values(columns: Sequence[Column]) -> set[Any]:
    """The columns below the heading over all values.

    A p-value stands beside them. In a table of models all columns are values.
    """
    models = all(one.role == "effect" for one in columns)
    return {x.key for x in columns if models or x.role in ("group", "whole")}


def _headings(
    names: Sequence[str], columns: Sequence[Column], cell: str, n_text: str, over: str,
    say: Say,
) -> dict[str, Any]:  # fmt: skip
    """``{"Drug": {"Drug > Grade 1": "Grade 1"}}``: headings above headings.

    ``over``: a heading above all columns with values.
    """
    out: dict[str, Any] = {}
    values = _with_values(columns)
    for name, one in zip(names, columns, strict=True):
        path = one.path or (*one.spanners, one.label)
        here = out
        if one.size is not None and len(path) > 1 and not path[0]:
            path = (n_text.replace("{n}", str(one.size[0])), *path[1:])
        above = [over if one.key in values else "", *path[:-1]]
        for text in filter(None, above):
            here = here.setdefault(say(text), {})
        # Below N stands what the cells hold, and N stands at the last heading.
        own = one.size is None or one.size[1] < len(path) - 1
        own = own and one.role == "group"  # not the column of the 100 %
        here[name] = say("\n".join(filter(None, (path[-1], cell if own else ""))))
    return out


def _leaves(headings: Mapping[str, Any]) -> Iterable[str]:
    """The columns in their order, without the headings above them."""
    for name, below in headings.items():
        yield from _leaves(below) if isinstance(below, Mapping) else (name,)


# ---- rows


def _aside(
    layout: Any, row_groups: Sequence[Sequence[str]], inside: Sequence[str]
) -> set[str]:
    """The row groups with a column, of ``layout={"AVISIT": "tabular"}``."""
    if not isinstance(layout, Mapping):
        return set()
    known = list(dict.fromkeys(name for own in row_groups for name in own))
    for name in layout:
        if not known:
            raise InputError(
                f"layout=: {name!r} is not in row_groups=, and this table has none. "
                'For all names at the left write layout="tabular".'
            )
        if name not in known:
            raise InputError(
                f"layout=: {name!r} is not in row_groups=. "
                + nearest(name, known, "The row groups are")
            )
    # A visit with one row stands beside its numbers, and is no row group.
    return {name for name in inside if layout.get(name) == "tabular"}


def _in_order(
    row_groups: Sequence[Sequence[str]], rows: Sequence[tuple[Page, Row]]
) -> list[str]:
    """The columns of the row groups of all parts, the outer ones first."""
    out = [PART] if any(PART in row.at for _, row in rows) else []
    for own in sorted(row_groups, key=len, reverse=True):
        out += [name for name in own if name not in out]
    return out


def _indent(row: Row, row_groups: Sequence[str]) -> int:
    """The report indents the rows below the headings of its row groups itself."""
    return max(0, row.indent - sum(name in row.at for name in row_groups))


def _sizes(
    pages: Sequence[Page], rows: Sequence[tuple[Page, Row]], names: Sequence[str],
    row_groups: Sequence[str], aside: Collection[str],
) -> dict[str, dict[str, list[str | int]]]:  # fmt: skip
    """The N of a row group for each row below it, in its columns or behind its name.

    ``aside``: the row groups in a column of their own, see `_with_sizes`.
    """
    found: dict[tuple[int, str, tuple[tuple[str, str], ...]], Row] = {}
    for page in pages:
        for row in page.board.rows:
            if row.section and row.cells:
                found[id(page), row.section, tuple(row.at.items())] = row
    out: dict[str, dict[str, list[str | int]]] = {}
    for section in dict.fromkeys(key[1] for key in found):
        upto = row_groups.index(section) + 1
        cells: dict[str, list[str | int]] = {name: [] for name in (*names, section)}
        for page, row in rows:
            at = tuple((k, v) for k, v in row.at.items() if k in row_groups[:upto])
            head = found.get((id(page), section, at))
            behind = _size_behind(page, head) if head else None
            cells[section].append("" if behind is None else behind)
            own = head.cells if head and behind is None else {}
            if section in aside and _several(own):
                own = {}
            for name, column in zip(names, page.board.columns, strict=True):
                one = own.get(column.key, "")
                cells[name].append(one.n if isinstance(one, Size) else one)
        out[section] = cells
    return out


def _size_behind(page: Page, row: Row) -> int | None:
    """The N of a row, if it is that of all columns.

    "(N=5)" below "Hour 0" would read as if five subjects had a value there.
    """
    if row.kind != "block" or row.line != "N" or len(row.cells) != 1:
        return None
    several = sum(c.role in ("group", "whole") for c in page.board.columns) > 1
    only = next(iter(row.cells.values()))
    return only.n if several and isinstance(only, Size) else None


def _numbers(board: Board, row: Row, names: Sequence[str]) -> dict[str, dict[str, Any]]:
    """The numbers behind each cell, not rounded: ``when={"percent": ">=20"}``."""
    out: dict[str, dict[str, Any]] = {}
    for name, column in zip(names, board.columns, strict=True):
        if (at := row.numbers.get(column.key)) is not None:
            own = board.numbers[slice(*at)]
            out[name] = {str(one["statistic"]): one["value"] for one in own}
    return out


def _own_decimals(
    board: Board, row: Row, names: Sequence[str]
) -> dict[str, list[str]]:
    """The statistics whose decimals the table says. A theme leaves them."""
    out: dict[str, list[str]] = {}
    for name, column in zip(names, board.columns, strict=True):
        its = board.numbers[slice(*row.numbers.get(column.key, (0, 0)))]
        if said := [str(x["statistic"]) for x in its if x.get("own_decimals")]:
            out[name] = said
    return out


# ---- steps


def _own_n(column: Column) -> bool:
    """Does N stand below a heading? Else the heading is N itself."""
    return column.size is not None and (len(column.path) == 1 or bool(column.path[0]))


def _heading_of(
    column: Column, called: Mapping[str, str], over: str
) -> tuple[str, ...]:
    """The heading with N, with those above it. One without a text goes by its name."""
    upto = column.path[: (column.size or (0, 0))[1] + 1]
    return (*filter(None, [over]), *upto) if any(upto) else (called[column.key],)


def _steps(
    pages: Sequence[Page], names: Sequence[str], lead: Mapping[str, str],
    n_text: str, over: str, say: Say, shown: Sequence[Step],
    labels: Mapping[str, str],
) -> list[Step]:  # fmt: skip
    first = pages[0].board
    cell = say(first.cell_text)  # what stands below N, such as "n (%)"
    headings = _headings(names, first.columns, cell, n_text, over, say)
    called = {c.key: n for n, c in zip(names, first.columns, strict=True)}
    sized = [called[c.key] for c in first.columns if _own_n(c)]
    out: list[Step] = [("column_headers", (headings,), {})]
    n: dict[Any, int] = {
        tuple(page.values.values()): page.size
        for page in pages
        if page.size is not None
    }
    if n:
        out.append(("column_headers", (), {"n": n, "n_text": first.count_text}))
    n = {
        (*page.values.values(), *_heading_of(column, called, over)): column.size[0]
        for page in pages
        for column in page.board.columns
        if _own_n(column) and column.size is not None
    }
    if n:
        at_leaf = any(c.size and c.size[1] == len(c.path) - 1 for c in first.columns)
        text = "\n".join(filter(None, (first.count_text, cell if at_leaf else "")))
        out.append(("column_headers", (), {"columns": sized, "n": n, "n_text": text}))
    if any(row.kind == "block" and row.cells and not row.section
           for page in pages for row in page.board.rows):  # fmt: skip
        out.append(("cells", (), {"rows": {lead[KIND]: "size"}, "columns": [*names],
                                  "align": "center"}))  # fmt: skip
    if notes := [*_notes_without_n(pages, shown, labels), *_notes(pages)]:
        printed = (say(one) if isinstance(one, str) else one for one in notes)
        out.append(("add_footnote", tuple(printed), {}))
    return out


def _notes_without_n(
    pages: Sequence[Page], shown: Sequence[Step], labels: Mapping[str, str]
) -> Iterator[str]:
    """What 100 % is in a row group whose N ``.row_groups(n=False)`` takes away."""
    said = [words.get("n") for name, _, words in shown if name == "row_groups"]
    boards = [page.board for page in pages]
    counted = max(one.percent_of_n for one in boards)
    if [n for n in said if n is not None][-1:] != [False] or not counted:
        return
    sized = [
        row.section for one in boards for row in one.rows
        if row.section and any(isinstance(x, Size) for x in row.cells.values())
    ]  # fmt: skip
    if sized:
        names = listed([labels.get(x, x) for x in dict.fromkeys(sized)])
        other = any("100 % " in note for one in boards for note in one.notes)
        start = "Percentages without another note" if other else "Percentages"
        yield f"{start}: 100 % is the {counted} of the same {names}."


def _with_groups(
    own: Sequence[Step], given: Mapping[str, str], columns: Sequence[Column]
) -> list[Step]:
    """The notes say "Unadjusted" too, if the user calls "Crude" so."""
    there = {one for column in columns for one in column.spanners}
    new = {x: given[x] for x in ESTIMATES.values() if x in given and x in there}
    if not new:
        return [*own]
    either = re.compile(rf"\b({'|'.join(new)})\b")
    return [
        (name, tuple(either.sub(lambda x: new[x[0]], one) if isinstance(one, str)
                     else one for one in args), words)
        if name == "add_footnote" else (name, args, words)
        for name, args, words in own
    ]  # fmt: skip


def _notes(pages: Sequence[Page]) -> list[str | dict[str, str]]:
    """The notes of all pages, each once, and the short forms with their meaning."""
    short: dict[str, str] = {}
    notes: dict[str, list[str]] = {}
    for page in pages:
        for note in page.board.notes:
            notes.setdefault(note, []).append(page.label() or "")
        short |= page.board.short
    out = [_of_pages(note, at, len(pages)) for note, at in notes.items()]
    return [*out, *([short] if short else [])]


def _of_pages(note: str, at: Sequence[str], pages: int) -> str:
    """A note stands on all pages, so it says for which of them it holds."""
    if len(at) == pages:
        return note
    where = listed(at if len(at) < 4 else [*at[:2], f"{len(at) - 2} more pages"])
    return f"{note.removesuffix('.')} ({where})."


# ---- the steps of the user


class _Rows:
    """The rows that a name in ``rows=`` means, as their places in the data frame."""

    def __init__(
        self, rows: Sequence[tuple[Page, Row]], of_pages: Sequence[Placed],
        row_groups: Sequence[str], pages: Sequence[tuple[Sequence[str], Board]],
    ) -> None:  # fmt: skip
        """``of_pages``: the same rows as the pages have them."""
        self.pages = pages
        self.at = {id(row): i for i, (_, row) in enumerate(of_pages)}
        self.printed: dict[str, list[int]] = {}
        for i, (_, row) in enumerate(rows):
            self.printed.setdefault(row.label.strip().lower(), []).append(i)
        for section in row_groups:
            below: dict[str, list[int]] = {}
            for i, (_, row) in enumerate(rows):
                below.setdefault(row.at.get(section, "").strip().lower(), []).append(i)
            self.printed = {**below, **self.printed}

    def __call__(self, name: str) -> list[int]:
        if found := self.printed.get(name.strip().lower()):
            return found
        rows = rows_called(self.pages, name.strip(), lambda row: id(row) in self.at)
        return [self.at[id(row)] for _, _, row in rows]


def _wanted(words: Mapping[str, Any]) -> Any:
    return words.get("rows") or ()


def _by_number(shown: Sequence[Step], find: _Rows, number: str) -> list[Step]:
    """``rows=`` with a name that ``.explain()`` knows, but no row prints.

    The report knows a row by its printed text, "Any event, n (%)". The other names of
    it become a condition on a column with the numbers of the rows.
    """
    out = []
    for step, args, words in shown:
        wanted = _wanted(words)
        names = [wanted] if isinstance(wanted, str) else wanted
        if not isinstance(names, Mapping) and not all(
            not isinstance(x, str) or x.strip().lower() in find.printed
            for x in names
        ):
            hits = {x: find(x) for x in names}
            unknown = [x for x, rows in hits.items() if not rows]  # the report says so
            rows = {number: sorted({i for own in hits.values() for i in own})}
            words = {**words, "rows": unknown or rows}
        out.append((step, args, words))
    return out


def _with_our_words(shown: Sequence[Step], say: Say) -> list[Step]:
    """``.replace_text({"P2.5, P97.5": ...})`` also if this prints as "P2,5; P97,5"."""
    return [
        (name, args, {**words, "changes": {say(k): v for k, v in new.items()}})
        if name == "replace_text" and (new := words.get("changes"))
        else (name, args, words)
        for name, args, words in shown
    ]


def _texts_in(value: Any) -> Iterable[str]:
    """All texts in the words of a step."""
    if isinstance(value, str):
        yield value.strip()
    elif isinstance(value, Mapping):
        for old, new in value.items():
            yield from (*_texts_in(old), *_texts_in(new))
    elif isinstance(value, list | tuple):
        for one in value:
            yield from _texts_in(one)


def _without_unused(
    shown: Sequence[Step], columns: Mapping[str, Sequence[Any]], own: Sequence[Step]
) -> list[Step]:
    """``.replace_text()`` without words of ours that this table does not have.

    The same house style is for many tables, and not each of them has an "NE".
    """
    if not any(name == "replace_text" for name, _, _ in shown):
        return [*shown]
    there = {*_texts_in([*columns.values()])}
    for name, args, words in own:
        if name == "add_footnote":  # without the short forms and their meaning
            args = tuple(one for one in args if isinstance(one, str))
        there |= {*_texts_in([args, words])}
    out: list[Step] = []
    for name, args, words in shown:
        if name != "replace_text":
            there |= {*_texts_in([args, words])}
            out.append((name, args, words))
            continue
        kept = {
            old: new for old, new in words.get("changes", {}).items()
            if old in there or old.strip() not in OUR_WORDS
        }  # fmt: skip
        there |= {*_texts_in([*kept.values()])}
        rest = {word: one for word, one in words.items() if word != "changes"}
        if kept or rest:
            more = {"changes": kept} if kept else {}
            out.append((name, args, {**rest, **more}))
    return out
