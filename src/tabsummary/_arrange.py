"""Rows, columns and pages of a table.

`_cells.py` says who is counted. This file says where the number stands: a page holds
row groups, a row group holds subgroups, and each of them holds the rows of all steps.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from copy import copy
from dataclasses import dataclass, field, replace
from functools import cached_property, partial
from itertools import groupby, pairwise, product
from typing import Any

import numpy as np

from ._adjust import listed
from ._board import NOTHING, Board, Column, Row, leads_to, size
from ._cells import EMPTY, LEFT, MISSING, NO_PLACE, Chosen, Cut, Records
from ._data import Mask
from ._errors import InputError, nearest
from ._explain import Behind, in_words, of_records
from ._groups import SINGLE, TOTAL, Group
from ._missing import mentioned, note_of_codes
from ._own_words import equal
from ._package_words import Word
from ._precision import Look, Step
from ._weight import note_of
from ._words import Pattern, Slot, joined_name

EVERYBODY = "All subjects"
STATISTICS, VARIABLES = "stats_in_columns=True", "variables_in_columns=True"
WORDS = (STATISTICS, VARIABLES)
"""These stand behind the variables of ``columns=``, and are none of the data."""
WHOLE, KNOWN = Word.COLUMN_N, Word.WITH_VALUE
RECORD, ACROSS = Word.WITH_RECORD, Word.ROW_TOTAL
DENOMINATOR = "add_denominator()"
PART = "part"
"""The column of the texts of ``ts.concat()``, and of a step with its own N."""
NO_ROWS = "no rows"
SHARES = "Percentages: "
"""How the note about 100 % begins."""
LIMIT = " and its limit"
"""Behind a value that counts only beside a limit of the data."""
OF_VALUE = "the subjects with a value of"
BASES = (WHOLE, KNOWN, RECORD, ACROSS)
JUST_N = Pattern("n", (Slot("n"),))

Pairs = tuple[tuple[str, str], ...]
"""Columns and one value of each: ``(("TRT01A", "Placebo"), ("SEX", "F"))``."""
ByRow = Sequence[tuple[Any, tuple[Step, ...]]]


# ---- what the user asks for


class RowStep:
    """A step that adds rows. Each kind has a file of its own, ``_add_count.py``.

    A class below says what it is, and ``lines()`` gives its rows in one section.
    """

    variables: tuple[str, ...] = ()
    stats: tuple[Pattern, ...] = ()
    label: str | None = None
    heading: str | bool = True
    """Does the name of a variable stand above its rows, or this text?"""
    text: str | None = None
    """``label=`` in place of the name of its only variable, which has one row."""
    denominator: Word | str = WHOLE
    """What 100 % is: a rule, or the name of a variable."""
    where: Mapping[str, Any] | None = None
    among: Mapping[str, Any] | None = None
    """``where=`` without the condition of one row, if it says who is 100 %."""
    by_value: bool = False
    """Is there a row for each value of a variable?"""
    can_stand_beside = False
    """Can its variables stand beside each other, ``variables_in_columns=True``?"""
    given = False
    """Are its numbers finished, and not calculated here?"""
    groups: tuple[str | None, ...] = (None,)
    """The headings above its statistics, if models stand beside each other."""
    gives_columns = False
    """Are its statistics the columns, and not the treatments? So it is with a model."""
    has_whole = False
    """Is a number 100 % in its rows: ``.add_denominator()``?"""
    own_whole = False
    """Is it another one than N?"""
    has_missing = False
    """Does it know how many subjects have no value: ``.add_missing()``?"""
    kinds: frozenset[str] = frozenset()
    """What a comparison can find in its rows: ``Source.kind``, on every page."""
    together: Any = None
    """The same for the steps of one call that `in_order` chooses and sorts as one."""

    @property
    def blocks(self) -> int:
        """How many headings does it need in a table with several of them?"""
        return len(self.variables)

    def name(self, records: Records) -> str:
        """The line above the values, or an empty text without one."""
        if isinstance(self.heading, str):
            return self.heading
        if not self.heading:
            return ""
        if self.label is not None and len(self.variables) < 2:
            return self.label
        return self.name_of_all(records)

    def name_of_all(self, records: Records) -> str:
        """The names of its variables, also without a line above the values."""
        names = (self.called(records, name) for name in self.variables)
        return " / ".join(filter(None, names))

    def called(self, records: Records, name: str) -> str:
        """What a variable is called in this step."""
        return records.label(name) if self.text is None else self.text

    def line(self, records: Records) -> str:
        """What prints above the values. With ``inside=`` the classes stand there."""
        classes = len(self.variables) > 1
        return "" if classes and self.heading is True else self.name(records)

    @property
    def tells_size(self) -> bool:
        """Does each cell name the number that is 100 %, as ``12/84 (14.3)`` does?"""
        return all("N" in p.names for p in self.stats)

    @property
    def has_percent(self) -> bool:
        return any(p.has(("percent",)) for p in self.stats)

    def goes_on(self, before: RowStep) -> bool:
        """Can its rows stand below the same heading as those of the step before?"""
        return False

    def lines(self, body: Body, scope: Pairs) -> list[Line]:
        raise NotImplementedError

    def in_order(
        self, steps: Sequence[RowStep], body: Body, scope: Pairs
    ) -> Sequence[RowStep]:
        """Which of these steps print in this row group, and in which order."""
        return steps

    def finish(self, table: Arranged) -> None:
        """What can be said only after the last page, from ``table.kept``."""


class ColumnStep:
    """A step that adds something to the rows of all others: ``.add_comparison()``."""

    shows_missing = False
    """Has it the number of empty values? Then the row "Missing" does not repeat it."""

    def start(self, table: Arranged) -> Beside:
        raise NotImplementedError


class Beside:
    """What a `ColumnStep` does in one table."""

    def page(self, board: Board, page: Pairs) -> None:
        """A page begins."""

    def needs_heading(self, part: Part) -> bool:
        """Must each variable have a heading, because a number stands there?"""
        return False

    def rows(
        self, body: Body, scope: Pairs, made: Sequence[tuple[RowStep, list[Line]]]
    ) -> None:
        """Fill more cells of these rows, or add rows to the list of a step."""

    def subgroup(self, body: Body, scope: Pairs, name: str, heading: Line) -> None:
        """Fill the heading above all values of a subgroup, below its last row."""

    def notes_of(self, board: Board) -> None:
        """All rows of the page are made: add the notes."""

    def columns(self) -> None:
        """All pages are made: add the columns, the same on every page."""

    def check(self) -> None:
        """All pages are made: stop if a word of the step did nothing."""


@dataclass(frozen=True)
class Side(Group):
    """One of the groups that a comparison compares, as a column of the table."""

    splits: Pairs = ()
    """The variables of the data and their values here, in the order of the table."""

    @property
    def key(self) -> str:
        return " | ".join(label for _, label in self.splits) or EVERYBODY


@dataclass(frozen=True, eq=False)
class Call:
    """What the user wrote as one step. It can make several row steps."""

    heading: str | None = None
    """A line above all its rows, if it does not stand in place of a variable name."""
    alone: bool = False
    """Rows that the user wrote, one line each, without a heading. Steps of such rows
    stand together without an empty line."""


@dataclass(frozen=True)
class Part:
    """Steps with the same records, one after the other.

    Parts of one ``place`` stand below the same heading, each with data of its own.
    """

    heading: str | None
    records: Records
    row_groups: tuple[str, ...]
    steps: tuple[RowStep, ...] = ()
    own_unit: bool = False
    """Does it count something else than the table, such as events: ``id=``?"""
    calls: tuple[Call, ...] = ()
    """The call of the user behind each step."""
    place: int = 0
    own: Any = None
    """The words of the steps that chose these records, see ``_own_words.py``."""

    def with_step(self, step: RowStep, call: Call) -> Part:
        return replace(self, steps=(*self.steps, step), calls=(*self.calls, call))

    def stands_with(self, other: Part) -> bool:
        """Do the rows of both stand in the same row groups, below one heading?"""
        same = (self.place, self.row_groups) == (other.place, other.row_groups)
        return same and (self.records is other.records or not self.own_unit)


@dataclass(frozen=True)
class Asked:
    """What ``table()`` says."""

    columns: tuple[str, ...]
    pages: tuple[str, ...]
    subgroups: tuple[str, ...]
    total: str | None
    whose_total: str | None
    """The column that gets ``total=``."""
    finished: bool = False
    """A table of finished numbers. Nobody knows the subjects, so it has no N."""
    chosen: bool = True
    """Does the user name the columns? Else they are those of the subject data."""

    def check_columns(self, steps: Sequence[RowStep]) -> None:
        """A step with columns of its own stands only with others of its kind."""
        own = [step.gives_columns for step in steps]
        if not any(own):
            return
        if not all(own):
            raise InputError(
                "add_model() stands only with other models, because its columns are "
                "estimates and not treatments. Put the other rows into a table of "
                "their own."
            )
        if self.chosen and {*self.columns} - {STATISTICS}:
            raise InputError(
                f"columns=: the columns of a model are its estimates, so "
                f"{self.columns[0]} cannot stand there. For one model for each value "
                f"write row_groups={self.columns[0]!r} or pages={self.columns[0]!r}."
            )
        if self.whose_total in self.columns:
            raise InputError(
                "total= adds a column of subjects, and a model has none. Leave it out."
            )


@dataclass
class Lost:
    """Who is not counted on a page, together over its row groups."""

    page: Pairs
    text: Callable[[int], str]
    """The note for this number of subjects."""
    at: list[tuple[Part, RowStep]]
    rows: list[tuple[Part, RowStep]]
    """All steps that can have a row of this name."""
    who: set[int] = field(default_factory=set)


@dataclass(frozen=True)
class Leaf:
    """One column of the table."""

    path: tuple[str, ...]
    splits: Pairs
    statistic: str | None = None
    variable: str | None = None
    whole: Pairs | None = None
    """A column with the number that is 100 %: the place of the first one beside it."""
    group: str | None = None
    """Which of the models beside each other."""

    @property
    def is_whole(self) -> bool:
        return self.whole is not None

    @property
    def key(self) -> str:
        """Without the empty text below a treatment that has such a column."""
        return " | ".join(self.path if self.path[-1:] != ("",) else self.path[:-1])


@dataclass(frozen=True)
class Stub:
    """The heading above the names of the rows. It is the same on all pages."""

    names: tuple[tuple[str, str], ...] = ()
    """The column of each row group with its heading, and then ``""`` with the rows."""
    folds: bool = False

    def label(self, row_groups: Collection[str]) -> str:
        """The name of the numbers, if the rows are visits that fold.

        ``row_groups``: those that do not fold.
        """
        last = self.names[-1][0] if self.folds else ""
        folded = last and last not in row_groups
        return self.names[0][1] if folded else ""

    def steps(self, count: int) -> list[str]:
        """The headings of the columns with the names, in ``layout="tabular"``."""
        own = [text for name, text in self.names if not name and not self.folds]
        return [*own, *[""] * count][:count]

    def without(self, label: str) -> Stub:
        return Stub(self.names[1:]) if label else self

    def text(self, aside: Collection[str] = (), steps: int = 0) -> str:
        """``aside``: row groups with a column of their own, and so with a header.

        ``steps``: how many of the other names stand in columns too.
        """
        before = {*self._above(aside), *aside}
        texts = [text for name, text in self.names if text and name not in before]
        texts = texts[steps:]
        depths = [min(k, 1) if self.folds else k for k in range(len(texts))]
        return _stairs(texts, depths)

    def _above(self, aside: Collection[str]) -> list[str]:
        """The row groups in rows that stand above the first one with a column."""
        names = [name for name, _ in self.names]
        first = next((k for k, name in enumerate(names) if name in aside), 0)
        return names[:first]

    def over(self, aside: Collection[str]) -> dict[str, str]:
        """The header of the first of these columns, if row groups stand above it."""
        if not (above := self._above(aside)):
            return {}
        names, first = dict(self.names), self.names[len(above)][0]
        texts = [*filter(None, (names[name] for name in (*above, first)))]
        return {first: _stairs(texts, range(len(texts)))}


def _stairs(texts: Sequence[str], depths: Sequence[int]) -> str:
    """Each text on a line of its own, as far to the right as its rows."""
    return "\n".join("  " * k + x for k, x in zip(depths, texts, strict=True))


@dataclass
class Page:
    """One page: its label, and the table."""

    values: dict[str, str]
    """``{"SEX": "F"}``."""
    names: dict[str, str]
    """The label of each of these columns."""
    board: Board
    stub: Stub
    size: int | None = None
    """N, if it is the same in all columns of the page."""

    def label(self, without: Iterable[str] = (), sized: bool = False) -> str | None:
        """``sized``: with N behind it, as it prints."""
        left_out = {*without}
        said = [
            ": ".join(filter(None, (self.names[name], value)))
            for name, value in self.values.items()
            if name not in left_out
        ]
        text = ", ".join(said)
        if sized and self.size is not None:
            text = f"{text} (N={self.size})" if text else f"N={self.size}"
        return text or None


@dataclass
class Line:
    """A row before it is printed, with the rows below it."""

    label: str
    cells: dict[str, str] = field(default_factory=dict)
    kind: str = "value"
    line: str = ""
    said: str = ""
    at: tuple[str, str] | None = None
    """The value that the row and those below it stand for: ``("SEX", "F")``."""
    section: bool = False
    """Is it the heading of ``row_groups=``?"""
    below: list[Line] = field(default_factory=list)
    why: dict[str, Callable[[], Behind]] = field(default_factory=dict)
    """What stands behind a cell, for ``.explain()``."""
    numbers: dict[str, tuple[int, int]] = field(default_factory=dict)
    """Where the numbers of a cell stand in ``Board.numbers``."""
    source: Any = None
    """What a comparison needs: see ``_compare.py``."""
    look: Look | None = None
    """How the numbers of this row print."""
    unseen: Line | None = None
    """The heading above this first row, if it does not print."""
    who: Mask | None = None
    """The subjects of a subgroup. They stay if its only row takes its place."""
    variable: str | None = None
    """The variable that this row and those below it are about, at its first row."""
    gap: bool | None = None
    """Does an empty line stand above it? None: the report decides, as for classes."""

    def take(self, other: Line) -> None:
        """The cells of another row stand in this one."""
        self.cells, self.kind, self.line = other.cells, "value", other.line
        self.section = False
        self.why, self.numbers = other.why, other.numbers
        self.source, self.look = other.source, other.look


def _same_heading(last: Sequence[Line], first: Sequence[Line]) -> bool:
    """Do two steps name the same thing, and have no numbers beside the name?"""
    both = [*last, *first]
    return (
        len(both) == 2
        and all(one.kind == "heading" and not one.cells for one in both)
        and last[0].label == first[0].label
    )


def _nameless(rows: Sequence[Line]) -> Line | None:
    """The only row of a row group, if neither the row nor its heading has a name."""
    while len(rows) == 1 and not rows[0].label:
        if rows[0].cells:
            return None if rows[0].below else rows[0]
        rows = rows[0].below
    return None


def _idle(
    rows: Any, step: Step, numbers: Sequence[Mapping[str, Any]], named: Iterable[str]
) -> str | None:
    """Why a ``.precision()`` changes nothing. None: only values are missing.

    ``named``: the statistics of the rows that ``rows=`` names.
    """
    all_ = (str(one["statistic"]).partition(" ci ")[0] for one in numbers)
    shown = dict.fromkeys(all_ if rows is None else named)
    names = [*step.what] if isinstance(step.what, Mapping) else [*shown]
    for one in numbers if {*names} & {*shown} else ():
        if one["statistic"] in names and (one["value"] or 0) != one["value"]:
            return None
    said = "" if rows is None else f"rows={rows!r}, "
    if isinstance(step.what, Mapping):
        said += ", ".join(f'{k.replace(" ", "_")}="{v}"' for k, v in step.what.items())
    else:
        said += f'"{step.what}"'
    here = [name for name in names if name in shown]
    if here and isinstance(step.what, Mapping):
        why = (
            f"the decimals of {here[0]} stand in stats= already, for example "
            f'"{{{here[0]}:.1f}}", and they win. Change them there, or write '
            f'"{here[0]}" without decimals'
        )
    elif here:
        why = "the decimals stand in stats= already, or no number is measured"
    else:
        who = "The table has" if rows is None else "They show"
        why = f"these rows do not show {names[0]}. {who} {', '.join(shown)}"
    return f"precision({said}) changes nothing: {why}."


def _listed(value: Any) -> Iterable[Any]:
    return value if isinstance(value, list | tuple | set | frozenset) else [value]


def _names(words: Sequence[str]) -> str:
    """``Sex, Race and Age``, or with semicolons if a name has a comma of its own."""
    if len(words) > 2 and any("," in one or " and " in one for one in words):
        return "; ".join(words)
    return listed(words)


def _is_n(part: Part, step: RowStep) -> bool:
    """Is 100 % the N that the table prints, above the columns or beside ``id=``?"""
    beside = part.own_unit and not part.row_groups and step.denominator == RECORD
    return beside or not step.own_whole


def _filter(part: Part, step: RowStep) -> dict[str, Any]:
    """``where=`` of the table, or that of a step with data of its own."""
    own = part.own
    if own is None or own.data is None:
        return dict(part.records.where)
    late = step.where if step.denominator in (WHOLE, KNOWN, ACROSS) else step.among
    return {**(own.where or {}), **(late or {})}


def set_apart(lines: Sequence[Line]) -> Sequence[Line]:
    """Classes below a label have the empty lines between them that they have alone.

    The report sets blocks of indented rows apart, but only at the left edge.
    """
    for before, line in pairwise(lines):
        if line.gap is None and printed([before, line]) > 2:
            line.gap = True
    return lines


def _in_blocks(
    made: Iterable[tuple[Call, list[Line]]], apart: bool = True
) -> list[Line]:
    """The rows of all steps, each step below its heading and apart from the others.

    ``apart``: also the classes below a heading.
    """
    out: list[Line] = []
    before: Call | None = None
    for call, pairs in groupby(made, key=lambda pair: pair[0]):
        lines = [line for _, own in pairs for line in own]
        if not lines:
            continue
        if call.heading is not None:
            if apart:
                set_apart(lines)
            lines = [Line(call.heading, kind="heading", below=lines)]
        if before is not None:
            lines[0].gap = not (before.alone and call.alone)
        out, before = [*out, *lines], call
    return out


def _groups(parts: Sequence[Part]) -> list[list[Part]]:
    """Parts beside each other that stand in the same row groups."""
    out: list[list[Part]] = []
    for part in parts:
        if out and out[-1][-1].stands_with(part):
            out[-1].append(part)
        else:
            out.append([part])
    return out


def printed(lines: Sequence[Line]) -> int:
    return sum(1 + printed(one.below) for one in lines)


# ---- the table


class Arranged:
    """All pages of a table."""

    def __init__(
        self, asked: Asked, parts: Sequence[Part], look: Look, by_row: ByRow = (),
        beside: Sequence[ColumnStep] = (), first: Records | None = None,
        without: Collection[tuple[str, str]] = (), may_fold: bool = True,
        mark: str = ".",
        denominator: tuple[str | None] | None = None,
    ) -> None:  # fmt: skip
        """``without``: columns that the table leaves out, ``("AESEV", "Missing")``.

        ``may_fold=False``: each row group has a heading, also with one row only.
        ``mark``: the decimal mark of the numbers.
        ``denominator``: the label of ``.add_denominator()``, if the table has one.
        """
        # A look of its own: it remembers which steps changed a number of this table.
        look = Look(look.steps)
        self.asked, self.parts, self.look, self.by_row = asked, parts, look, by_row
        self.without, self.mark, self._said_beside = without, mark, beside
        self.may_fold = may_fold
        self.folded: dict[str, None] = {}
        """What the heading of the folded rows is on each page, ``""`` without one."""
        self._looks: dict[tuple[int, ...], Look] = {(): look}
        self._hit: dict[int, dict[str, None]] = {}
        """Which ``rows=`` name a row, and the statistics of these rows."""
        self._splits: dict[str, dict[str, None]] = {}
        """The values of each variable that a row can stand for, for ``rows=``."""
        self._labels: dict[str, None] = {}
        self.notes: list[str] = []
        self.at: list[tuple[Part, RowStep]] = []
        """The step that makes its rows now."""
        self.said: dict[str, list[tuple[Part, RowStep]]] = {}
        """Who said a note."""
        self.of_value: dict[str, str] = {}
        """Notes with the variable of one row, and the same ones without it."""
        self.short: dict[str, str] = {}
        """Notes with a condition, and the same ones without it."""
        """Of each variable, by row group and column: the subjects without a value."""
        self.of_row: dict[str, list[tuple[Part, RowStep]]] = {}
        """The notes about one row, and all steps that can have a row of this name."""
        self.on: dict[str, set[Pairs] | None] = {}
        """The pages on which a note is true, ``None`` for all."""
        self.lost: dict[Any, Lost] = {}
        """Who has a row without being at risk, on each page."""
        self.about: dict[str, str] = {}
        """The notes on the values of a variable that some steps use."""
        self.kept: dict[Any, Any] = {}
        """What the steps remember from one page to the next."""
        self.has_rows: set[int] = set()
        """The steps that made a row, on any page."""
        self._sizes: dict[Pairs, int] = {}
        steps = [step for part in parts for step in part.steps]
        self.steps = steps
        if not steps:
            example = '.add_count(rows="Any adverse event") or .add_summary("age")'
            if asked.finished:
                example = '.add_numbers(data, rows="label", stats="{mean:.1f}")'
            raise InputError(
                f"The table has no rows yet. Add some, for example {example}."
            )
        self.first = first or parts[0].records
        """The records that say who is counted: N."""
        self._outer: Arranged | None = None
        self._check_words()
        self.shows_missing = any(one.shows_missing for one in beside)
        for part in parts if not all(one.shows_missing for one in beside) else ():
            if part.own_unit:
                raise InputError(
                    f"add_comparison(): the rows below {part.heading!r} do not count "
                    "subjects, and several events of one subject are not independent, "
                    "so no test fits. Put them into a table of their own."
                )
        self.gives_columns = any(step.gives_columns for step in steps)
        if self.gives_columns:
            self.asked = asked = replace(asked, columns=(STATISTICS,))
        self.parts, self.steps = parts, steps
        self.groups = _groups(parts)
        calls = [(s, c) for p in parts for s, c in zip(p.steps, p.calls, strict=True)]
        self.above = {id(step): call.heading for step, call in calls}
        """The heading of the call behind each step."""
        self.leaves = self._plain_leaves()
        if self.leaves and denominator:
            self.leaves = self._with_whole(self.leaves, *denominator)
        if not self.leaves and not asked.finished:
            name = next(n for n in reversed(asked.columns) if n not in WORDS)
            raise InputError(
                f"columns=: no record has a value of {name}, so the table has no "
                "columns. To print the column headers without data, list the values: "
                f'levels={{"{name}": ["first value", "second value"]}}.'
            )
        named = {(step.given, p.text) for step in steps for p in step.stats}
        lists = any(len(s.stats) > 1 for s in steps)
        self.same = (
            steps[0].stats[0]
            if len(named) == 1
            and not lists
            and STATISTICS not in asked.columns
            and not any(p.listed for step in steps for p in step.stats)
            else None
        )
        """The cell of all rows. It is named once, below the headings."""
        self.beside = [one.start(self) for one in beside]

    @property
    def sets_apart(self) -> bool:
        """Do empty lines stand between the classes below a label?

        They stand deeper in a subgroup.
        """
        return not self.asked.subgroups

    def for_part(self, part: Part) -> Arranged:
        """The table as a part sees it: its own records say who is counted."""
        if not part.own_unit:
            return self
        key = ("part", id(part))
        if key not in self.kept:
            own = copy(self)
            own.first, own._sizes, own._outer = part.records, {}, self
            self.kept[key] = own
        found: Arranged = self.kept[key]
        return found

    @property
    def across(self) -> bool:
        """Does each statistic have a column?"""
        return STATISTICS in self.asked.columns

    def _check_words(self) -> None:
        if VARIABLES in self.asked.columns and not all(
            step.can_stand_beside for step in self.steps
        ):
            raise InputError(
                "variables_in_columns=True puts numeric variables beside each other, "
                "so it works with add_summary() only. Put the other rows into another "
                "table."
            )

    def note(
        self, text: str | None, short: str | None = None, page: Pairs | None = None
    ) -> None:
        """``short``: the same note without its conditions, see `_in_one_note`.

        ``page``: the only page on which it is true, such as one with a number.
        """
        if text and self.first.counts_records:
            text = of_records(text, self._words_of_user)
            short = short and of_records(short, self._words_of_user)
        if text and short and short != text:
            self.short[text] = short
        if text and text not in self.notes:
            self.notes.append(text)
        if text:
            self._true_on(self.on, text, None if page is None else {page})
            own = self.said.setdefault(text, [])
            own += [x for x in self.at if not any(s is x[1] for _, s in own)]

    @staticmethod
    def _true_on(
        on: dict[str, set[Pairs] | None], text: str, pages: set[Pairs] | None
    ) -> None:
        """Another place has the same text."""
        old = on.get(text, set())
        on[text] = None if old is None or pages is None else old | pages

    def _note_lost(self) -> None:
        for one in self.lost.values():
            if one.who:
                self.at[:] = one.at
                text = one.text(len(one.who))
                self.note(text, page=one.page)
                self.of_row[text] = one.rows
        self.at.clear()

    def note_about(
        self, name: str | None, text: str, steps: Sequence[tuple[Part, RowStep]]
    ) -> None:
        """A note on a variable, from these steps. Another step can have another one."""
        self.note(text)
        if name is not None and self.first.counts_records:
            text = of_records(text, self._words_of_user)
        if name is not None:
            self.about[text] = name
            own = self.said[text] = self.said.get(text, [])
            own += [x for x in steps if not any(s is x[1] for _, s in own)]

    def _in_one_note(self) -> None:
        """One note on 100 % for steps that differ only in ``where=``.

        Each has a text of its own above its rows, which says what the condition says.
        """
        every = [(p, s) for p in self.parts for s in p.steps if s.has_percent]
        for short in dict.fromkeys(self.short.values()):
            long = [text for text in self.notes if self.short.get(text) == short]
            each = [
                {(p.heading, self._label_above(s)) for p, s in self.said[text]}
                for text in long
            ]
            names = set().union(*each)
            twice = len(names) < sum(map(len, each))  # one label, two conditions
            blocks = [{id(s) for _, s in self.said[text]} for text in long]
            # The text of a block says it only if it is about these rows alone.
            silent = any(
                self._label_above(s) is None and id(other) not in own
                for text, own in zip(long, blocks, strict=True)
                for p, s in self.said[text]
                for q, other in every if q.place == p.place
            )  # fmt: skip
            if len(long) > 1 and not twice and not silent and (None, None) not in names:
                self._join(long, short)
        each_row = [text for text in self.notes if text in self.of_value]
        for short in dict.fromkeys(self.of_value[text] for text in each_row):
            by_row = [text for text in each_row if self.of_value[text] == short]
            if len(by_row) > 3:
                self._join(by_row, short)

    def _join(self, notes: Sequence[str], text: str) -> None:
        """One note in place of several."""
        said = self.said.setdefault(text, [])
        said += [pair for one in notes for pair in self.said[one] if pair not in said]
        self.notes[self.notes.index(notes[0])] = text
        self.notes[:] = dict.fromkeys(one for one in self.notes if one not in notes)

    def _label_above(self, step: RowStep) -> str | None:
        """The text of ``label=``."""
        own = step.heading if isinstance(step.heading, str) else None
        return self.above.get(id(step)) or own or None

    def _with_rows(self, text: str) -> str:
        """The note with the name of its rows, if it is not true for all of them."""
        here = self.said.get(text, [])
        if here and text.startswith(SHARES):
            every = [(p, s) for p in self.parts for s in p.steps if s.has_percent]
            mine = {id(s) for _, s in here}
            others = [(p, s) for p, s in every if id(s) not in mine]
            if others:
                text, names = text.removeprefix(SHARES), self._rows_of(here, every)
                if len(names) < 3 or not all(_is_n(*one) for one in others):
                    return f"{_names(names)}: {text}"
                return f"Where 100 % is not N, it {text.removeprefix('100 % ')}"
        if here and len(self.of_row.get(text, here)) > len(here):
            return f"{_names(self._rows_of(here, self.of_row[text]))}, {text}"
        mine = {id(s) for _, s in here}
        if here and (name := self.about.get(text)) and (any(
            {id(s) for _, s in self.said[x]} != mine
            for x, other in self.about.items() if other == name
        ) or any(
            name in (s.where or {}) and id(s) not in mine
            for p in self.parts for s in p.steps
        )):  # fmt: skip
            start = text[:1].lower() if text.startswith((LEFT, NO_PLACE)) else text[:1]
            every = [(p, s) for p in self.parts for s in p.steps]
            if names := self._rows_of(here, every):
                return f"{_names(names)}, {start}{text[1:]}"
        if here and text.startswith("Each "):
            alike = [own for one, own in self.said.items() if one.startswith("Each ")]
            parts = [{id(p) for p, _ in own} for own in alike]
            # The rows of a step with id= count events, and not each subject once.
            parts += [{id(p)} for p in self.parts if p.own_unit]
            every = [pair for own in alike for pair in own]
            if all(p.own is not None and p.own.per_subject for p, _ in here):
                every = [(p, s) for p in self.parts for s in p.steps]
                parts = [{id(p) for p, _ in every}]  # the choice of one step only
            if {id(p) for p, _ in here} < set().union(*parts):
                who = _names(self._rows_of(here, every))
                return f"{who}: {text[0].lower()}{text[1:]}"
        return text

    def _rows_of(
        self, here: Sequence[tuple[Part, RowStep]],
        every: Sequence[tuple[Part, RowStep]],
    ) -> list[str]:  # fmt: skip
        """``Race``, ``Sex (2 of 2)``: the lines above these steps, or their rows.

        A line stands for all steps of ``every`` below it. ``every``: those that could
        be meant too.
        """
        mine, all_ = ({id(s) for _, s in pairs} for pairs in (here, every))
        left, out = {*mine}, dict[str, None]()
        for name, steps in self._places:
            own = steps & all_
            if not own & left or not own <= mine:
                continue
            # "Any event" can stand in a block too, where its name is longer.
            alike = [
                x for other, x in self._places if f", {other}".endswith(f", {name}")
            ]
            if any((x & all_) - mine for x in alike):
                name = f"{name} ({alike.index(steps) + 1} of {len(alike)})"
            left, out[name] = left - own, None
        return [*out]

    @cached_property
    def _places(self) -> list[tuple[str, set[int]]]:
        """The text of each block, each ``label=`` and each step, and what is below."""
        out: list[tuple[str, set[int]]] = []
        for (_, block), some in groupby(self.parts, lambda p: (p.place, p.heading)):
            parts = [*some]
            pairs = [
                (call, step.name(part.records) or step.name_of_all(part.records), step)
                for part in parts
                for step, call in zip(part.steps, part.calls, strict=True)
                if id(step) in self.has_rows
            ]
            if block:
                out.append((block, {id(step) for *_, step in pairs}))
            else:
                out += self._in_sections(parts)
            for _, made in groupby(pairs, lambda pair: id(pair[0])):
                own = [*made]
                label = own[0][0].heading
                above = ", ".join(filter(None, (block, label)))
                if label:
                    out.append((above, {id(step) for *_, step in own}))
                for _, name, step in own:
                    out.append((", ".join(filter(None, (above, name))), {id(step)}))
        return out

    def _in_sections(self, parts: Sequence[Part]) -> Iterator[tuple[str, set[int]]]:
        """``Each Visit``: several steps in row groups, beside rows outside of them."""
        if len({p.row_groups for p in self.parts}) < 2:
            return
        for names, own in groupby(parts, lambda p: p.row_groups):
            made = [(p, s) for p in own for s in p.steps if id(s) in self.has_rows]
            if names and len(made) > 1:
                label = made[0][0].records.label
                said = listed(label(x).strip() or x for x in names)
                yield f"Each {said}", {id(step) for _, step in made}

    def filter_of(self, part: Part, step: RowStep) -> dict[str, Any]:
        """What chose the records of a step, if other rows use the same data without it.

        So a filter that holds for all of them is not repeated in a note.
        """
        data = part.records.data.native
        alike = [
            _filter(p, s) for p in self.parts for s in p.steps
            if p.records.data.native is data
        ]  # fmt: skip
        return {
            name: want
            for name, want in _filter(part, step).items()
            if not all(name in one and equal(one[name], want) for one in alike)
        }

    @cached_property
    def _words_of_user(self) -> set[str]:
        """Labels and values, which our notes repeat letter for letter."""
        out: list[Any] = []
        for part in self.parts:
            records = part.records
            names = {*records.table.names, *records.data.names}
            out += [part.heading, *names, *map(records.label, names)]
            for said in records.levels.values():
                out += [said] if isinstance(said, str) else said
            for step in part.steps:
                out += [step.label, step.text, step.heading, self.above.get(id(step))]
                for name in step.variables if step.by_value else ():
                    out += records.codes(name)[1]
        return {x for x in out if isinstance(x, str)}

    def look_of(
        self, chain: Sequence[Collection[str]], pairs: Iterable[tuple[str, str]],
        shown: Iterable[str] = (),
    ) -> Look:  # fmt: skip
        """The look of a row, with the steps that name it in ``rows=``.

        ``chain``: the names of all that stands above it, of the row, and of its
        statistic. ``pairs``: the variables and values that it stands for. ``shown``:
        its statistics.
        """
        at = {name: {*map(str, _listed(want))} for name, want in pairs}
        for name, values in at.items():
            self._splits.setdefault(name, {}).update(dict.fromkeys(sorted(values)))
        self._labels |= dict.fromkeys(sorted({x for one in chain for x in one}))
        hit = []
        for i, (rows, _) in enumerate(self.by_row):
            if isinstance(rows, Mapping):
                wanted = {k: {*map(str, _listed(v))} for k, v in rows.items()}
                ok = all(at.get(k, set()) & v for k, v in wanted.items())
            else:
                ok = any(leads_to(str(x).strip(), chain, 2) for x in _listed(rows))
            if ok:
                hit.append(i)
        key = tuple(hit)
        for i in hit:
            self._hit.setdefault(i, {}).update(dict.fromkeys(shown))
        if key not in self._looks:
            more = [step for i in hit for step in self.by_row[i][1]]
            self._looks[key] = Look((*self.look.steps, *more))
        return self._looks[key]

    def _check_rows(self) -> None:
        for i, (rows, _) in enumerate(self.by_row):
            if i not in self._hit:
                raise InputError(
                    f".precision(rows={rows!r}): no row fits. {self._right_rows(rows)}"
                )

    def _right_rows(self, rows: Any) -> str:
        """What can stand in ``rows=`` here."""
        if not isinstance(rows, Mapping):
            known = [*self._labels, *(x for one in self._splits.values() for x in one)]
            unseen = {""} | ({EVERYBODY} if not self.asked.subgroups else set())
            known = [one for one in known if one not in unseen]
            return nearest(rows, dict.fromkeys(known), "The rows are")
        strange = [name for name in rows if name not in self._splits]
        if not self._splits:
            return (
                "Only a variable that splits this table can stand there, and it has "
                'none. Write the printed label of a row, rows="age".'
            )
        if strange:
            return (
                "Only variables that split this table can stand there: "
                f"{', '.join(self._splits)}, and not {strange[0]}."
            )
        name = next(iter(rows))
        values = map(str, _listed(rows[name]))
        return nearest(next(values, ""), self._splits[name], f"{name} has")

    def _check_used(self, boards: Sequence[Board]) -> None:
        """Stop at a ``.precision()`` that changed no number of the whole table."""
        numbers = [one for board in boards for one in board.numbers]
        if not numbers:
            return
        own: list[tuple[Any, Step, Iterable[str]]]
        own = [(None, step, ()) for step in self.look.steps]
        for i, (rows, steps) in enumerate(self.by_row):
            own += [(rows, step, self._hit.get(i, ())) for step in steps]
        used: set[int] = set()
        first = [len(self.look.steps)]
        for _, steps in self.by_row:
            first.append(first[-1] + len(steps))
        for hit, look in self._looks.items():
            at = [*range(first[0])]
            for i in hit:
                at += range(first[i], first[i + 1])
            used |= {at[i] for i in look.used}
        for i, (rows, step, named) in enumerate(own):
            idle = i not in used and not step.of_theme
            if idle and (text := _idle(rows, step, numbers, named)):
                raise InputError(text)

    # ---- values of the columns that split the table

    def cut(self, records: Records, name: str, label: str) -> Cut:
        """One value of a variable, for the records of a part."""
        if label == self.asked.total and name == self.asked.whose_total:
            return records.total(name, label, "total=")
        cuts = records.cuts(name, "columns=")
        if label in cuts:
            return cuts[label]
        for part in self.parts:  # another part has it
            if part.records.has(name) and label in (
                other := part.records.cuts(name, "columns=")
            ):
                nobody = np.zeros(records.data.count, bool)
                if part.records.people is records.people:
                    return replace(other[label], rows=nobody)
                none = np.zeros(records.table.count, bool)
                return replace(other[label], rows=nobody, who=none)
        raise AssertionError(label)

    def values(self, name: str, word: str, parts: Sequence[Part]) -> list[str]:
        """The labels of a column, the total last."""
        out: dict[str, None] = {}
        for part in parts:
            records = part.records
            if records is not self.first and not records.has(name):
                continue
            for label, one in records.cuts(name, word).items():
                used = one.of_subject or one.listed or (one.rows & records.kept).any()
                if used:
                    out[label] = None
            for text in records.notes_of(name):
                self.note(text)
        if name == self.asked.whose_total and self.asked.total is not None:
            self.first.total(name, self.asked.total, "total=")
            out[self.asked.total] = None
        if MISSING in out and self._is_empty(name, parts):
            last = [MISSING, *filter(None, [self._total_of(name)])]
            out = dict.fromkeys([*(x for x in out if x not in last), *last])
        return [*out]

    def _total_of(self, name: str) -> str | None:
        return self.asked.total if name == self.asked.whose_total else None

    def _is_empty(self, name: str, parts: Sequence[Part]) -> bool:
        return any(
            part.records.has(name)
            and (one := part.records.cuts(name, "columns=").get(MISSING)) is not None
            and one.kind == EMPTY
            for part in parts
        )

    def who(self, pairs: Pairs) -> Mask:
        """The rows of the subject data on this page, in this row group and column."""
        out = np.ones(self.first.table.count, bool)
        for name, label in pairs:
            records = self.first
            if not records.has(name):
                records = next(p.records for p in self.parts if p.records.has(name))
            out &= self.cut(records, name, label).who
        return out

    def size(self, pairs: Pairs) -> int:
        """N."""
        if pairs not in self._sizes:
            self._sizes[pairs] = self.first.persons(self.who(pairs))
        return self._sizes[pairs]

    def is_subject(self, name: str) -> bool:
        """Does this variable split N?"""
        if self._outer and name in (*self.asked.columns, *self.asked.pages):
            return self._outer.is_subject(name)
        return self.first.of_subject(name)

    def subjects_only(self, pairs: Pairs) -> Pairs:
        return tuple(p for p in pairs if self.is_subject(p[0]))

    def row_total(self, splits: Pairs) -> Pairs:
        """The variables inside which the percentages of a row add up to 100.

        It is the treatment, if another variable splits it. If the table names none, or
        nothing else, all variables but the inner one: birth weight alone, beside each
        other, gives the total over all of them.
        """
        own = self.subjects_only(splits)
        by = tuple(p for p in own if p[0] in self.first.people.by)
        if by and by != splits:
            return by
        return own[:-1] if own == splits else own

    # ---- columns

    def _plain_leaves(self) -> list[Leaf]:
        if self.gives_columns:
            return [*dict.fromkeys(
                Leaf((*filter(None, (group,)), text), (), text, group=group)
                for step in self.steps for group in step.groups
                for text in dict.fromkeys(p.label(level_of(p)) for p in step.stats)
            )]  # fmt: skip
        options: list[list[tuple[str, str]]] = []
        for name in self.asked.columns:
            if name == STATISTICS:
                found = self._statistics()
            elif name == VARIABLES:
                found = [v for v, _ in self._variables()]
            else:
                found = self.values(name, "columns=", self.parts)
            options.append([(name, x) for x in found if (name, x) not in self.without])
        return [self._leaf(path) for path in product(*options)]

    def _words_of(self, leaf: Leaf) -> tuple[str, ...]:
        """``"estimate (ci)"`` and ``"odds ratio (ci)"``: the words for this column."""
        texts = [
            (p.text, p.slots[0].base) for step in self.steps for p in step.stats
            if p.label(level_of(p)) == leaf.statistic
        ]  # fmt: skip
        return tuple(w for text, own in texts
                     for w in (text, text.replace("estimate", own)))  # fmt: skip

    def _statistics(self) -> list[str]:
        cells = [p for step in self.steps for p in step.stats]
        return [*dict.fromkeys(p.label(level_of(p)) for p in cells)]

    def _variables(self) -> list[tuple[str, str]]:
        """The label and the name of each variable of ``add_summary()``."""
        out: dict[str, str] = {}
        texts: dict[str, str] = {}
        for part in self.parts:
            for step in part.steps:
                for name in step.variables:
                    label = step.called(part.records, name)
                    if (other := texts.setdefault(name, label)) != label:
                        raise InputError(
                            f"variables_in_columns=True: {name} has one column and "
                            f"two names, {other!r} and {label!r}. Write the same "
                            "label= in each step, or leave variables_in_columns= "
                            "out: then each step has a row."
                        )
                    if out.setdefault(label, name) != name:
                        raise InputError(
                            f"variables_in_columns=True: {out[label]} and {name} both "
                            f"have the label {label!r}. Give one of them another one: "
                            f"labels={{{name!r}: ...}}."
                        )
        return [*out.items()]

    def _leaf(self, path: Sequence[tuple[str, str]]) -> Leaf:
        said = dict(path)
        return Leaf(
            tuple(label for _, label in path),
            tuple(p for p in path if p[0] not in WORDS),
            said.get(STATISTICS),
            dict(self._variables())[said[VARIABLES]] if VARIABLES in said else None,
        )

    # ---- the column of .add_denominator()

    def _decides(self, part: Part, step: RowStep) -> list[str]:
        """The columns in which another number is 100 %, by the rules of `_Counted`."""
        names = [name for name in self.asked.columns if name not in WORDS]
        who = [name for name in names if self.is_subject(name)]
        of = step.denominator
        if of == WHOLE or of in step.variables:
            return who
        if of == ACROSS:
            return [name for name, _ in self.row_total(tuple((x, "") for x in names))]
        ranks = part.records.ranks
        free = [x for x in names if x in who or ranks.get(x) is None]
        if of in (KNOWN, RECORD):
            return free
        if of not in names:
            outside = of in (*self.asked.pages, *part.row_groups)
            return [] if outside and of in part.records.people.by else who
        upto = free[: free.index(of) + 1] if of in free else []
        return upto if of in who else [*upto, *who]

    def _with_whole(self, leaves: list[Leaf], label: str | None) -> list[Leaf]:
        """A column with the number that is 100 % before the columns that it is for."""
        steps = [(p, s) for p in self.parts for s in p.steps if s.has_whole]
        if not steps:
            raise InputError(
                f"{DENOMINATOR}: no percentage stands in this table, so no number is "
                "100 %. Leave this step out."
            )
        if not any(s.own_whole for _, s in steps):
            n = self._first_n()
            raise InputError(
                f"{DENOMINATOR}: 100 % is the number of subjects of each column, and "
                f"the column header shows it already, N={n}. Leave it out. The step "
                f"is for another 100 %, such as denominator={RECORD}."
            )
        columns = self.asked.columns
        names = {name for part, step in steps for name in self._decides(part, step)}
        depth = max((columns.index(name) + 1 for name in names), default=0)
        out: list[Leaf] = []
        for above, own in groupby(leaves, lambda one: one.path[:depth]):
            beside = [*own]
            taken = {one.path[depth] for one in beside if len(one.path) > depth}
            first = beside[0]
            splits = first.splits[:depth]
            path = (*above, self._whole_label(label, taken))
            out.append(Leaf(path, splits, whole=first.splits))
            if depth == len(columns):  # below the treatment, beside this number
                beside = [replace(one, path=(*one.path, "")) for one in beside]
            out += beside
        return out

    def _first_n(self) -> int:
        first = next(iter(self.combinations(self.asked.pages, "pages=", self.parts)))
        return self.size(self.subjects_only(first + self._plain_leaves()[0].splits))

    @staticmethod
    def _whole_label(label: str | None, taken: Collection[str]) -> str:
        """N for normal is a value too."""
        if label is None:
            return next(x for x in ("N", "100 % (N)", "") if x not in taken)
        if label in taken:
            raise InputError(
                f"{DENOMINATOR}: the table has a column {label!r} already. Write "
                'another label, for example label="Patients".'
            )
        return label

    def columns(self, page: Pairs) -> list[Column]:
        """The headings, with N at the last column that changes it."""
        if self.asked.finished:
            return [
                Column(leaf.key or EVERYBODY, "")
                if not leaf.path
                else Column(leaf.key, leaf.path[-1], leaf.path[:-1])
                for leaf in self.leaves
            ]
        if self.gives_columns:
            return [
                Column(one.key, one.path[-1], one.path[:-1], role="effect",
                       said=self._words_of(one))
                for one in self.leaves
            ]  # fmt: skip
        out = []
        last = self._last_with_n
        elsewhere = self.size_of(page) is not None or self._sections_say_n
        for leaf in self.leaves:
            role = "whole" if leaf.is_whole else "group"
            # A number for several treatments is no column of subjects.
            wide = role == "whole" and last is not None and last >= len(leaf.path) - 1
            if elsewhere or wide:
                above = "" if wide else self._named_above()
                path = [*filter(None, [above]), *leaf.path]
                path = path or [""]
                out.append(
                    Column(
                        leaf.key or EVERYBODY, path[-1], tuple(path[:-1]), None,
                        self._group(page, leaf), role,
                        path=tuple(path),
                    )
                )  # fmt: skip
                continue
            size = self.size(page + self.subjects_only(leaf.splits))
            n = f"N={size}"
            path = [*leaf.path]
            plain, at = tuple(path), last
            if last is None:
                above = self._named_above()
                path = [f"{above}\n{n}".strip(), *path]
                plain, at = (above, *leaf.path), 0
            elif last < len(path) - 1:
                path[last] = f"{path[last]}\n{n}"
            count = None
            if len(path) == 1 or last == len(path) - 1:
                count = size
                path[-1] = path[-1].removesuffix(n).strip()
            out.append(
                Column(
                    leaf.key or EVERYBODY, path[-1], tuple(path[:-1]), count,
                    self._group(page, leaf), role,
                    path=plain, size=(size, at or 0),
                )
            )  # fmt: skip
        return out

    def _changes_n(self, name: str) -> bool:
        return name not in WORDS and self.is_subject(name)

    @property
    def _last_with_n(self) -> int | None:
        """The last of the columns that change N."""
        dims = enumerate(self.asked.columns)
        return max((i for i, d in dims if self._changes_n(d)), default=None)

    def size_of(self, page: Pairs) -> int | None:
        """N of a page, if its columns do not change it: it stands in the label."""
        if self.asked.finished or self.gives_columns or not self.subjects_only(page):
            return None
        return self.size(page) if self._last_with_n is None else None

    @property
    def _sections_say_n(self) -> bool:
        """Do all rows stand below a treatment that prints its own N?"""
        return self._last_with_n is None and all(
            any(map(self.is_subject, part.row_groups)) for part in self.parts
        )

    def _named_above(self) -> str:
        """The name of the first column variable, if the user wrote one."""
        dims = [d for d in self.asked.columns if d not in WORDS]
        if not dims:
            return ""
        records = next(p.records for p in self.parts if p.records.has(dims[0]))
        return records.written(dims[0]) or ""

    def _group(self, page: Pairs, leaf: Leaf) -> Any:
        pairs = self.subjects_only(leaf.splits)
        kinds = [self.cut(self.first, *pair).kind for pair in pairs]
        kind = next((k for k in kinds if k != SINGLE), SINGLE) if kinds else TOTAL
        names = tuple(label for _, label in pairs) or (EVERYBODY,)
        return self.first.group(names, kind, self.who(page + pairs))

    # ---- pages and row groups

    def combinations(
        self, names: Sequence[str], word: str, parts: Sequence[Part], above: Pairs = ()
    ) -> Iterator[Pairs]:
        """The values of these variables, without those that nobody has."""
        for name in names:
            if any(p.records.hides_n(name) for p in parts) and word != "subgroups=":
                self.note(
                    f"N is not split by {self.label(name) or name}: the subject data "
                    "have no such variable, so nobody knows the value of subjects "
                    "without a record."
                )
        options = [
            [(name, label) for label in self.values(name, word, parts)]
            for name in names
        ]
        for pairs in product(*options):
            if self._exists(above + pairs, parts):
                yield pairs

    def _exists(self, pairs: Pairs, parts: Sequence[Part]) -> bool:
        if not pairs:
            return True
        holder = [
            next(p.records for p in (*parts, *self.parts) if p.records.has(name))
            for name, _ in pairs
        ]
        cuts = [
            self.cut(records, *pair)
            for records, pair in zip(holder, pairs, strict=True)
        ]
        cuts = [one for one in cuts if not one.listed]  # a listed value always prints
        people = [one.who for one in cuts if one.of_subject]
        if people and not np.logical_and.reduce(people).any():
            return False
        visits = [one for one in cuts if not one.of_subject]
        if not visits:
            return True
        for part in parts:
            if all(part.records.has(one.name) for one in visits):
                own = [self.cut(part.records, one.name, one.label) for one in visits]
                if np.logical_and.reduce(
                    [part.records.kept, *(o.rows for o in own)]
                ).any():
                    return True
        return False

    def _note_who(self) -> None:
        """Say that a mean age beside adverse events is not that of all subjects."""
        names: dict[str, int] = {}
        for part in self.parts:
            records = part.records
            for step in () if part.own_unit else part.steps:
                yes = getattr(step, "yes", None)
                first = (yes,) if yes else step.variables[:1]
                only = step.where and not yes
                if records.own or only or not all(map(records.of_subject, first)):
                    continue
                of = step.denominator
                if isinstance(of, str) and records.of_subject(of):
                    continue  # 100 % is every subject of this column, its note says so
                for name in step.variables if step.can_stand_beside else first:
                    if records.of_subject(name):
                        names[step.called(records, name)] = records.all.count
        who = self.first.people
        if who.single and who.twice and not (self.gives_columns or self.asked.finished):
            self.note("N counts the subjects with a record in these data.")
        whole = self.size(())
        for count in dict.fromkeys(names.values()):
            if count < whole:
                own = " and ".join(k for k, v in names.items() if v == count)
                self.note(
                    f"{own}: only the subjects with a record are counted, {count} of "
                    f"{whole}."
                )

    def empty_columns(self, pages: Sequence[Page]) -> set[tuple[str, str]]:
        """The columns "Missing" in which nobody is counted.

        A subject can have a record without a grade, and be counted at another one.
        """
        out = set()
        for name in self.asked.columns:
            if name in WORDS or self.is_subject(name):
                continue
            own = [one for one in self.leaves if (name, MISSING) in one.splits]
            keys = {one.key for one in own}
            if (
                0 < len(own) < sum(not one.is_whole for one in self.leaves)
                and self._is_empty(name, self.parts)
                and not any(
                    row.why[key]().is_used
                    for page in pages
                    for row in page.board.rows
                    for key in keys & {*row.why}
                )
            ):
                out.add((name, MISSING))
        return out

    def _note_empty(self) -> None:
        """Say how many empty values ``"!=NONE"`` lets in, in every ``where=``."""
        for part in () if self.asked.finished else self.parts:
            for name, text in part.records.notes_of_filters():
                self.note_about(name, text, [(part, step) for step in part.steps])

    def _note_weight(self) -> None:
        """Say what ``weight=`` did, and which values have nobody."""
        asked = self.asked
        for part in self.parts:
            used = {*asked.columns, *asked.pages, *asked.subgroups, *part.row_groups}
            used |= {x for s in part.steps if s.by_value for x in s.variables}
            self.note(note_of(part.records.data, used))

    def _note_rows(self) -> None:
        """Say that ``count_rows=`` counts no persons, and what an interval assumes."""
        if self.first.people.counts_rows:
            self.note("Counts are records, not persons.")
        for part in self.parts:
            if part.own is not None and part.own.id is Word.EACH_ROW:
                self.note(
                    f"{part.heading}: N is the number of records, not of persons."
                )
        if any(self._takes_as_independent(part) for part in self.parts):
            self.note("The statistics take each record as independent.")

    def _takes_as_independent(self, part: Part) -> bool:
        """Does a number of these records need that no two are of one person?"""
        if not part.records.counts_records:
            return False
        cells = [cell for step in part.steps for cell in getattr(step, "stats", ())]
        names = [slot.name for cell in cells for slot in cell.slots]
        return (
            bool(self.beside)
            or any(
                step.gives_columns or "survival" in step.kinds for step in part.steps
            )
            or any(re.search(r"\b(ci|se)\b", name) for name in names)
        )

    def _note_codes(self) -> None:
        """Say how many values ``na_values=`` took out of the variables in use."""
        counts: list[Any] = []
        for part in () if self.asked.finished else self.parts:
            records, own = part.records, part.records.people
            names = {**records.table.emptied, **records.data.emptied}
            always = mentioned(
                names, self.asked, part.row_groups, self._said_beside, records.where,
                records.also, own.where, own.by,
            )  # fmt: skip
            for name in names:
                used = [
                    (step.where, getattr(step, "risk", None)) for step in part.steps
                    if name in records.ranks or mentioned([name], step)
                ]  # fmt: skip
                if used or name in always:
                    used = [(None, None)] if name in always else used
                    counts.append(records.emptied(name, used))
        self.note(note_of_codes(counts))

    def pages(self) -> list[Page]:
        self._note_rows()
        self._note_weight()
        self._note_who()
        self._note_empty()
        self._note_codes()
        names = self.asked.pages
        labels = {name: self.label(name) for name in names}
        made = [
            (page, labels, *self._board(page))
            for page in self.combinations(names, "pages=", self.parts)
            if not all(Body.is_other(p, page) for p in self.parts)
        ]
        self._check_rows()
        for beside in self.beside if made else ():
            beside.columns()
            beside.check()
        self._check_used([board for _, _, board, *_ in made])
        for step in self.steps:
            step.finish(self)
        self._note_lost()
        self._in_one_note()
        on: dict[str, set[Pairs] | None] = {}
        for text in self.notes:
            self._true_on(on, self._with_rows(text), self.on.get(text))
        if not made:  # nobody is left, but the headings print
            made.append(((), {}, *self._board(())))
        stub = Stub()
        if len(self.groups) == 1:
            # A page without data does not know whether the others fold.
            *_, first, folds = next((one for one in made if one[-1]), made[0])
            stub = first.stub(folds)
        out = [
            Page(dict(page), own, board, stub, self.size_of(page))
            for page, own, board, *_ in made
        ]
        for one, (page, *_) in zip(out, made, strict=True):
            one.board.stub = stub.text()
            for text, pages in on.items():
                if pages is None or page in pages:
                    one.board.note(text)
            if self.first.counts_records:
                own = self._words_of_user
                one.board.notes[:] = [of_records(x, own) for x in one.board.notes]
            one.board.note_no_value()
        return out

    def label(self, name: str) -> str:
        return next(p.records for p in self.parts if p.records.has(name)).label(name)

    def _board(self, page: Pairs) -> tuple[Board, Body, bool]:
        """The table of a page, its first part, and whether its row groups fold."""
        board = Board(self.look)
        board.mark = self.mark
        board.count_text = "N={n}"
        board.columns = self.columns(page)
        for step in self.beside:
            step.page(board, page)
        bodies = [Body(self, board, parts, page) for parts in self.groups]
        folds = self.may_fold and len(bodies) == 1 and bodies[0].folds
        named = [body.nested[0] for body in bodies if body.nested and not body.heading]
        section = named[0] if named else ""
        said: set[int] = set()
        for body in bodies:
            own = body.part.own_unit and not body.nested
            # A step with an N of its own, or a block of ts.concat().
            level = section if section and own else PART
            part = {level: body.heading} if body.heading else {}
            lines = body.lines(folds)
            if _has_rows(lines):
                self.folded[body.only if folds else ""] = None
            else:
                lines = body.nothing() or lines
            new = body.part.place not in said and (lines or not body.steps)
            for heading in part.values() if new else ():
                said.add(body.part.place)
                sizes = body.sizes(()) if body.part.own_unit else {}
                board.rows.append(
                    Row(heading, sizes, 0, "heading", section=level, at=part)
                )
            if section and not body.nested and not part:
                _as_sections(lines, section)
            _add_rows(board, lines, len(part), part)
        board.look = self.look
        if self.same is not None and not self.across and not self.steps[0].given:
            # Variables beside each other have rows with the name of the statistic.
            if folds or VARIABLES not in self.asked.columns:
                board.cell_text = self.same.label(level_of(self.same))
        for step in self.beside:
            step.notes_of(board)
        if not board.rows:
            board.rows.append(Row("No data", kind=NOTHING))
        return board, bodies[0], folds


def _add_rows(
    board: Board, lines: Iterable[Line], indent: int, above: Mapping[str, str],
    about: str = "",
) -> None:  # fmt: skip
    """``about``: the variable of the line above these."""
    for one in lines:
        at = {**above, **dict([one.at] if one.at else [])}
        own = one.at[0] if one.at and not one.section else one.variable or about
        board.rows.append(
            Row(
                one.label, one.cells, indent, one.kind, line=one.line,
                said=one.said or one.label, why=one.why, numbers=one.numbers,
                at=at, section=one.at[0] if one.at and one.section else "",
                source=one.source, who=one.who, gap=one.gap, variable=own,
            )
        )  # fmt: skip
        _add_rows(board, one.below, indent + 1, at, own)


def _as_sections(lines: Iterable[Line], section: str) -> None:
    """Headings of a step without row groups, in a table that has some.

    They stand where the values of the column ``row group`` stand, and look the same.
    """
    for one in lines:
        if one.kind == "heading":
            one.at, one.section = (section, one.label), True


def _leaves_out(part: Part, step: RowStep, scope: Pairs) -> bool:
    """Does ``where=`` of the step exclude the value of this row group or page?"""
    return any(
        name in (step.where or {})
        and not part.records.allows(name, label, (step.where or {})[name])
        for name, label in scope
    )


def _without_empty(lines: Iterable[Line]) -> list[Line]:
    """Without the headings of row groups that have no rows."""
    out = []
    for one in lines:
        if one.kind == "block" and one.below:
            one.below = _without_empty(one.below)
            one.kind = "block" if one.below else NO_ROWS
        if one.kind != NO_ROWS:
            out.append(one)
    return out


def _has_rows(lines: Sequence[Line]) -> bool:
    """Is there more than the names of row groups?"""
    return any(not one.section or _has_rows(one.below) for one in lines)


def level_of(pattern: Pattern) -> float:
    return pattern.level or 0.95


# ---- the rows of some parts on one page


class Body:
    def __init__(
        self, table: Arranged, board: Board, parts: Sequence[Part], page: Pairs,
        lead: Body | None = None,
    ) -> None:  # fmt: skip
        """``parts``: those that stand in the same row groups, each with own records.

        A body calculates with the records of the first one. It leads those of the
        others, and prints their rows with its own. ``lead``: who does it for this one.
        """
        part = parts[0]
        self.table, self.board = table.for_part(part), board
        self.part, self.page = part, page
        self.parts: Sequence[Part] = parts if lead is None else lead.parts
        self.steps = [step for one in self.parts for step in one.steps]
        """The steps of all of them."""
        self.records = part.records
        self.leaves = table.leaves
        self.section = ""
        self.kept: dict[Any, Any] = {}
        steps = self.steps
        blocks = sum(s.blocks for s in steps)
        if VARIABLES in table.asked.columns:
            blocks = 1
        mixed = table.same is None and not table.across
        counts = any(s.by_value for s in steps)
        in_parts = len(table.groups) > 1 or part.heading is not None
        in_parts |= any(
            table.above.get(id(s)) or isinstance(s.heading, str) for s in steps
        )
        self.headed = blocks > 1 or (mixed and counts) or in_parts
        # "AGE" stands above its mean only, and not above the rows of another step.
        self.headed |= len(steps) > 1 and any(
            s.blocks and not s.by_value and self._has_list(s) for s in steps
        )
        self.for_test = not self.headed and any(
            one.needs_heading(own) for one in table.beside for own in self.parts
        )
        """Is the only reason for a heading that a p-value stands beside it?"""
        self.headed |= self.for_test
        """Does each variable have a heading of its own?"""
        self.nested = tuple(name for name in part.row_groups)
        more = [Body(table, board, [one], page, self) for one in parts[1:]]
        self.bodies: list[Body] = [self, *more]

    @property
    def unsaid(self) -> Pattern | None:
        """What the cells of a part show, if no line but its heading can say it."""
        place = self.part.place
        steps = [s for p in self.table.parts if p.place == place for s in p.steps]
        if not self.part.heading or len(steps) != 1 or not steps[0].by_value:
            return None
        if self.table.above.get(id(steps[0])):
            return None
        if self.table.same is not None or self.table.across or self._has_list(steps[0]):
            return None
        said = steps[0].line(self.records)
        return None if said else steps[0].stats[0]

    @property
    def heading(self) -> str | None:
        """The text of ``ts.concat()``, or ``label=`` above an N of its own."""
        text, said = self.part.heading, self.unsaid
        if not text or said is None:
            return text
        return joined_name(text, said, level_of(said))

    @property
    def folds(self) -> bool:
        """Has each row group the same single row? It stands beside its name."""
        names = self.nested
        if not names or self.table.is_subject(names[-1]) or self.table.asked.subgroups:
            return False
        found, steps = [], []
        for pairs in self._row_groups():
            scope = self.page + pairs
            if not self.is_out(scope):
                found.append(self._rows(scope))
                steps.append([
                    _leaves_out(part, step, scope)
                    for part in self.parts for step in part.steps
                ])  # fmt: skip
        if any(one != steps[0] for one in steps):  # each row needs its own name
            return False
        if not found or any(printed(lines) != 1 for lines in found):
            return False
        self.only = found[0][0].label
        return all(lines[0].label == self.only for lines in found)

    @property
    def is_forest(self) -> bool:
        """Has each subgroup one row, whose cells hold its size?

        Then the numbers stand beside the name of the subgroup, as in a forest plot.
        """
        steps = self.steps
        return (
            bool(self.table.asked.subgroups)
            and len(self.table.groups) == len(steps) == len(steps[0].stats) == 1
            and not self.table.above.get(id(steps[0]))
            and steps[0].tells_size
            and not (steps[0].by_value or steps[0].stats[0].listed)
        )

    @staticmethod
    def is_other(part: Part, scope: Pairs) -> bool:
        """Do all steps say with ``where=`` that they are about something else?

        ``where={"test": "ALT"}`` has no rows in the row group of another test.
        """
        return bool(part.steps) and all(
            _leaves_out(part, step, scope) for step in part.steps
        )

    def is_out(self, scope: Pairs) -> bool:
        """Have no steps of any part rows here?"""
        return all(self.is_other(part, scope) for part in self.parts)

    def _row_groups(self) -> list[Pairs]:
        if "row_groups" not in self.kept:
            self.kept["row_groups"] = [
                *self.table.combinations(
                    self.nested, "row_groups=", self.parts, self.page
                )
            ]
        found: list[Pairs] = self.kept["row_groups"]
        return found

    def stub(self, folds: bool) -> Stub:
        """The heading above the names of the rows."""
        names = [(name, self.records.label(name)) for name in self.nested]
        steps = [
            s for s in self.steps
            if s.variables and (s.by_value or self._has_list(s))
            and (id(s) in self.table.has_rows or not self.table.has_rows)
        ]  # fmt: skip
        if folds or self.is_forest:
            every = [self.page + pairs for pairs in self._row_groups() or [()]]
            here = next(x for x in every if not self.is_out(x))
            only = self._rows(here)[0].label
            if VARIABLES in self.table.asked.columns and self.table.same:
                return Stub(tuple(names))  # it is the statistic, below the headings
            if steps and self._has_list(steps[0]):  # only its statistic has a name
                p = steps[0].stats[0]
                only = joined_name(steps[0].name(self.records), p, level_of(p))
            return Stub((("", only), *names), folds=True)
        headed = self.headed and not (self.for_test and not self.table.has_rows)
        if len(steps) == 1 and not headed:
            if VARIABLES not in self.table.asked.columns:
                own = steps[0]
                names += [("", own.called(self.records, x)) for x in own.variables]
        return Stub(tuple(names))

    def _has_list(self, step: RowStep) -> bool:
        """Do the rows show the statistics, and not the name of the variable?"""
        return not self.table.across and (len(step.stats) > 1 or step.stats[0].listed)

    def nothing(self) -> list[Line]:
        """One line that says so, if this page has no records for the part at all."""
        empty = self.steps and not self._has_records(self.page)
        return [Line("No data", kind=NOTHING)] if empty and not self.is_out(
            self.page) else []  # fmt: skip

    def _has_records(self, scope: Pairs) -> bool:
        return any(len(body.chosen(scope, None).at) for body in self.bodies)

    def lines(self, folds: bool) -> list[Line]:
        if not self.nested:
            return self._subgroups(self.page)
        out: list[Line] = []
        at: list[Line] = []
        before: Pairs = ()
        given = all(step.given for step in self.steps)
        for pairs in self._row_groups():
            if self.is_out(self.page + pairs):
                continue
            same = 0
            while same < len(pairs) and pairs[: same + 1] == before[: same + 1]:
                same += 1
            at, before = at[:same], pairs
            for k in range(same, len(pairs)):
                one = Line(pairs[k][1], self._sizes(pairs[: k + 1]), "block", "N",
                           at=pairs[k], section=True)  # fmt: skip
                (at[-1].below if at else out).append(one)
                at.append(one)
            rows = self._subgroups(self.page + pairs)
            if folds:
                at[-1].take(rows[0])
            elif (only := _nameless(rows)) and not at[-1].cells:
                at[-1].take(only)
            elif rows or not (given or self._has_records(self.page + pairs)):
                at[-1].below += rows  # a visit of nobody prints if levels= names it
            else:
                at[-1].kind = NO_ROWS  # a change does not exist at baseline
        return _without_empty(out)

    def _sizes(self, pairs: Pairs) -> dict[str, str]:
        """The N of a row group, if it is not that of the column."""
        if not self.table.is_subject(pairs[-1][0]):
            return {}
        return self.sizes(pairs)

    def sizes(self, pairs: Pairs) -> dict[str, str]:
        """N of the rows below a heading, in the first column of each treatment."""
        table = self.table
        if table.asked.finished:
            return {}
        out: dict[str, str] = {}
        seen: set[Pairs] = set()
        for leaf, column in zip(self.leaves, self.board.columns, strict=True):
            own = table.subjects_only(leaf.splits)
            if own not in seen:
                seen.add(own)
                out[column.key] = size(table.size(self.page + pairs + own))
        return out

    def _subgroups(self, scope: Pairs) -> list[Line]:
        names = self.table.asked.subgroups
        if not names:
            return self._rows(scope)
        out = [Line(EVERYBODY, kind="block", below=self._rows(scope),
                    who=self._members(scope))]  # fmt: skip
        for name in names:
            group = Line(self.records.label(name), kind="heading")
            for pairs in self.table.combinations(
                [name], "subgroups=", self.parts, scope
            ):
                if self.is_out(scope + pairs):
                    continue
                rows = self._rows(scope + pairs)
                sizes = self._sizes((*scope[len(self.page) :], *pairs))
                group.below.append(
                    Line(pairs[0][1], sizes, "block", "N", at=pairs[0], below=rows,
                         who=self._members(scope + pairs))
                )  # fmt: skip
            for one in self.table.beside:
                one.subgroup(self, scope, name, group)
            out.append(group)
        if self.is_forest:
            for line in [out[0], *(x for group in out[1:] for x in group.below)]:
                (only,), line.below = line.below, []
                line.take(only)
        return out

    def _members(self, scope: Pairs) -> Mask:
        """The subjects that N counts here, in all columns."""
        return self.table.first.group((), SINGLE, self.table.who(scope)).members

    def _rows(self, scope: Pairs) -> list[Line]:
        """The rows of all parts in one section."""
        key = "rows", scope
        if key not in self.kept:
            bodies = [b for b in self.bodies if not self.is_other(b.part, scope)]
            made = (x for body in bodies for x in body.made(scope))
            self.kept[key] = _in_blocks(made, self.table.sets_apart)
        found: list[Line] = self.kept[key]
        return found

    def made(self, scope: Pairs) -> list[tuple[Call, list[Line]]]:
        """The rows of each step with the records of this body."""
        self.section = ", ".join(
            f"{name} = {label}" for name, label in scope[len(self.page) :]
        )
        made: list[tuple[RowStep, list[Line]]] = []
        for step, prints in self._in_order(scope):
            self.table.at[:] = [(self.part, step)]
            lines = step.lines(self, scope) if prints else []
            self.table.at.clear()
            before, last = next((x for x in made[::-1] if x[1]), (step, []))
            if step.goes_on(before) and _same_heading(last[-1:], lines[:1]):
                last[-1].below += lines.pop(0).below
            made.append((step, lines))
            if lines:
                self.table.has_rows.add(id(step))
        for one in self.table.beside:
            one.rows(self, scope, made)
        return [(c, x) for c, (_, x) in zip(self.part.calls, made, strict=True)]

    def _in_order(self, scope: Pairs) -> Iterator[tuple[RowStep, bool]]:
        """The steps of this row group, and whether each of them prints.

        Only the steps of one call change their places, so ``part.calls`` stays true.
        """
        for _, group in groupby(self.part.steps, key=lambda s: id(s.together or s)):
            steps = [*group]
            here = [s for s in steps if not _leaves_out(self.part, s, scope)]
            if here and here[0].together:
                self.table.at[:] = [(self.part, here[0])]
                here = [*here[0].in_order(here, self, scope)]
            yield from ((step, True) for step in here)
            yield from ((s, False) for s in steps if not any(s is x for x in here))

    # ---- help for the steps

    def look_of(
        self, step: RowStep, names: Collection[str], scope: Pairs, p: Pattern,
        path: Pairs = (),
    ) -> Look:  # fmt: skip
        """The decimals of a cell: ``.precision(rows=)`` can name all that it says.

        ``names``: what the row can be called. ``path``: the values of ``rows`` that it
        stands for, the last one is its own.
        """
        if not self.table.by_row:
            return self.table.look
        level, own = level_of(p), self.table.label
        page = [": ".join(filter(None, (own(k), value))) for k, value in self.page]
        inside = [(own(k), value) for k, value in scope[len(self.page) :]]
        chain = [
            {*page, ", ".join(page)},
            {*filter(None, (self.part.heading, self.heading))},
            *({value, f"{name} > {value}"} for name, value in inside),
            {EVERYBODY, *self._names_above(step)},
            *({value} for _, value in path[:-1]),
            {*names, *(joined_name(one, p, level) for one in names)},
            {p.label(level)},
        ]
        shown = [slot.base for slot in p.slots]
        return self.table.look_of(chain, [*scope, *path], shown)

    def _names_above(self, step: RowStep) -> list[str]:
        """The headings of a step, and the row that stands in place of one."""
        above = step.label if len(step.variables) == 1 else None
        names = [step.name(self.records), self.table.above.get(id(step)), above]
        return [name for name in names if name is not None]

    def where_in_words(
        self, scope: Pairs, where: Mapping[str, Any] | None, *more: tuple[str, str]
    ) -> str:
        """The conditions of a cell: page, row group, column, filters and value."""
        names = self.records.label
        filters = in_words({**self.records.where, **self.records.also}, self.records)
        places = [f"{names(name)}: {value}" for name, value in scope]
        values = [f"{names(name)}: {value}" for name, value in more]
        return "; ".join(dict.fromkeys(
            [*places, *filters, *in_words(where, self.records), *values]))  # fmt: skip

    def is_absent(self, name: str, scope: Pairs) -> bool:
        """Was this never measured here, but in another row group?

        A change does not exist at baseline. A row group without any record is something
        else: its rows print, because the visit was planned.
        """
        known = self.records.codes(name)[0] >= 0
        here = self.chosen(scope, None).at
        return bool(
            len(here) and not known[here].any()
            and known[self.chosen(self.page, None).at].any()
        )  # fmt: skip

    def chosen(self, scope: Pairs, where: Mapping[str, Any] | None) -> Chosen:
        """The records of a page, a row group, and perhaps a column."""
        key = ("chosen", scope, id(where))
        if key not in self.kept:
            if not scope:
                found = self.records.all
                if where:
                    rows = self.records.meets(where, "where=")
                    steps = [(self.part, s) for s in self.part.steps
                             if s.where is where or s.among is where]  # fmt: skip
                    for name, text in self.records.notes_of_empty(where, rows):
                        self.table.note_about(name, text, steps)
                    for name in where:
                        if name in self.records.ranks:
                            lost = self.records.without_limit(name, where[name])
                            found = found.without(lost)
                        found = found.and_(name, self.records.meets(
                            {name: where[name]}, "where="))  # fmt: skip
            else:
                found = self.chosen(scope[:-1], where)
                one = self.table.cut(self.records, *scope[-1])
                found = found.with_class(one.name).and_(one.name, one.rows)
            self.kept[key] = found
        out: Chosen = self.kept[key]
        return out

    def with_statistics(
        self, line: Line, patterns: Sequence[Pattern], cell: Callable[..., str],
        ways: Callable[[Pattern], str], why: Callable[[Leaf], Behind] | None = None,
        source: Callable[[Sequence[Pattern]], Any] = lambda _: None,
        group: str | None = None,
    ) -> Line:  # fmt: skip
        """Fill the cells of a row, or of one row for each statistic below it.

        ``source``: what a comparison needs of a row with these statistics.
        ``group``: the heading of these columns, if models stand beside each other.
        """
        columns = [c.key for c in self.board.columns]

        def fill(row: Line, key: str, p: Pattern, leaf: Leaf) -> None:
            start = len(self.board.numbers)
            row.cells[key] = cell(p, leaf)
            row.numbers[key] = start, len(self.board.numbers)
            row.look = self.board.look
            if why is not None and row.cells[key]:
                row.why[key] = partial(why, leaf)

        if self.table.across:
            by_name = {p.label(level_of(p)): p for p in patterns}
            of = next((p for p in patterns if p.has(("percent",))), patterns[0])
            for key, leaf in zip(columns, self.leaves, strict=True):
                p = of if leaf.is_whole else by_name.get(str(leaf.statistic))
                if p is not None and leaf.group == group:
                    fill(line, key, p, leaf)
            line.line, line.source = ways(patterns[0]), source(patterns)
            return line
        for p in patterns:
            row = line
            if len(patterns) > 1 or p.listed:
                row = Line(p.label(level_of(p)))
                (line.below[-1].below if p.below and line.below else line.below).append(
                    row
                )
            row.line, row.source = ways(p), source([p])
            for key, leaf in zip(columns, self.leaves, strict=True):
                fill(row, key, p, leaf)
        return line
