"""``ts.table`` and ``SubjectData.table``: a table as a chain of steps.

``table()`` says what stands where, each ``add_`` step adds rows, and all other steps
change the look. Every step returns a new table. Names are checked at once, and the
numbers are calculated at the first output.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import replace
from functools import wraps
from inspect import Parameter, signature
from typing import TYPE_CHECKING, Any, NoReturn, ParamSpec, TypeVar

import narwhals.stable.v2 as nw
import numpy as np
from narwhals.stable.v2.typing import IntoDataFrame
from tabreport import Report
from tabreport._build import decimal_mark, theme_decimals, theme_of
from tabreport._build import stat_labels as said_stats
from tabreport._look import LookSteps
from tabreport._theme import Step as Said
from tabreport._words import ABOVE_ROWS, CALLED, as_layout
from tabreport._words import Layout as Form

from . import _add_all, _add_numbers, _add_rate
from ._add_comparison import read_comparison
from ._add_count import Count, Together
from ._add_missing import Missing
from ._add_summary import Summary, fits_dates
from ._add_survival import read_survival
from ._arrange import (
    ACROSS,
    BASES,
    KNOWN,
    RECORD,
    STATISTICS,
    VARIABLES,
    WHOLE,
    WORDS,
    Arranged,
    Asked,
    Call,
    ColumnStep,
    Page,
    Part,
    RowStep,
)
from ._board import NUMBER_COLUMNS, Board
from ._cells import Records, counts_empty, lets_empty
from ._comma import Say, as_it_is, in_words
from ._common_stats import (
    SUMMARY,
    Common,
    check_counted,
    check_summarized,
    for_variables,
    read_common,
)
from ._data import Data, Found, as_list, native_frame, text_of
from ._errors import (
    InputError,
    NoStepError,
    bare,
    nearest,
    need_dictionary,
    warn,
    warn_once,
    with_labels,
)
from ._explain import Explanation, explain, with_rows
from ._groups import People, many
from ._missing import (
    Codes,
    check_codes,
    check_found,
    check_not_of_subjects,
    without_codes,
)
from ._models_beside import read_models
from ._order import check_top, least_of
from ._own_words import EACH, Own, check_filter, rules_of
from ._package_words import (
    DENOMINATORS,
    SORT_RULES,
    Denominator,
    SortRule,
    Word,
    chosen_one,
    each_row_or_id,
    rule_instead,
)
from ._patterns import (
    by_variable,
    each_name,
    fitting,
    is_pattern,
    nothing,
)
from ._precision import Look, Step, check_fits, of_theme
from ._print import is_precision
from ._rows_words import (
    check_has_rows,
    check_label,
    check_no_label,
    check_no_variable,
    check_not_itself,
    check_one_label,
    check_one_whole,
    each_row,
    read_rows,
    risk_of_step,
    row_above,
    written,
)
from ._several import check_inside, check_separate, no_nested_list
from ._stat_labels import with_names
from ._to_report import told
from ._weight import repeated
from ._words import (
    CUMULATIVE,
    DECIMAL_NAMES,
    Pattern,
    by_keyword,
    is_statistic,
    read_cells,
)
from ._yes_rows import check_yes, is_list, rows_of_list

if TYPE_CHECKING:
    from ._subject_data import SubjectData

P = ParamSpec("P")
R = TypeVar("R")
Names = str | Sequence[str] | None
Rules = Mapping[str, Any] | None
Event = str | Mapping[str, Any] | Sequence[str | Mapping[str, Any]] | None

_SAME = {
    "at": "times", "heading": "label", "sections": "row_groups",
    "section": "row_groups", "to": "reference", "control": "reference",
    "correct_for": "p_adjust", "adjust": "p_adjust", "most": "top",
}  # fmt: skip
"""Another word for one that the step has, with the same value."""
_OTHER_WORDS = {
    "by": "columns= says where the treatment stands: columns={0}. by= belongs to "
    "ts.subject_data() and to figures, and says who is compared.",
    "rows": "rows of subjects with a condition come from .add_count(rows={0}). For "
    "statistics of some records write where= and label=.",
    "label": "the text of a variable stands in table(), for example "
    'labels={{"age": {0}}}.',
    "filter": "write where={0}.",
    "query": 'write where={{"sex": "F"}}.',
    "page_by": "write pages={0}.",
    "statistics": "write stats={0}.",
    "statistic": "write stats={0}.",
    "stat": "write stats={0}.",
    "missing": 'the row "Missing" comes by itself if there are empty values. If a '
    'value stands for missing, write na_values={{"age": [999]}} in table().',
    "percent_of": 'write what 100 % is, for example denominator="row_total".',
    "population": "make one more ts.subject_data() for these subjects.",
    "count": 'for records write stats="events".',
    "confidence": 'the level stands in the word: stats="mean (90% ci)".',
    "separate": 'write estimates=["crude"] for one model for each predictor, or '
    'estimates=["crude", "adjusted"] for both results beside each other.',
    "nonnormal": "write the statistics of each variable: "
    'stats={{"age": "median [q1, q3]"}}.',
}
"""What people write who know another program, and what to write here."""

_BLOCKS = (
    'label="Text" in the step, or for a line above several steps '
    'ts.concat({"Text": table1, "Another text": table2})'
)
_OTHER_STEPS = {
    **CALLED,
    "add_part": _BLOCKS,
    "add_heading": _BLOCKS,
    "heading": _BLOCKS,
    "end_part": _BLOCKS,
    "section_labels": ".row_groups()",
    "level_labels": '.replace_text({"M": "Men"}), or levels= in table()',
    "texts": ".replace_text(), or .formats() for dates and a decimal comma",
    "footnote": ".add_footnote()",
    "footnotes": ".add_footnote()",
    "header": ".column_headers()",
    "spanner": ".column_headers()",
    "spanners": ".column_headers()",
    "tab_spanner": ".column_headers()",
    "add_p": '.add_comparison("p-value")',
    "add_overall": 'total="All subjects" in table()',
    "add_total": 'total="All subjects" in table()',
    "filter": "where= in table()",
    "style": ".cells()",
    "to_pandas": ".numbers, a data frame with a row for each number",
    "to_polars": ".numbers, a data frame with a row for each number",
    "to_frame": ".numbers, a data frame with a row for each number",
    "df": ".numbers, a data frame with a row for each number",
    "data": ".numbers, a data frame with a row for each number",
    "to_docx": '.save("table.docx")',
    "to_excel": '.save("table.xlsx")',
    "to_rtf": '.save("table.rtf")',
    "to_pdf": '.save("table.pdf")',
}


def known_words(function: Callable[P, R]) -> Callable[P, R]:
    """A wrong word before ``=`` stops, and names the right one."""
    all_ = signature(function).parameters
    names = [
        name for name, one in all_.items()
        if name != "self" and one.kind is not one.VAR_POSITIONAL
    ]  # fmt: skip
    places = [n for n, one in all_.items() if one.kind is one.POSITIONAL_OR_KEYWORD]
    needed = [name for name in places if all_[name].default is Parameter.empty]
    many = any(one.kind is one.VAR_POSITIONAL for one in all_.values())
    free = any(one.kind is one.VAR_KEYWORD for one in all_.values())
    call = "table" if function.__name__ in ("table", "_table") else function.__name__

    @wraps(function)
    def checked(*args: P.args, **words: P.kwargs) -> R:
        for word, value in words.items():
            if word in names or free:
                continue
            if word == "na_values" and call == "listing":
                hint = (
                    "a listing prints the records as they are. Make these cells "
                    "empty in your data first."
                )
            elif _SAME.get(word) in names:
                hint = f"the word here is {_SAME[word]}={written(value)}."
            elif call == "listing" and word in ("sort", "order", "sort_by", "order_by"):
                hint = (
                    "the lines keep the order of your data. Sort the data first: "
                    f".sort_values({written(value)}) in pandas, "
                    f".sort({written(value)}) in Polars."
                )
            elif word in _OTHER_WORDS:
                hint = _OTHER_WORDS[word].format(written(value))
            elif place := _place(function, word):
                hint = f"write it in {place}: {word}={written(value)}."
            elif callable(getattr(Table, word, None)):
                hint = f"it is a step of its own: .{word}({written(value)})."
            else:
                hint = nearest(word, names, "Its parameters are")
            raise InputError(f"{call}() has no {word}=: {hint}")
        if len(args) > len(places) and not many:
            value = args[len(places)]
            if call == "row_labels" and isinstance(value, str):
                raise InputError(f"row_labels(): {ABOVE_ROWS}.")
            said = repr(value) if isinstance(value, _SHORT) else type(value).__name__
            raise InputError(
                f"{call}(): write the name of the parameter in front of "
                f"{said}. The parameters are "
                f"{', '.join(f'{name}=' for name in names if name not in places)}."
            )
        for name in needed[len(args) :]:
            if name not in words:
                raise InputError(f"{call}(): {_FIRST[name]}")
        heard = {*args[0]._heard} if args and isinstance(args[0], Table) else set()
        with warn_once(heard):
            out = function(*args, **words)
        if isinstance(out, Table):
            out._heard = out._heard | heard
        return out

    return checked


_SHORT = (str, int, float, list, tuple, Mapping)
"""Values that a message can show."""
_FIRST = {
    "kind": 'say first which model, for example .add_model("linear", value="change", '
    'predictors=["age"]).',
    "data": "give first the data frame with your numbers, for example "
    '.add_numbers(data, rows="label", stats="{mean:.1f}").',
}
"""What a step cannot do without."""


def _place(function: Callable[..., Any], word: str) -> str | None:
    """Where a word belongs that another call has: the table, or a step of it."""
    if function.__qualname__.startswith("Table.add_"):
        return "table()" if word in signature(table).parameters else None
    steps = (Table.add_count, Table.add_summary)
    if function.__name__ != "table":
        return None
    has = (step.__name__ for step in steps if word in signature(step).parameters)
    return next((f"{name}()" for name in has), None)


def _tuple(value: Any, word: str) -> tuple[str, ...]:
    """A name, or a list of names."""
    if value is None:
        return ()
    names: Any = [value] if isinstance(value, str | Word) else value
    if isinstance(names, Mapping) or not isinstance(names, Sequence):
        raise InputError(
            f"{word}: write the name of a variable or a list of names, not {value!r}."
        )
    if twice := [x for i, x in enumerate(names) if x in names[:i]]:
        raise InputError(f"{word}: {twice[0]!r} is listed twice.")
    return tuple(names)


def _columns(said: Any, known: Callable[[str], bool]) -> tuple[str, ...]:
    """``columns=``. Statistics and variables have words of their own."""
    names = _tuple(said, "columns=")
    for name in names:
        word = IN_COLUMNS.get(name.lower()) if isinstance(name, str) else None
        if word and not known(name):
            raise InputError(
                f"columns=: {name!r} is not in your data. For a column for each "
                f"{name.lower().removesuffix('s')} write {word}=True."
            )
    return names


IN_COLUMNS = {
    **dict.fromkeys(("statistics", "stats"), "stats_in_columns"),
    "variables": "variables_in_columns",
}
Layout = Form | Mapping[str, Form]
"""``layout=``: for the whole left side, or for some of the row groups."""


def _in_columns(words: Mapping[str, Any]) -> tuple[str, ...]:
    """What stands beside each other below the variables of ``columns=``."""
    both = {"variables_in_columns": VARIABLES, "stats_in_columns": STATISTICS}
    for word in both:
        if not isinstance(words[word], bool):
            raise InputError(f"{word}=: write True or False, not {words[word]!r}.")
    return tuple(one for word, one in both.items() if words[word])


class Table(LookSteps):
    """A table with its steps: see `ts.table`."""

    _asked: Asked
    _parts: tuple[Part, ...]
    """The first one has the records of the table. The last one takes the next step."""
    _place: int
    """Steps with another number stand below another line."""
    _is_concat: bool
    """Is it made by ``ts.concat()``? Then no rows can follow."""
    _common: tuple[Common, ...]
    """``count_stats=`` and ``summary_stats=``. Blocks of ``ts.concat()`` have their
    own."""
    _used: frozenset[tuple[Common, str]]
    """Which of these words a step has used."""
    _whole: Word | str
    """What 100 % is: a rule, or the name of a variable."""
    _look: Look
    _by_row: tuple[tuple[Any, tuple[Step, ...]], ...]
    """``.precision(rows=)``: which rows, and what is different there."""
    _shown: tuple[tuple[str, tuple[Any, ...], dict[str, Any]], ...]
    """The steps for `tabreport`, as they were written."""
    _denominator: tuple[str | None] | None
    """``.add_denominator()``, and its label."""
    _beside: tuple[ColumnStep, ...]
    """The columns of ``.add_comparison()`` and ``.add_missing()``. They hold for all
    rows."""
    _pages: list[Page] | None
    _other_mark: str | None
    """The decimal mark that a report asks for, instead of that of the steps."""
    _other_stats: Mapping[str, Any] | None
    _other_decimals: Sequence[Mapping[str, Any]] | None
    """The same for ``.stat_labels()``."""
    _layout: Any
    """``layout=``."""
    _chosen_by: tuple[str, ...]
    """The variables of ``where=`` in ``ts.subject_data()``."""
    _codes: tuple[Codes | None, Codes | None]
    """``na_values=`` of the subject data and of the table."""
    _heard: set[str]
    """The warnings of the steps. They come once."""

    @classmethod
    def _of(
        cls, people: People | None, data: Data | None, asked: Asked, whole: Any,
        words: dict[str, Any], row_groups: tuple[str, ...], where: Rules,
        per_subject: Rules,
    ) -> Table:  # fmt: skip
        """``people=None``: the table waits for the frame of ``add_numbers()``."""
        out = object.__new__(cls)
        out._data, out._words, out._parts = data, words, ()
        out._where, out._per_subject = where, per_subject
        out._asked, out._whole = asked, WHOLE if whole is None else whole
        out._look = Look()
        out._shown, out._pages, out._by_row = (), None, ()
        out._other_mark, out._other_stats, out._layout = None, None, "compact"
        out._other_decimals = None
        out._beside, out._heard, out._plot_theme = (), set(), None
        out._denominator = None
        out._place, out._is_concat = 0, False
        out._common, out._used = (Common(),), frozenset()
        out._chosen_by, out._codes = (), (None, None)
        if people is not None:
            out._people = people
            records = Records(
                people, data, where=where, per_subject=per_subject, **words
            )
            out._parts = (Part(None, records, row_groups, own=Own()),)
            out._check()
        return out

    _people: People
    _data: Data | None
    _words: dict[str, Any]
    _where: Rules
    _per_subject: Rules
    _plot_theme: Any
    """``.plot_theme()`` of the study, for the forest figure of this table."""
    _study_theme: Any = None
    """``.theme()`` of the study. It lies below all steps of the table."""

    def _with(self, **changes: Any) -> Table:
        out = object.__new__(type(self))
        out.__dict__.update({**self.__dict__, "_pages": None, **changes})
        return out

    # ---- checks

    def _check(self) -> None:
        """All names of ``table()`` must exist, and stand in one place only."""
        asked, first = self._asked, self._parts[0]
        places = {
            "pages=": asked.pages, "row_groups=": first.row_groups,
            "subgroups=": asked.subgroups, "columns=": asked.columns,
        }  # fmt: skip
        seen: dict[str, str] = {}
        for word, names in places.items():
            for name in names:
                if name in WORDS and word == "columns=":
                    continue
                if name in seen:
                    raise InputError(
                        f"{word} {name} stands in {seen[name]} already. A variable can "
                        "split the table in one place only."
                    )
                seen[name] = word
                self._need(first.records, name, word)
        records = first.records
        for name in asked.subgroups:
            if not records.of_subject(name):
                raise InputError(
                    f"subgroups=: {name} is no variable of the subject data. A "
                    "subgroup is a part of the subjects, such as the women. For a "
                    "visit or a test write row_groups=."
                )
        for name in [*asked.columns, *asked.pages]:
            if name not in WORDS:
                records.cuts(name, "columns=")
        for name, word in seen.items():
            self._check_repeat(records, name, word)
        if self._whole not in BASES:
            self._check_base(records, self._whole, None)

    def _check_repeat(self, records: Records, name: str, word: str) -> None:
        """A treatment that only the records have cannot split N."""
        for by in records.people.by:
            if records.repeats(name, by):
                raise InputError(
                    f"{word} {name} holds the same groups as {by} of the subject data, "
                    f"but N of {name} is not known, because a subject without a record "
                    f"has none. 100 % would be all subjects. Write {word}{by!r} or "
                    f"leave out {name}."
                )

    def _need(self, records: Records, name: Any, word: str) -> str:
        if records.own and isinstance(name, str) and not records.has(name):
            near = any(bare(one) == bare(name) for one in records.table.names)
            if self._people.id is not None and self._is_study and not near:
                raise InputError(
                    f"{word}: {name} is no variable of the subject data. If it stands "
                    "in another data frame, such as the adverse events, give it to the "
                    "table: .table(events)."
                )
        return records.need(name, word)

    _is_study = True
    """Do the subjects come from ``ts.subject_data``?"""

    def _check_base(
        self, records: Records, of: Word | str, variables: Sequence[str] | None,
        where: Rules = None,
    ) -> Word | str:  # fmt: skip
        """``variables``: those of a row step, or None for the whole table.

        ``where``: the condition of the row, if it counts no variable.
        """
        if isinstance(of, Word):
            if of == KNOWN and not variables:
                if not where:
                    raise InputError(
                        f"denominator={KNOWN} needs a variable or a condition in "
                        "add_count(). Whose value is it?"
                    )
                _check_known_rules(records, where)
            if of == KNOWN and variables:
                _check_known(records, variables[-1])
            return of
        if not records.has(of):
            if rule := rule_instead(of, DENOMINATORS, "denominator"):
                raise InputError(
                    f"denominator_by=: there is no variable {of!r}. {rule}"
                )
            records.need(of, "denominator_by=")
        asked = self._asked
        places = (*asked.pages, *asked.subgroups, *asked.columns, *(variables or ()))
        if variables is None:
            return of
        places += self._part.row_groups
        if of not in places:
            row = (
                variables[-1]
                if variables and not records.of_subject(variables[-1])
                else ""
            )
            split_by = ", ".join(x for x in places if x not in WORDS and x != row)
            raise InputError(
                f"denominator_by=: {of} does not split these rows, so it says nothing "
                "about a cell. "
                + (f"Variables that do: {split_by}." if split_by else "Leave it out.")
            )
        if records.ranks.get(of) is not None and of not in variables:
            raise InputError(
                f"denominator_by=: per_subject= chooses the {of} of a subject in each "
                f"row again, so it gives no 100 %. Write denominator={WHOLE} or "
                f"denominator={RECORD}."
            )
        return of

    def _check_no_row(
        self, of: Word | str, names: Sequence[str], cells: Sequence[Pattern],
        where: Rules,
    ) -> None:  # fmt: skip
        """``add_count("race", denominator_by="race")`` prints 100 % everywhere."""
        if of in BASES or not names or of != names[-1] or where:
            return
        records = self._part.records
        split = [name for name in self._asked.columns if name not in WORDS]
        if not all(map(records.of_subject, split)):
            return  # a shift: the grade after it, for the same grade before
        if records.of_subject(of) and not records.own:
            return  # the women with an event, of all women
        if any(p.has(["percent"]) for p in cells):
            by = records.people.by
            if len(split) > 1 or (by and {*split} - {*by}):
                columns = f"variable{'s' * (len(split) > 1)} {' and '.join(split)}"
                raise InputError(
                    f"denominator_by=: {of} and the {columns} all come from "
                    "the subject data, so each cell would be its own 100 %. For a "
                    "shift table, where 100 % is the row, write "
                    f"denominator={ACROSS}."
                )
            raise InputError(
                f"denominator_by=: {of} is the row itself, so each cell would be "
                f"100 %. For the total of the row write denominator={ACROSS}. "
                "For N leave denominator_by= out."
            )

    def _variables(
        self, names: Sequence[Any], step: str, exact: bool = False
    ) -> tuple[str, ...]:
        """``exact``: a star is a letter, because patterns have no meaning here."""
        records = self._part.records
        if len(names) == 1 and isinstance(names[0], list | tuple):
            names = names[0]
        no_nested_list(names, step)
        if not exact:
            names = each_name(names, records.names, f"{step}()")
        out = tuple(self._need(records, name, f"{step}()") for name in names)
        if len({*out}) < len(out):
            raise InputError(f"{step}(): {out[0]} is listed twice.")
        return out

    @property
    def _part(self) -> Part:
        return self._parts[-1]

    def _add(self, step: RowStep, call: Call | None = None) -> Table:
        """``call``: what the user wrote, if it makes several steps or a heading."""
        part = self._part.with_step(step, call or Call())
        self._asked.check_columns([*(s for p in self._parts for s in p.steps), step])
        return self._with(_parts=(*self._parts[:-1], part))

    # ---- the words of a step

    def _within(
        self, step: str, own: Own, label: Any = None, where: Rules = None
    ) -> tuple[Table, bool]:
        """The table whose last part has the records of this step.

        Also: does its label stand above its row groups, or beside an N of its own?
        ``where``: what the user wrote, for the question if a filter was forgotten.
        """
        if self._is_concat:
            raise InputError(
                f"{step}(): no rows can follow ts.concat(). Write them as a block: "
                f'ts.concat({{..., "Another text": table.{step}(...)}}).'
            )
        check_label(label, step)
        above = isinstance(label, str) and bool(own.id or own.row_groups)
        place = self._place + above
        part = replace(
            self._part_of(step, own, where), place=place,
            heading=label if above else None,
        )  # fmt: skip
        last, table = self._parts[-1], self._with(_place=place + above)
        if not (part.stands_with(last) and last.records is part.records):
            table = table._with(_parts=(*self._parts, part))
        return table, above

    def _chooses_first(self, own: Own) -> bool:
        """Must ``where=`` act before the step looks at the records?

        So it is if something else is chosen from them: the events of ``id=``, the
        values of ``row_groups=``, or the one value of ``per_subject=``.
        """
        rules = {**(self._per_subject or {}), **(own.per_subject or {})}
        picks = any(rules[name] != EACH for name in own.where or () if name in rules)
        return bool(own.id or own.row_groups or picks)

    def _part_of(self, step: str, own: Own, where: Rules) -> Part:
        """The records and the row groups of a step, still without rows."""
        source, people = self._data, self._people
        if isinstance(own.data, Data):
            records: Records = _add_numbers.Places(people, own.data, **self._words)
        else:
            if own.data is not None:
                source = without_codes(Data(own.data), *self._codes)
                check_filter(step, source, where, self._where)
            known = (p.records for p in self._parts if p.own.has_records_of(own))
            records = next(known, None) or self._records_of(step, own, source)
        first = self._parts[0].row_groups
        said = own.row_groups
        inside = first if said is None else _tuple(said, "row_groups=")
        self._check_places(step, records, inside, own.row_groups is None)
        return Part(None, records, inside, own_unit=own.id is not None, own=own)

    def _records_of(self, step: str, own: Own, source: Data | None) -> Records:
        rules = None if own.data is not None else self._where
        if own.id is not None:
            return self._events(step, source, own, rules)
        return Records(
            self._people, source, where=dict(rules or {}), also=own.where,
            per_subject=rules_of(self._per_subject, own, source), **self._words,
        )  # fmt: skip

    def _check_places(
        self, step: str, records: Records, inside: Sequence[str], of_table: bool
    ) -> None:
        """The records of a step must say in which row group and column they stand."""
        for name in inside:
            if of_table and not records.has(name):
                raise InputError(
                    f"{step}(): the table has row groups of {name}, and the data of "
                    "this step have no such variable. Write row_groups=[] for a step "
                    "without them."
                )
            records.need(name, "row_groups=")
        for word, places in (("pages=", self._asked.pages),
                             ("columns=", self._asked.columns)):  # fmt: skip
            for name in places:
                if name not in WORDS and not records.has(name):
                    raise InputError(
                        f"{word} the data of {step}() have no variable {name}, so "
                        "nobody knows where its rows belong. Add the variable, or make "
                        "a table of its own."
                    )

    # ---- rows

    @known_words
    def add_count(
        self,
        *variables: str | Sequence[str],
        inside: Names = None,
        rows: str | Sequence[str] | Mapping[str, Mapping[str, Any]] | None = None,
        yes: Any = None,
        label: str | bool | None = None,
        stats: Any = None,
        where: Rules = None,
        denominator: Denominator | None = None,
        denominator_by: str | None = None,
        at_risk: Mapping[str, Any] | None = None,
        at_least: Any = None,
        top: int | None = None,
        sort: SortRule | None = None,
        sort_by: str | None = None,
        data: IntoDataFrame | None = None,
        per_subject: Rules = None,
        row_groups: Names = None,
        id: str | None = None,
        count_rows: bool = False,
    ) -> Table:
        """Add the number of subjects: one row, or one row for each value of a variable.

        Without a variable, ``add_count(rows="Any adverse event")`` counts the unique
        subjects (``id=``) in the data of the step: each subject with at least one
        record that meets ``where``, and each of them once.

        Args:
            *variables: Variables to count, for example ``"SEX", "RACE"``. They stand
                below each other. A star stands for any letters: ``"*FL"`` is every
                variable that ends with FL. Without a variable, one row counts all
                subjects with a record that meets ``where``.
            inside: The variable in which this one stands: ``add_count("AEDECOD",
                inside="AEBODSYS")`` prints the terms within their class. A list has
                the outermost one first. A class where nobody has a term has no row
                below it, unless ``levels=`` names the empty value too, for example
                ``"Not coded": None``.
            rows: Counted rows that you write: a text for one row, ``"Any adverse
                event"``, or a dictionary for several with their conditions,
                ``{"Any event": {}, "Related": {"AEREL": "Y"}}``. The text is only what
                prints, and nothing checks it. A list names yes/no variables,
                ``["DTHFL", "EFFFL"]``: one row for each, with its text from
                ``labels=``. With a variable, one such row stands above the values, and
                with ``inside=`` above the classes. ``at_least``, ``top`` and ``sort``
                never change it, and without a variable they choose and sort the rows
                with a condition.
            yes: The value that counts, for a list in ``rows``. Without it, yes is
                ``Y``, ``1`` or ``True``, and any other value beside ``N``, ``0`` or
                ``False`` stops. A missing value is not yes, and a note says how many
                there are.
            label: The line without numbers above the rows of this step, ``"Maximum
                severity"``. It replaces the name of the variable. ``False`` prints
                none, and so does ``inside=`` without a label. For many variables write
                ``labels=`` in the table.
            stats: What stands in the cells: ``"n (%)"``, ``"n"``, ``"events"`` for the
                number of records, or ``"% (90% exact ci)"``. A list prints one row for
                each of them. Without it: ``count_stats=`` of the table, or ``"n (%)"``.
            where: Counts only these records in this step, ``{"AESER": "Y"}``. N stays,
                and another ``denominator`` counts only them too. The conditions of
                ``rows`` come on top. If ``denominator_by`` names the variable of the
                rows itself, all subjects with this value are 100 %, and ``where``
                chooses who of them is counted.
            denominator: What 100 % is, if it differs from that of the table:
                ``"column_n"``, ``"with_value"``, ``"with_record"`` or ``"row_total"``.
            denominator_by: A variable in its place: 100 % is the subjects with the same
                value of it.
            at_risk: Who can have the event at all, ``{"SEX": "M"}``: only these
                subjects are counted, and they are 100 %. For some rows only, write the
                text of the row: ``{"Prostate cancer": {"SEX": "M"}}``. It also holds
                for the rows below this one, such as its grades.
            at_least: Prints only rows that reach this limit in at least one treatment:
                ``"5%"``, ``10`` subjects, or a function. The percent is that of the
                cells, and with ``denominator="row_total"`` the percent of N.
            top: Prints only the most frequent values over all treatments, ``top=5``
                for five of them. Values as frequent as the last one print too. With
                ``inside=``: the most frequent ones within each class.
            sort: The order of the rows: ``"frequency"`` for the row with the most
                subjects first, over all treatments, or with the most events if the
                cells show only events.
                ``"events"`` for the row with the most events first, ``"alphabetical"``
                for A to Z. With ``inside=``, a variable with an order keeps it, such as
                a grade below each term: an order from ``levels``, ``per_subject`` or
                the data.
            sort_by: The name of one treatment, ``"Placebo"``, in place of ``sort``: the
                row with the most subjects in this treatment stands first.
            data: Other records for this step, such as the adverse events. They start
                without the filter of the table. Without it, the step uses the data and
                the filter of the table, also after a step with data of its own.
            per_subject: One value for each subject in this step, as in ``table()``. It
                replaces the rule of the table for this variable.
            row_groups: Variables with a name for each value inside this step. ``[]``
                for a step without the row groups of the table.
            id: What this step counts, if it is not the subjects: the variable with the
                number of the event, ``"AESEQ"``. The numbers may start again with 1
                for each subject. 100 % are the events that meet ``where``, and their
                number stands beside ``label``.
            count_rows: ``True`` in place of ``id``: this step counts each row of its
                data once, such as each event, and no subjects.

        Returns:
            A new table with these rows.

        Raises:
            InputError: A variable does not exist, or a subject would stand in several
                rows of an ordered variable, such as two grades. Or ``data`` have the
                variable of the filter of the table, and nobody says if it applies here.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "sex": ["F", "M", "F"]})
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table.add_count("sex")
            ──────────────────────
                    A         B
                   N=2       N=1
            sex   n (%)     n (%)
            ──────────────────────
            F    1 (50.0)  1 (100)
            M    1 (50.0)  0
            ──────────────────────
        """
        words = {
            "stats": stats, "where": where,
            "denominator": chosen_one(
                denominator, denominator_by, DENOMINATORS, "denominator"),
            "at_risk": at_risk, "at_least": at_least, "top": top,
            "sort": chosen_one(sort, sort_by, SORT_RULES, "sort"),
        }  # fmt: skip
        id = each_row_or_id(id, count_rows=count_rows)
        own = Own(data, id, where, row_groups, per_subject)
        return self._counted(
            "add_count", Table._count, own, variables, inside, rows, label, words, yes
        )

    def _counted(
        self, step: str, make: Callable[..., Count], own: Own, variables: Sequence[Any],
        inside: Names, rows: Any, label: Any, words: dict[str, Any], yes: Any = None,
    ) -> Table:  # fmt: skip
        """The rows of ``add_count()`` and ``add_rate()``.

        ``make``: gives one row step for a variable, a text and the words.
        """
        where = own.where
        if where is not None and not isinstance(where, Mapping):
            self._part.records.meets(where, "where=")  # stops, shows the dictionary
        if self._chooses_first(own):
            words = {**words, "where": None}
        else:
            own = replace(own, where=None)
        table, above = self._within(step, own, label, where)
        if risk := risk_of_step(table._part.records, words.get("at_risk")):
            words = {**words, "at_risk": None, "risk": risk}
        names = table._variables(variables, step)
        outer = table._variables([inside] if inside else [], step, exact=True)
        records = table._part.records
        own_stats = by_variable(words["stats"], names, step) if names else None
        if own_stats is not None and step == "add_count":
            each = {name: {**words, "stats": own_stats.get(name)} for name in names}
        else:
            each = dict.fromkeys(names, words)
        if any(x["stats"] is None for x in (each or {"": words}).values()):
            table = table._uses("count_stats")  # a rate has always some
        check_yes(rows, yes)
        if step == "add_count" and is_list(rows):
            asked = rows_of_list(records, rows, yes)
            words = {**words, "yes": {text: next(iter(x)) for text, x in asked.items()}}
        else:
            asked = read_rows(rows, step)
        if outer:
            check_inside(records, names, outer, table._part.row_groups, step)
        if not names:
            check_no_label(label, None, (), step)
            check_has_rows(label, asked, step)
            check_no_variable(records, rows, step)
            return table._add_rows(step, make, asked, None if above else label, words)
        if len(names) > 1:
            check_one_label(None if above else label, asked, names, words, step)
            check_separate(records, names, step)
            for name in names:
                said = label is not False
                table = table._add(make(table, (name,), None, said, each[name]))
            return table
        words, names = each[names[0]], (*outer, *names)
        text = row_above(records, asked, names, step)
        check_no_variable(records, rows, step)
        check_no_label(label, text, names, step)
        line = label if text is not None and not above and label else None
        if above or line:
            label = False
        said = True if label is None else label
        return table._add(make(table, names, text, said, words), Call(line))

    def _add_rows(
        self, step: str, make: Callable[..., Count], rows: dict[str, Any],
        label: str | None, words: dict[str, Any],
    ) -> Table:  # fmt: skip
        """The rows that the user writes, one below the other."""
        if not rows:
            more = ", ..." * (step == "add_rate")
            raise InputError(
                f'{step}(): name a variable to count, .{step}("sex"{more}), or write '
                f'the text of one row: .{step}(rows="Any adverse event"{more}).'
            )
        names = ("at_least", "top", "sort")
        chosen = any(words.get(name) is not None for name in names)
        if chosen and any(rows.values()):
            words = {**words, "together": Together(label)}
        made = [
            make(self, (), text, True, own) for text, own in each_row(rows, words, step)
        ]
        check_not_itself(
            self._part.records, rows, words["where"], made[0].denominator, step
        )
        call = Call(label, label is None and self._is_one(made))
        table = self
        for one in made:
            table = table._add(one, call)
        return table

    def _is_one(self, steps: Sequence[RowStep]) -> bool:
        """Does each step print one row, whatever the data hold?"""
        if STATISTICS in self._asked.columns:
            return True
        return all(len(s.stats) == 1 and not s.stats[0].listed for s in steps)

    def _count(
        self, names: tuple[str, ...], label: str | None, heading: str | bool,
        words: Mapping[str, Any],
    ) -> Count:  # fmt: skip
        """One row step of ``add_count()``. ``label``: the text of a row."""
        records, where = self._part.records, _with_own(words)
        at_least, top, sort = words["at_least"], words["top"], words["sort"]
        stats, said = words["stats"], words["denominator"]
        if stats is None:
            own = names[-1] if names else None
            stats = self._common[0].of("count_stats", own, records.names)
        at_risk = words.get("at_risk")
        together = words.get("together")
        _check_limit(names or together, at_least, sort, "add_count")
        _check_top(names or together, top)
        _check_labels(stats, names, "add_count")
        cells = read_cells(stats, "add_count(): stats=", "percent")
        for p in cells:
            check_counted(p, "add_count()")
        records.meets(words["where"], "where=")
        records.meets(words.get("own"), "rows=")
        for name in names:
            records.levels_of(name, "add_count()")
        if at_risk:
            self._check_risk(at_risk, names, label)
        if any(p.has(CUMULATIVE) for p in cells):
            hides = "at_least=" if at_least is not None else "top=" if top else ""
            self._check_cumulative(names, label, hides, at_risk, said)
        of = self._whole if said is None else said
        if not (of == KNOWN and not (names or where) and said is None):
            of = self._check_base(records, of, names, where)
        else:
            of = WHOLE
        check_one_whole(records, label, names, of, at_risk or {}, "add_count")
        self._check_no_row(of, names, cells, where)
        return Count(
            names, label, cells, where, of, dict(at_risk or {}), at_least, top, sort,
            heading=heading, among=_among(of, names, words["where"]),
            yes=words.get("yes", {}).get(label), together=together,
            counts_all=not words.get("own"), risk=words.get("risk"),
        )  # fmt: skip

    def _check_risk(
        self, at_risk: Mapping[str, Any], names: Sequence[str], label: str | None
    ) -> None:
        records = self._part.records
        need_dictionary(at_risk, "at_risk=", '{"Prostate cancer": {"sex": "M"}}')
        rows = [one.label for name in names for one in records.levels_of(name)]
        rows += [] if label is None else [label]
        for row in at_risk:
            if row not in rows:
                raise InputError(
                    f"at_risk=: no row has the text {row!r}. "
                    + nearest(row, rows, "The rows are")
                )

    def _check_cumulative(
        self, names: Sequence[str], label: str | None, hides: str, at_risk: Any,
        said: Word | str | None,
    ) -> None:  # fmt: skip
        """Rows add up only if all of them print and have the same 100 %."""
        if not names:
            raise InputError(
                "add_count(): a cumulative number adds up the rows of a variable, so "
                "name one."
            )
        if label is not None:
            raise InputError(
                f"add_count(): a cumulative number adds up the values of "
                f"{names[-1]}, and {label!r} is none. Write this row as a step of its "
                f"own: .add_count(rows={written(label)})."
            )
        if hides:
            raise InputError(
                f"add_count(): a cumulative number needs all rows, and {hides} leaves "
                "some out."
            )
        of = said or self._whole
        if at_risk or of == ACROSS or of == names[-1]:
            raise InputError(
                "add_count(): a cumulative number needs the same 100 % in all rows. "
                f"Leave at_risk= out, and write denominator={WHOLE} or {KNOWN}."
            )

    @known_words
    def add_summary(
        self,
        *variables: str | Sequence[str],
        stats: Any = None,
        where: Rules = None,
        label: str | bool | None = None,
        data: IntoDataFrame | None = None,
        per_subject: Rules = None,
        row_groups: Names = None,
        id: str | None = None,
        count_rows: bool = False,
    ) -> Table:
        """Add statistics of numeric variables.

        Args:
            *variables: Numeric variables, for example ``"AGE"``. Each gets its own
                rows. A star stands for any letters: ``"LB*"`` is every variable that
                starts with LB.
            stats: What to print, for example ``"mean (sd)"``. One statistic as text
                stands in the row of the name. A list gives each statistic a row of its
                own, below the name, also a list with one. A dictionary has your own
                labels, and may hold a function:
                ``{"CV (%)": cv}``. For other statistics of another variable, write
                another step, or a pattern for many: ``{"LB*": "median (q1, q3)"}``.
                Without it: ``summary_stats=`` of the table, or n; mean (SD); median;
                min, max.
            where: Uses only these records in these rows.
            label: The text in place of the name of the variable in this step,
                ``"Baseline"``. ``False`` prints none. For many variables write
                ``labels=`` in the table.
            data: Other records for this step, such as the adverse events. They start
                without the filter of the table. Without it, the step uses the data and
                the filter of the table, also after a step with data of its own.
            per_subject: One value for each subject in this step, as in ``table()``. It
                replaces the rule of the table for this variable.
            row_groups: Variables with a name for each value inside this step. ``[]``
                for a step without the row groups of the table.
            id: What this step counts, if it is not the subjects: the variable with the
                number of the event, ``"AESEQ"``. The numbers may start again with 1
                for each subject. 100 % are the events that meet ``where``, and their
                number stands beside ``label``,
                which is then always a line of its own.
            count_rows: ``True`` in place of ``id``: this step counts each row of its
                data once, such as each event, and no subjects.

        Returns:
            A new table with these rows.

        Raises:
            InputError: A variable is not numeric, or a subject has several values where
                one is needed.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "age": [61, 70, 58]})
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table.add_summary("age", stats=["n", "mean (sd)"])
            ─────────────────────────────────
                            A           B
            age            N=2         N=1
            ─────────────────────────────────
            n           2            1
            Mean (SD)  65.5 (6.36)  58.0 (NE)
            ─────────────────────────────────
            Abbreviation: NE, not estimable.
        """
        id = each_row_or_id(id, count_rows=count_rows)
        given = Own(data, id, where, row_groups, per_subject)
        if first := self._chooses_first(given):
            where = None
        own = given if first else replace(given, where=None)
        check_label(label, "add_summary")
        cols = {*self._asked.columns}
        alone = not id and _is_single(variables)
        usual = self._common[0].summary_stats if stats is None else stats
        if alone and stats is None and isinstance(usual, Mapping):
            (name,) = variables if isinstance(variables[0], str) else variables[0]
            every = self._part.records.names
            usual = self._common[0].of("summary_stats", name, every)
        text = _row_name(label, usual, cols) if alone else None
        line = None if text else label
        table, above = self._within("add_summary", own, line, given.where)
        names = table._variables(variables, "add_summary")
        if len(names) > 1 and not above:
            check_one_label(line, {}, names, {}, "add_summary")
        if not names:
            raise InputError(
                'add_summary(): name a numeric variable, .add_summary("age").'
            )
        records = table._part.records
        by_name = by_variable(stats, names, "add_summary")
        common = self._common[0].summary_stats if stats is None else None
        if VARIABLES in self._asked.columns and (
            by_name is not None or for_variables(common, records.names)
        ):
            raise InputError(
                "add_summary(): with variables_in_columns=True all variables have the "
                "same statistics, so a pattern in stats= says nothing."
            )
        each = dict.fromkeys(names, stats) if by_name is None else {
            name: by_name.get(name) for name in names
        }  # fmt: skip
        if None in [*each.values()]:
            table = table._uses("summary_stats")
        cells_of = {
            name: table._cells_of(name, own, names) for name, own in each.items()
        }
        if where is not None:
            records.meets(where, "where=")
        beside = bool({STATISTICS, VARIABLES} & cols)
        if label is False and beside:
            what = "column" if VARIABLES in cols else "row"
            raise InputError(
                f"add_summary(): {names[0]} has one {what} here, and label=False would "
                f"leave it without a name. Leave it out, or write another name, "
                'label="Text".'
            )
        heading = line if isinstance(line, str) and not above else None
        call = Call(heading if beside else None)
        said: str | bool = label is not False
        if label is False:  # also one statistic has a row with its name
            cells_of = {
                k: tuple(replace(p, listed=True) for p in x)
                for k, x in cells_of.items()
            }
        if heading and not beside:
            said = heading
        elif above and len(names) == 1:  # the line stands above the row groups
            cells = cells_of[names[0]]
            said = beside or not (len(cells) > 1 or cells[0].listed)
        if VARIABLES in cols:
            cells = cells_of[names[0]]
            one = len(cells) == 1
            return table._add(
                Summary(names, cells, where, True, text), replace(call, alone=one)
            )
        for name in names:
            step = Summary((name,), cells_of[name], where, said, text)
            one = not call.heading and table._is_one([step])
            table = table._add(step, replace(call, alone=one))
        return table

    def _cells_of(
        self, name: str, stats: Any, names: Sequence[str]
    ) -> tuple[Pattern, ...]:
        """What prints for a variable of ``add_summary()``."""
        records = self._part.records
        if stats is None:
            stats = self._common[0].of("summary_stats", name, records.names)
        _check_labels(stats, names, "add_summary")
        said = [*stats] if stats is SUMMARY else stats
        cells: tuple[Pattern, ...] = read_cells(said, "add_summary(): stats=")
        for p in cells:
            check_summarized(p, "add_summary()", name)
        records.floats(name, "add_summary()")
        if stats is not SUMMARY and records.origin(name).is_date(name):
            for p in cells:
                if not fits_dates(p):
                    raise InputError(
                        f"add_summary(): {p.text!r} does not fit {name}, a variable "
                        "of dates. Use n, missing, mean, median, q1, q3, min, max "
                        "and percentiles such as p10."
                    )
        return cells

    @known_words
    def add_all(
        self,
        *variables: str | Sequence[str],
        categorical: Names = None,
        continuous: Names = None,
        stats: Any = None,
    ) -> Table:
        """Add all variables of the subjects: count categories, summarize numbers.

        It is the same as ``add_count`` and ``add_summary`` for one variable after the
        other, in the order of the data. Variables that stand elsewhere in the table,
        such as the treatment, are not repeated. A warning names the variables that do
        not fit into a table: dates, and a text or a number that is different for nearly
        every subject.

        Args:
            *variables: Only these variables, in this order. Default: all.
            categorical: The variables to count, ``["ICU", "death"]``, and no others.
                Default: texts, categories, true or false, and numbers with two values
                at most.
            continuous: The numbers to summarize, ``["Age"]``, and no others. Default:
                all other numbers.
            stats: The statistics of the numbers, as in ``add_summary``. A dictionary
                has those of some variables, ``{"Age": "median [q1, q3]"}``, and the
                others keep the default, which ``summary_stats=`` of the table can
                change. Counts have ``count_stats=`` of the table.

        Returns:
            A new table with these rows.

        Raises:
            InputError: A variable does not exist, stands in both lists, or is a text in
                ``continuous``, or the table has records such as adverse events.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"age": [61, 70, 58], "sex": ["F", "M", "F"]})
            >>> ts.table(people, one_row_per_subject=True).add_all(stats="mean (sd)")
            ───────────────────────────
                                N=3
            ───────────────────────────
            age, mean (SD)  63.0 (6.24)
            <BLANKLINE>
            sex, n (%)
              F              2 (66.7)
              M              1 (33.3)
            ───────────────────────────
        """
        base, _ = self._within("add_all", Own())
        names = base._variables(variables, "add_all")
        records = base._part.records
        if not records.own:
            raise InputError(
                "add_all(): this table has records, such as adverse events, and a "
                'subject can have several. Name the variable, .add_count("term"), or '
                "take the table of the subjects, without data: .table().add_all()."
            )
        said = {"categorical": categorical, "continuous": continuous}
        lists = {
            word: None if one is None else [
                self._need(records, name, f"add_all(): {word}=")
                for name in _tuple(one, f"add_all(): {word}=")
            ]
            for word, one in said.items()
        }  # fmt: skip
        shown, left = _add_all.choose(
            records, names, lists, base._taken(), self._aside(records)
        )
        own = by_variable(stats, [*shown], "add_all")
        own = _add_all.own_stats(records, stats if own is None else own, shown)
        if left:
            warn(_add_all.told(left))
        if not shown:
            raise InputError(
                "add_all(): no variable is left to print. Name the variables, for "
                'example .add_all("age", "sex").'
            )
        table = self
        for name, kind in shown.items():
            step = table.add_count if kind == _add_all.COUNTED else table.add_summary
            table = step(name, **({"stats": own[name]} if name in own else {}))
        return table

    def _taken(self) -> dict[str, str]:
        """The variables that have a place in the table already, and which."""
        asked, part = self._asked, self._part
        out = {} if self._people.id is None else {self._people.id: "is the id"}
        places = {
            "columns=": asked.columns, "pages=": asked.pages,
            "row_groups=": part.row_groups, "subgroups=": asked.subgroups,
        }  # fmt: skip
        for word, names in places.items():
            out |= dict.fromkeys(names, f"stands in {word}")
        steps = [step for one in self._parts for step in one.steps]
        return (
            dict.fromkeys(
                (name for step in steps for name in step.variables), "has rows already"
            )
            | out
        )

    def _aside(self, records: Records) -> set[str]:
        """Columns that only hold the order of others, or who is in the study."""
        table, levels = records.table, {**(self._words["usual"] or {})}
        levels |= self._words["levels"]
        out = {one for one in levels.values() if isinstance(one, str)}
        for name in table.names:
            other = table.number_column(name)
            if other and not table.is_number(name) and table.partner(name) is not None:
                out.add(other)
        return out | {x for x in self._chosen_by if len(table.codes(x)[1]) < 2}

    @known_words
    def add_rate(
        self,
        *variables: str | Sequence[str],
        inside: Names = None,
        rows: str | Mapping[str, Mapping[str, Any]] | None = None,
        label: str | bool | None = None,
        count: str | None = None,
        time: str | None = None,
        time_unit: str | None = None,
        until: str | None = None,
        per: str = "100 years",
        stats: Any = "rate (ci)",
        where: Rules = None,
        at_least: Any = None,
        sort: SortRule | None = None,
        sort_by: str | None = None,
        data: IntoDataFrame | None = None,
        per_subject: Rules = None,
        row_groups: Names = None,
    ) -> Table:
        """Add rates: subjects with an event, or all events, for the time at risk.

        The rows are those of `add_count`: one, or one for each value of a variable.

        Args:
            *variables: Variables to count, for example ``"AEDECOD"``. Several stand
                below each other. Without a variable, one row counts all records that
                meet ``where``.
            inside: The variable in which this one stands, ``"AEBODSYS"``. A list has
                the outermost one first.
            rows: Rows that you write: a text for one row, ``"Any adverse event"``, or a
                dictionary for several with their conditions,
                ``{"Any event": {}, "Related": {"AEREL": "Y"}}``. With a variable, one
                such row stands above the values, and with ``inside=`` above the
                classes. ``at_least`` and ``sort`` never change it, and without a
                variable they choose and sort the rows with a condition.
            label: The line without numbers above the rows of this step, ``"Maximum
                severity"``. It replaces the name of the variable. ``False`` prints
                none, and so does ``inside=`` without a label. For many variables write
                ``labels=`` in the table.
            count: Needed. ``"subjects"`` counts each subject once, with the first
                event. ``"events"`` counts all events, also repeated ones.
            time: Needed. Variable of the subject data with the time of each subject,
                for example ``"TRTDURD"``. Subjects without an event count with their
                time too.
            time_unit: Needed. What ``time`` counts: ``"hours"``, ``"days"``,
                ``"weeks"``, ``"months"`` or ``"years"``.
            until: Variable of the events with their day, for example ``"ASTDY"``, in
                the same unit as ``time``. The time of a subject then ends at the first
                event of the row. An event after the end uses the whole time, and a note
                counts these events. Without ``until``, the whole time always counts.
            per: What the rate refers to: ``"100 years"``, ``"1000 days"``,
                ``"24 hours"``.
            stats: What stands in the cells: ``"rate (ci)"``, ``"n"``, ``"n (%)"``,
                ``"events"``, ``"years"`` for the time at risk, ``"at risk"`` for the
                subjects with a known time. A pattern has the decimals,
                ``"{rate:.1f}"``. The interval is the exact Poisson one. Others are
                ``"rate (90% byar ci)"``, ``"rate (log ci)"`` and
                ``"rate (normal ci)"``.
            where: Counts only these records in this step, ``{"AESER": "Y"}``. The
                conditions of ``rows`` come on top.
            at_least: Prints only rows that reach this limit in at least one treatment:
                ``"5%"`` of the subjects, ``10`` subjects, or a function. It is no limit
                for the rate.
            sort: The order of the rows: ``"frequency"`` for the row with the most
                subjects first, over all treatments, or with the most events if
                ``count="events"``.
                ``"events"`` for the row with the most events first, ``"alphabetical"``
                for A to Z. With ``inside=``, a variable with an order keeps it, such as
                a grade below each term: an order from ``levels``, ``per_subject`` or
                the data.
            sort_by: The name of one treatment, ``"Placebo"``, in place of ``sort``: the
                row with the most subjects in this treatment stands first.
            data: Other records for this step, such as the adverse events. They start
                without the filter of the table. Without it, the step uses the data and
                the filter of the table, also after a step with data of its own.
            per_subject: One value for each subject in this step, as in ``table()``. It
                replaces the rule of the table for this variable.
            row_groups: Variables with a name for each value inside this step. ``[]``
                for a step without the row groups of the table.

        Returns:
            A new table with these rows. In ``.numbers``, ``count`` and ``denominator``
            of a rate are its events and its time.

        Raises:
            InputError: ``count``, ``time`` or ``time_unit`` is missing, an event has no
                day, or its day is before the first dose.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"id": [1, 2, 3], "days": [200, 400, 300]})
            >>> events = pd.DataFrame({"id": [1, 1], "term": "Rash", "day": [50, 90]})
            >>> table = ts.subject_data(people, id="id").table(events)
            >>> table.add_rate(
            ...     "term", count="subjects", time="days", time_unit="days",
            ...     until="day", stats=["n", "years", "rate (ci)"],
            ... )
            ───────────────────────────────────────
                                       N=3
            ───────────────────────────────────────
            term
              Rash
                n               1
                Years           2.1
                Rate (95% CI)  48.70 (1.23, 271.34)
            ───────────────────────────────────────
            Rate = subjects with the event per 100 subject-years at risk. Time at
            risk ends at the first event.
            1 year = 365.25 days.
            95% CI for rates: Exact Poisson.
        """
        words = {
            "count": count, "time": time, "time_unit": time_unit, "until": until,
            "per": per, "stats": stats, "where": where, "at_least": at_least,
            "sort": chosen_one(sort, sort_by, SORT_RULES, "sort"),
        }  # fmt: skip
        own = Own(data, None, where, row_groups, per_subject)
        return self._counted(
            "add_rate", Table._rate, own, variables, inside, rows, label, words
        )

    def _rate(
        self, names: tuple[str, ...], label: str | None, heading: str | bool,
        words: Mapping[str, Any],
    ) -> _add_rate.Rate:  # fmt: skip
        """One row step of ``add_rate()``."""
        records, where = self._part.records, _with_own(words)
        at_least, sort, stats = words["at_least"], words["sort"], words["stats"]
        if not names and where is None and records.own and records.kept.all():
            raise InputError(
                "add_rate(): this table has no events, so every subject would count as "
                "one. Give the events to the table, .table(events), or say who has "
                'one: where={"event": 1}.'
            )
        together = words.get("together")
        _check_limit(names or together, at_least, sort, "add_rate")
        said = (words[x] for x in ("count", "time", "time_unit", "until", "per"))
        clock = _add_rate.read_clock(records, *said)
        _check_labels(stats, names, "add_rate")
        cells = read_cells(stats, "add_rate(): stats=", "rate")
        _add_rate.check_cells(cells)
        records.meets(words["where"], "where=")
        records.meets(words.get("own"), "rows=")
        for name in names:
            records.levels_of(name, "add_rate()")
        of = self._whole
        shares = at_least is not None or any(p.has(["percent"]) for p in cells)
        if not shares or (of == KNOWN and not (names or where)):
            of = WHOLE
        check_one_whole(records, label, names, of, {}, "add_rate")
        self._check_no_row(of, names, cells, where)
        return _add_rate.Rate(
            names, label, cells, where, self._check_base(records, of, names, where),
            at_least=at_least, sort=sort, heading=heading, counted=words["count"],
            clock=clock, among=_among(of, names, words["where"]),
            together=together, counts_all=not words.get("own"),
        )  # fmt: skip

    @known_words
    def add_numbers(
        self,
        data: IntoDataFrame,
        *,
        rows: Names = None,
        columns: Names = None,
        stats: Any = None,
        row_groups: Names = None,
        label: str | bool | None = None,
    ) -> Table:
        """Add numbers that somebody else calculated, for example with SAS.

        Nothing is calculated, only the decimals change. A note and ``.numbers`` say
        that these rows were brought in.

        Args:
            data: Data frame with one row for each cell of the table, and a variable
                for each number. If the table has pages, row groups or subgroups, it
                needs their variables too, with the same names. The rows for all
                subjects have an empty subgroup.
            rows: Variable with the text of the rows, ``"label"``. Of two variables,
                ``["class", "term"]``, the second stands inside the first.
            columns: Variable that says in which column of the table a number stands,
                ``"TRT01A"``. Not needed if it has the same name as in the table.
            stats: What stands in a cell, with your variables in braces:
                ``"{mean:.1f} ({sd:.2f})"``. A list has one row for each text, and a
                dictionary your labels: ``{"Mean (SD)": "{mean:.1f} ({sd:.2f})"}``.
            row_groups: Variables with a name for each value inside this step. ``[]``
                for a step without the row groups of the table.
            label: A line without numbers above the rows of this step, ``"Exposure"``.

        Returns:
            A new table with these rows, in the order of the frame. A cell without a row
            in the frame stays empty, and a missing number prints NE.

        Raises:
            InputError: The frame does not have a page variable of the table, two of its
                rows belong to one cell, or a row has no place in the table.

        Examples:
            Beside rows that are calculated here:

            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "age": [61, 70, 58]})
            >>> own = pd.DataFrame({"label": "AUC", "arm": ["A", "B"], "auc": [9.6, 7]})
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table.add_summary("age", stats="mean").add_numbers(
            ...     own, rows="label", columns="arm", stats="{auc:.1f}"
            ... )
            ─────────────────────
                        A     B
                       N=2   N=1
            ─────────────────────
            age, mean  65.5  58.0
            <BLANKLINE>
            AUC         9.6   7.0
            ─────────────────────
            Calculated outside this table: AUC.

            Alone, in a table without data:

            >>> ts.table().add_numbers(
            ...     own, rows="label", columns="arm", stats="{auc:.1f}"
            ... )
            ─────────────
                  A    B
            ─────────────
            AUC  9.6  7.0
            ─────────────
            All numbers were calculated outside this table.
        """
        try:
            own = Data(data)
        except InputError as error:
            raise InputError(f"add_numbers(): {error}") from None
        own.finished = True
        if not own.count:
            raise InputError("add_numbers(): your data frame has no rows.")
        inside = _tuple(rows, "add_numbers(): rows=")
        if not inside:
            raise InputError(
                "add_numbers(): name the variable with the text of the rows, "
                f'rows="{own.names[0]}".'
            )
        for name in inside:
            own.need(name, "add_numbers(): rows=")
        table = self._for_numbers(own, _tuple(columns, "add_numbers(): columns="))
        known = None if table._asked.finished else table._parts[0].records
        names = [] if row_groups is None else _tuple(row_groups, "row_groups=")
        places = _add_numbers.read_places(own, names, known)
        if label is False:
            raise InputError(
                "add_numbers(): each row has the name that your numbers give it, and "
                "no line stands above them. Leave label=False out."
            )
        place = Own(places, row_groups=row_groups)
        table, above = table._within("add_numbers", place, label)
        asked = table._asked
        _add_numbers.check_places(own, {
            "pages": asked.pages, "row_groups": table._part.row_groups,
            "subgroups": asked.subgroups,
        })  # fmt: skip
        dims = [name for name in asked.columns if name not in WORDS]
        across = _add_numbers.read_columns(own, columns, dims)
        cells = _add_numbers.read_stats(stats, own)
        step = _add_numbers.Numbers(own, inside, across, cells)
        return table._add(step, Call(None if above or not label else str(label)))

    def _for_numbers(self, data: Data, columns: tuple[str, ...]) -> Table:
        """The table that gets these finished numbers."""
        return self

    @known_words
    def add_survival(
        self,
        *,
        time: str | None = None,
        time_unit: str | None = None,
        display_unit: str | None = None,
        event: Rules = None,
        times: float | Sequence[float] | str | None = None,
        stats: Any = None,
        where: Rules = None,
        data: IntoDataFrame | None = None,
        per_subject: Rules = None,
        row_groups: Names = None,
        label: str | bool | None = None,
    ) -> Table:
        """Add the time to an event, with the Kaplan-Meier method.

        Args:
            time: Variable with the time to the event, or to the last contact of a
                subject without the event. Each subject has one.
            time_unit: Unit of the time in the data: ``"days"``, ``"weeks"``,
                ``"months"`` or ``"years"``. Any other text prints as it stands.
            display_unit: Unit that prints, if it is another one. A month has 365.25 /
                12 days.
            event: What means that it happened: ``{"CNSR": 0}`` or ``{"died": 1}``. All
                other subjects are censored.
            times: Times with a row of their own, ``[6, 12]`` or ``"every 6"``, in the
                unit that prints.
            stats: The rows: ``"events (%)"``, ``"censored (%)"``, ``"median (ci)"``,
                ``"q1, q3"``, ``"min, max"``, ``"follow-up"``,
                ``"mean time to 12 (ci)"``, and at each time ``"event-free (ci)"``,
                ``"at risk"`` and ``"cumulative events"``. Default: the first four, and
                event-free if there are times.
            where: Uses only these records in this step.
            data: Other records for this step, such as the adverse events. They start
                without the filter of the table. Without it, the step uses the data and
                the filter of the table, also after a step with data of its own.
            per_subject: One value for each subject in this step, as in ``table()``. It
                replaces the rule of the table for this variable.
            row_groups: Variables with a name for each value inside this step. ``[]``
                for a step without the row groups of the table.
            label: The text in place of the name of the variable in this step,
                ``"Overall survival"``. The unit follows it. One statistic as text
                stands in this row, and a list below it. ``False`` leaves the name out.

        Returns:
            A new table with these rows. NE stands for a time that is not reached, and
            for a percentage after the last follow-up.

        Raises:
            InputError: A word is missing or wrong, a time is negative, or a subject has
                several times in one column.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> days = [61, 122, 152, 274]
            >>> data = pd.DataFrame({"days": days, "died": [1, 1, 0, 1]})
            >>> labels = {"days": "Survival"}
            >>> table = ts.table(data, one_row_per_subject=True, labels=labels)
            >>> table.add_survival(
            ...     time="days", time_unit="days", display_unit="months",
            ...     event={"died": 1}, times=6,
            ...     stats=["events (%)", "median", "event-free"],
            ... )
            ────────────────────────
                              N=4
            ────────────────────────
            Events, n (%)   3 (75.0)
            <BLANKLINE>
            Survival, months
              Median        6.505
            <BLANKLINE>
            Event-free, %
              At 6 months  50.0
            ────────────────────────
            Kaplan-Meier estimates.
            1 month = 30.4375 days.
        """
        own = Own(data, None, where, row_groups, per_subject)
        check_label(label, "add_survival")
        text = _row_name(label, stats, self._asked.columns) if times is None else None
        if text:
            label = None
        table, above = self._within("add_survival", own, label, where)
        heading, line = label is None or label, None
        if above:
            heading = False
        elif STATISTICS in self._asked.columns and heading is not True:
            if not heading:
                raise InputError(
                    "add_survival(): each statistic has a column here, so label=False "
                    "would leave a row without a name. Leave it out."
                )
            heading, line = True, str(label)
        step = read_survival(
            table._part.records,
            time,
            time_unit,
            display_unit,
            event,
            times,
            stats,
            heading,
            text,
        )
        return table._add(step, Call(line))

    @known_words
    def add_model(
        self,
        kind: str,
        *,
        value: Names = None,
        time: str | None = None,
        event: Event = None,
        predictors: str | Sequence[str] | Mapping[str, Names] = (),
        estimates: Names = None,
        classes: Names = None,
        reference: Rules = None,
        per: Rules = None,
        show: Names = None,
        log: bool = False,
        label: str | bool | None = None,
        stats: Any = None,
        options: Rules = None,
        where: Rules = None,
        data: IntoDataFrame | None = None,
        per_subject: Rules = None,
        row_groups: Names = None,
    ) -> Table:
        """Add a regression model: one row for each number, or for each class.

        The columns are the estimates, not the treatments. So a table with a model holds
        only models. Row groups and pages have one model for each value.

        Args:
            kind: ``"linear"``, ``"logistic"``, ``"ordinal"``, ``"poisson"``,
                ``"negative binomial"``, ``"cox"``, or ``"mmrm"`` for all visits of a
                subject.
            value: Variable with the outcome, if it is a number or an ordered class. A
                list, ``["AUC", "CMAX"]``, prints one model for each outcome.
            time: Variable with the time to the event, for ``"cox"``, or with the visit,
                for ``"mmrm"``.
            event: What means that it happened, for ``"logistic"`` and ``"cox"``:
                ``{"died": 1}``. For ``"logistic"`` the name of a variable of yes and no
                is enough, and a list, ``["RESP24", "REMIT24"]``, prints one model for
                each.
            predictors: All variables of the model. ``"ARM*AVISIT"`` adds both and their
                interaction. A dictionary, ``{"Model 1": ["ARM"], "Model 2": ["ARM",
                "AGE"]}``, puts several models beside each other.
            estimates: ``["crude", "adjusted"]`` puts two results beside each other.
                A crude estimate comes from a model with this predictor only, and an
                adjusted one from the model with all. Default: the model with all.
            classes: The numbers that are used as categories, such as a score from 0 to
                3. ``[]`` says that there is no such number. Text needs no word, but it
                stops if three quarters of its values are numbers, or if a limit such as
                ``"<0.5"`` stands beside a number. Classes such as "0", "1", ">=2" or
                "<65", "65 to 74" go on working. A variable of the type ``category`` is
                always a class.
            reference: The class that the others are compared with,
                ``{"ARM": "Placebo"}``. Needed for each class whose estimate prints.
                The order of ``levels`` never chooses it.
            per: The increase that the estimate of a number belongs to. ``{"AGE": 10}``
                gives the effect of 10 years, and the row says "per 10". Default: 1.
            show: The predictors that print. The others stay in the model, and a note
                names them. Default: all.
            log: Takes the logarithm of ``value``. A class then prints the ratio of
                geometric means, and a table with numbers only their slopes.
            label: The line without numbers above the rows, ``"Model 1"``. Each
                predictor keeps its name. ``False`` prints no name.
            stats: The columns: ``"n"``, ``"events (%)"``, ``"estimate (ci)"``,
                ``"estimate (se)"``, ``"mean (90% ci)"`` for the adjusted mean of each
                class, and ``"p-value"``. Default: n, events, estimate and p-value.
            options: What the analysis plan fixes, by kind:

                - linear: ``weights``
                - logistic: ``method``, ``ci``, ``test``, ``weights``
                - ordinal: ``ci``, ``test``
                - poisson: ``exposure``, ``scale``, ``test``, ``weights``
                - negative binomial: ``exposure``, ``test``, ``weights``
                - cox: ``strata``, ``ties``, ``ci``, ``test``, ``robust``
                - mmrm: ``covariance``, ``df``, ``weights``
            where: Uses only these records in this step.
            data: Other records for this step, such as the adverse events. They start
                without the filter of the table. Without it, the step uses the data and
                the filter of the table, also after a step with data of its own.
            per_subject: One value for each subject in this step, as in ``table()``. It
                replaces the rule of the table for this variable.
            row_groups: Variables with a name for each value inside this step. ``[]``
                for a step without the row groups of the table.

        Returns:
            A new table with these rows.

        Raises:
            InputError: A word is missing or does not fit the kind, nobody says whether
                a variable with few whole numbers is a class, or a subject has several
                records.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> data = pd.DataFrame({
            ...     "arm": ["A", "A", "A", "B", "B", "B"],
            ...     "age": [51, 62, 70, 55, 63, 74], "change": [2, 5, 6, 7, 9, 13],
            ... })
            >>> ts.table(data, one_row_per_subject=True).add_model(
            ...     "linear", value="change", predictors=["arm", "age"],
            ...     reference={"arm": "A"}, classes=[],
            ...     stats=["n", "estimate (ci)", "p-value"],
            ... )
            ────────────────────────────────────
                 n  Difference (95% CI)  p-value
            ────────────────────────────────────
            arm
              A  3   reference
              B  3   4.5 (2.7, 6.4)       0.004
            <BLANKLINE>
            age  6   0.27 (0.15, 0.38)    0.005
            ────────────────────────────────────
            age is a number in the model: the estimate belongs to an increase of
            1.
            Linear model, type 3 F tests, t confidence limits.
        """
        own = Own(data, None, where, row_groups, per_subject)
        table, above = self._within("add_model", own, label, where)
        call = Call(label if isinstance(label, str) and not above else None)
        for step in read_models(
            table._part.records, kind, estimates, value=value, time=time, event=event,
            predictors=predictors, classes=classes, reference=reference, show=show,
            per=per, log=log, label="" if label is False else None, stats=stats,
            options=options,
        ):  # fmt: skip
            table = table._add(step, call)
        return table

    def _events(self, name: str, data: Data | None, own: Own, rules: Rules) -> Records:
        """The records of a step that counts something else than the subjects."""
        step, study, id, where = f"{name}()", self._people, own.id, own.where
        if study.counts_rows and id is Word.EACH_ROW:
            raise InputError(
                f"{step}: this table counts rows already. Leave count_rows= out here."
            )
        if data is None and study.single and study.id is not None:
            data = study.table
        if data is None or study.id is None:
            what = "data= with the events" if data is None else "the subjects"
            more = "" if data is None else ", with a variable in id="
            word = "id=" if isinstance(id, str) else "count_rows="
            raise InputError(f"{step}: {word} needs {what}{more}.")
        person = person_column(id)
        if person is not None:
            data.need(person, f"{step}: id=")
        records = Records(study, data, **self._words)
        for name in (*study.by, *self._asked.columns, *self._asked.pages):
            if name not in WORDS and records.has(name):
                records.codes(name, step)  # stops if the two files disagree
        events = Data(records.with_subjects(), {**study.table.labels, **data.labels})
        people = People(events, id=person, where=rules, also=where)
        people.by = study.by
        if person is not None:
            codes, values = events.codes(person)
            subject = events.codes(str(study.id))[0]
            pairs = np.unique(np.stack([codes, subject]), axis=1)
            often = np.bincount(pairs[0])
            if (often > 1).any() and pairs.shape[1] == events.count:
                # 1, 2, 3 for each subject again: each row is one event.
                people = People(events, where=rules, also=where)
                people.by = study.by
            elif (often > 1).any():
                worst = int(often.argmax())
                raise InputError(
                    f"{step}: id= {person} {text_of(values[worst])} belongs to "
                    f"{often[worst]} subjects, so it is no number of one event. If "
                    "each row is one event, write count_rows=True in place of id=."
                )
        out = Records(people, None, per_subject=own.per_subject, **self._words)
        out.where, out.also = dict(rules or {}), dict(where or {})
        out.own_unit, out.own_people = True, person == study.id
        return out

    # ---- columns

    @known_words
    def add_comparison(
        self,
        *comparisons: str | Sequence[str],
        reference: Names = None,
        groups: Names = None,
        tests: Any = None,
        covariates: Names = None,
        strata: Names = None,
        p_adjust: str | None = None,
        across: str = "treatments",
        each: str | None = None,
    ) -> Table:
        """Compare the treatments: differences, ratios and p-values in new columns.

        It holds for all rows of the table, also for those that you add later. Times to
        an event are compared in rows below them. Each page, row group and subgroup has
        its own comparison. A total takes no part.

        Args:
            *comparisons: What to show, one column each.

                - ``"difference (ci)"``: of means, medians, percentages or rates, as
                  the row needs it.
                - ``"p-value"``: the test is named below the table.
                - ``"risk ratio (ci)"``, ``"odds ratio (ci)"``, ``"mean ratio (ci)"``,
                  ``"rate ratio (ci)"``, ``"standardized difference"``.
                - ``"hazard ratio (ci)"``, ``"difference at 12 (ci)"``.
                - ``"adjusted mean (se)"``: a row with the means of the model.
                - ``"interaction p-value"``: does the effect depend on the subgroup?

                Another interval stands in the word: ``"difference (90% wald ci)"``.
            reference: The treatment that is subtracted, ``"Placebo"``. Without it, a
                p-value compares all treatments at once, and a difference stops. A list
                names several, ``["Placebo", "5 mg"]``: each pair stands once, and its
                columns name both treatments.
            groups: Compares only these treatments. The p-value then names them. A
                class of ``levels=`` that holds several of them, such as "Any dose", is
                compared only if it is named.
            tests: Another test for the p-value: ``"fisher"``, ``"wilcoxon"``,
                ``"anova"``, or one for each variable, ``{"AGE": "wilcoxon"}``.
                ``{"SEX": False}`` leaves out the p-value of a variable. A function
                gets the values of each treatment and returns the p-value.
                ``"chi-square or fisher"`` runs the test of Fisher in the rows with an
                expected count below 5, and a note names them.

                With ``reference``, or with two treatments in the table, a p-value
                compares two treatments, else all at once. ``"wilcoxon"`` and
                ``"kruskal-wallis"`` both run the Wilcoxon rank sum test for two
                treatments and the Kruskal-Wallis test for more. ``"t test"`` runs the
                analysis of variance for more than two. The note names the test that
                ran.

                Rates have the exact Poisson test, twice the smaller tail;
                ``poisson.test`` of R adds up probabilities instead, as
                ``"rate ratio (exact by likelihood ci)"`` does.

                Treatments of the same subjects need ``"paired t test"``,
                ``"signed rank"`` or ``"mcnemar"``, with ``each="variable"`` for more
                than two values the test of Bowker.
            covariates: Variables of a linear model for means, ``["BASE"]``, of a
                logistic model for an odds ratio, or of a Cox model. Text that looks
                like numbers stops, as in ``add_model()``. ``levels=`` says that it
                holds classes, and so does a variable of the type ``category``.
            strata: Variables whose values are compared each for itself and then put
                together: Cochran-Mantel-Haenszel, stratified log-rank test.
            p_adjust: Correction of the p-values if several treatments are compared
                with one: ``"bonferroni"``, ``"holm"``, ``"hochberg"``, ``"hommel"``,
                ``"sidak"``, ``"fdr"`` (Benjamini-Hochberg), ``"by"``
                (Benjamini-Yekutieli), or ``"dunnett"`` for means.
            across: Which p-values are corrected together: ``"treatments"``, those of
                one row; ``"rows"``, those of one treatment over all rows, such as the
                terms; or ``"table"``, all p-values of this step in the table. Each
                page is a table of its own here.
            each: One p-value for each ``"row"``, or one for all values of a
                ``"variable"``. By default a variable of the subject data gets one, and
                each adverse event its own. ``"row means"`` and the rank tests of
                ordered categories always give one for the whole variable.

        Returns:
            A new table with these columns.

        Raises:
            InputError: A difference without ``reference``, treatments that do not stand
                in the columns, or a word that fits no row.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({
            ...     "arm": ["Drug"] * 4 + ["Placebo"] * 4,
            ...     "age": [61, 70, 58, 66, 52, 49, 60, 55],
            ... })
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table = table.add_summary("age", stats="mean (sd)")
            >>> table.add_comparison("difference (ci)", "p-value", reference="Placebo")
            ───────────────────────────────────────────────────────
                    Drug        Placebo         Drug
                     N=4          N=4       minus Placebo
                  Mean (SD)    Mean (SD)      (95% CI)      p-value
            ───────────────────────────────────────────────────────
            age  63.8 (5.32)  54.0 (4.69)  9.8 (1.0, 18.5)   0.034
            ───────────────────────────────────────────────────────
            Difference in means: t interval, unequal variances.
            p-value: Welch t test.
        """
        records = self._parts[0].records
        said = {
            "reference": reference, "groups": groups, "tests": tests,
            "covariates": covariates, "strata": strata, "p_adjust": p_adjust,
            "each": each, "across": across,
        }  # fmt: skip
        step = read_comparison(
            comparisons, records, self._asked, self._parts[0].row_groups,
            self._people.by, said,
        )  # fmt: skip
        return self._with(_beside=(*self._beside, step))

    @known_words
    def add_missing(self, label: str = "Missing") -> Table:
        """Add a column with the number of empty values of each variable.

        It stands before the treatments and counts all subjects of the table together.
        The row "Missing" below the values of a counted variable does not print then, so
        each number stands in the table once. 100 % does not change.

        Args:
            label: The label of the column, for example ``"Is null"``.

        Returns:
            A new table with this column.

        Raises:
            InputError: A row does not stand for one variable of the subjects, for
                example in a table of adverse events.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({
            ...     "arm": ["A", "A", "B", "B"], "age": [61, None, 58, 70],
            ...     "sex": ["F", "M", None, None],
            ... })
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table.add_summary("age", stats="mean").add_count("sex").add_missing()
            ─────────────────────────────────────
                                     A        B
                        Missing     N=2      N=2
            ─────────────────────────────────────
            age, mean      1     61.0       64.0
            <BLANKLINE>
            sex, n (%)     2
              F                   1 (50.0)   0
              M                   1 (50.0)   0
            ─────────────────────────────────────
        """
        if not isinstance(label, str) or not label.strip():
            raise InputError(
                "add_missing(): write the label of the column as text, "
                f'.add_missing("Is null"), not {label!r}.'
            )
        if any(one.shows_missing for one in self._beside):
            raise InputError(
                "add_missing(): the table has this column already. Leave one of them "
                "out."
            )
        return self._with(_beside=(*self._beside, Missing(label)))

    @known_words
    def add_denominator(self, label: str | None = None) -> Table:
        """Add a column with the number that is 100 %, the denominator.

        Use it with another 100 % than N, see ``denominator=``. The package calculates
        the number for each row. The column stands before the percentages that it
        belongs to, so each treatment has its own one. Without this step only the note
        below the table says what 100 % is.

        Args:
            label: The label of the column. Without it ``"N"``, or ``"100 % (N)"`` if
                the data have a value N there.

        Returns:
            A new table with this column.

        Raises:
            InputError: 100 % is the N below each treatment already, no row has a
                percentage, or another column has this label.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"id": [1, 2, 3, 4], "arm": [*"AABB"]})
            >>> events = pd.DataFrame({
            ...     "id": [1, 1, 3], "term": ["Rash", "Cough", "Rash"],
            ... })
            >>> study = ts.subject_data(people, id="id", by="arm")
            >>> table = study.table(events, denominator="with_record")
            >>> table.add_count("term").add_denominator()
            ─────────────────────────────
                       A           B
                      N=2         N=2
                   ──────────  ──────────
            term   N   n (%)   N   n (%)
            ─────────────────────────────
            Cough  1  1 (100)  1  0
            Rash   1  1 (100)  1  1 (100)
            ─────────────────────────────
            Each subject is counted once in each row and can be in more than one
            row.
            Percentages: 100 % is the subjects with a record.
        """
        if label is not None and (not isinstance(label, str) or not label.strip()):
            raise InputError(
                "add_denominator(): write the label of the column as text, "
                f'.add_denominator(label="Patients"), not {label!r}.'
            )
        if self._denominator is not None:
            raise InputError(
                "add_denominator(): the table has this column already. Leave one of "
                "them out."
            )
        return self._with(_denominator=(label,))

    # ---- the look

    def _add_look(
        self, name: str, args: tuple[Any, ...], words: dict[str, Any]
    ) -> Table:
        """A step of `tabreport`. No number is calculated again for it."""
        if name == "title":
            pages = dict.fromkeys(self._asked.pages, "")
            for line in args:
                _filled(line, pages, set(), "title()")
        shown = (*self._shown, (name, args, words))
        out = self._with(_shown=shown)
        if out._mark == self._mark:
            out._pages = self._pages
        return out

    @wraps(LookSteps.title)
    def title(self, *lines: Any, **look: Any) -> Table:
        both = [one if isinstance(one, list | tuple) else [one] for one in lines]
        return super().title(*(line for one in both for line in one), **look)

    def pipe(self, function: Callable[..., Any], *args: Any, **words: Any) -> Any:
        """Apply your own function to the table, within the chain.

        ``table.pipe(house_style, 9)`` is the same as ``house_style(table, 9)``. Use it
        for steps that several tables share.

        Args:
            function: It gets the table first, and returns a table.
            *args: What else it gets.
            **words: The same, by name.

        Returns:
            What the function returns.

        Raises:
            InputError: The function returns nothing.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "age": [61, 70, 58]})
            >>> def our_ages(table, digits):
            ...     return table.add_summary("age", stats="mean").precision(digits)
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table.pipe(our_ages, ".2f")
            ─────────────────
                   A      B
                  N=2    N=1
                 Mean   Mean
            ─────────────────
            age  65.50  58.00
            ─────────────────
        """
        if not callable(function):
            raise InputError(
                f"pipe(): write a function, .pipe(house_style), not {function!r}."
            )
        out = function(self, *args, **words)
        if out is None:
            raise InputError(
                "pipe(): the function must return a table, not a NoneType. Write "
                "return in front of its last line."
            )
        return out

    @known_words
    def __tabreport__(
        self, decimal_mark: str | None = None,
        stat_labels: Mapping[str, Any] | None = None,
        theme_decimals: Sequence[Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:  # fmt: skip
        """The table for `tabreport`: ``tr.Report(table)``."""
        if decimal_mark not in (None, self._mark):
            other = self._with(_other_mark=decimal_mark)
            return other.__tabreport__(None, stat_labels, theme_decimals)
        if theme_decimals not in (None, self._theme_decimals):
            other = self._with(_other_decimals=theme_decimals)
            return other.__tabreport__(None, stat_labels)
        if stat_labels not in (None, self._stats):
            other = self._with(_other_stats=stat_labels, _pages=self._pages)
            return other.__tabreport__()
        first, row_groups = self._parts[0].records, [p.row_groups for p in self._parts]
        names = {*self._asked.pages, *(name for one in row_groups for name in one)}
        labels = {name: first.label(name) for name in names}
        pages = self._result
        return told(
            pages, [*map(self._names_of, pages)], row_groups, labels, self._native,
            self._steps, self._n_alone, self._missing, self._mark,
            self._layout, self._stats, self._theme_decimals,
        )  # fmt: skip

    @property
    def _steps(self) -> list[Said]:
        """The steps for `tabreport`, below them the theme of the study."""
        theme = self._study_theme
        first = [Said("theme", (), {"theme": theme})] if theme is not None else []
        return [*first, *(Said(*one) for one in self._shown)]

    @property
    def _mark(self) -> str:
        """The decimal mark of the numbers, by the last step that says one."""
        return self._other_mark or decimal_mark(self._steps) or "."

    @property
    def _theme_decimals(self) -> Sequence[Mapping[str, Any]]:
        """What the themes of the study and of the table say with ``precision()``."""
        if self._other_decimals is not None:
            return self._other_decimals
        return theme_decimals(self._steps)

    @property
    def _stats(self) -> Mapping[str, Any]:
        """How the names of the statistics print: what ``.stat_labels()`` says."""
        return self._other_stats or said_stats(self._steps)

    @property
    def _in_words(self) -> Say:
        """Gives our words, such as "97.5% CI", as they are printed."""
        if self._mark == ".":
            return as_it_is
        return in_words(page.board for page in self._result)

    def _missing(self, name: str) -> str:
        """The text that the missing values of a variable have in this table."""
        records = [part.records for part in self._parts if part.records.has(name)]
        return records[0].missing(name) if records else ""

    @property
    def _n_alone(self) -> str:
        """N where no column has a label: ``"N=254"``, or as the user writes it."""
        text = "N={n}"
        for name, _, words in self._shown:
            if name == "column_headers" and words.get("columns") is None:
                text = words.get("n_text") or text
                text = "" if words.get("n") is False else text
        return text

    def precision(  # type: ignore[override]  # decimals are set before the report
        self, format: str | None = None, *, rows: Any = None, **statistics: str
    ) -> Table:
        """Set the number of decimals.

        The most exact word wins, in any order of the steps: decimals in ``stats=``,
        ``"{mean:.1f}"``, then a step with ``rows=``, then one statistic, ``mean=``,
        then ``format``. Of two equal steps the last one wins.

        Args:
            format: The format of all statistics that come from your numbers, such as
                means and medians: ``".1f"`` for one decimal, ``",.1f"`` to separate
                the thousands as well, ``".3g"`` for three significant figures.
            rows: Only these rows: the printed label, also with what stands above it,
                ``"Week 8 > Rash"``, or a dictionary with a variable and its values,
                ``{"PARAM": "Creatinine"}``.
            **statistics: The format of one statistic, ``mean=".2f"``. In a name with a
                space write ``_``: ``geometric_mean=".3g"``.

        Returns:
            A new table with these decimals.

        Raises:
            InputError: There is no such statistic, or the step changes nothing in the
                whole table, for example because all its decimals stand in ``stats=``.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "age": [61, 70, 58]})
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table.add_summary("age", stats="mean").precision(mean=".2f")
            ─────────────────
                   A      B
                  N=2    N=1
                 Mean   Mean
            ─────────────────
            age  65.50  58.00
            ─────────────────
        """
        steps, named = [], {}
        if format is not None:
            _check_format("", format)
            steps.append(Step(format, rows is not None))
        for word, text in statistics.items():
            name = by_keyword(word)
            if not is_statistic(name):
                self._no_statistic(word, text)
            _check_format(f"{word}=", text)
            check_fits(name, text)
            named[name] = text
        if named:
            steps.append(Step(named, rows is not None))
        if not steps:
            raise InputError('precision(): write a format, .precision(mean=".2f").')
        if rows is not None:
            return self._with(_by_row=(*self._by_row, (rows, tuple(steps))))
        return self._with(_look=Look((*self._look.steps, *steps)))

    def _no_statistic(self, word: str, text: Any) -> NoReturn:
        """``.precision(AGE=".2f")``: a variable stands in ``rows=``."""
        if any(part.records.has(word) for part in self._parts):
            raise InputError(
                f"precision(): {word} is a variable, not a statistic. Write "
                f'.precision("{text}", rows="{word}").'
            )
        raise InputError(
            f"precision(): there is no statistic {word!r}. "
            + nearest(by_keyword(word), DECIMAL_NAMES, "The statistics are")
        )

    # ---- output

    @property
    def _result(self) -> list[Page]:
        try:
            with warn_once(self._heard):
                return with_names(self._calculated(), self._stats)
        except AttributeError as error:  # Python would only say "_result"
            raise RuntimeError(f"The table could not be calculated: {error}") from error

    def _calculated(self) -> list[Page]:
        if self._pages is None:
            parts = tuple(part for part in self._parts if part.steps)
            self._check_levels()
            check_found(self._codes[1], self._tables())
            self._check_used()
            if any(part.own_unit and not part.heading for part in parts):
                raise InputError(
                    "id= or count_rows=: this step has its own 100 %, and its N stands "
                    'beside a line above its rows. Write one, label="Events".'
                )
            look = Look((*of_theme(self._theme_decimals), *self._look.steps))
            said = (
                self._asked, parts or self._parts, look, self._by_row,
                self._beside, self._parts[0].records if self._parts else None,
            )  # fmt: skip
            words: dict[str, Any] = {
                "mark": self._mark, "denominator": self._denominator,
            }  # fmt: skip
            table = Arranged(*said, **words)
            pages = table.pages()
            empty = table.empty_columns(pages)
            # A single row needs its name if another page has another one.
            may_fold = len(table.folded) < 2
            if empty or not may_fold:
                pages = Arranged(*said, empty, may_fold, **words).pages()
            self._pages = pages
        return self._pages

    def _tables(self) -> list[Data]:
        """The data frames behind the rows."""
        return [x for one in self._parts for x in (one.records.data, one.records.table)]

    def _check_levels(self) -> None:
        """A step can have the variable too, so nobody knows before the last one."""
        self._check_keys("levels", self._words.get("levels") or {})
        for common in self._common:
            for word in common.said:
                stats = getattr(common, word)
                if for_variables(stats, self._part.records.names):
                    self._check_keys(word, stats)

    def _check_keys(self, word: str, keys: Iterable[str]) -> None:
        records = [part.records for part in self._parts]
        for name in keys:
            if any(one.has(name) or (is_pattern(name, one.names) and
                   fitting(name, one.names)) for one in records):  # fmt: skip
                continue
            if "*" in name:
                row = (
                    "" if word == "levels" else
                    " If it is the text of a row, write a blank before the star."
                )  # fmt: skip
                raise InputError(f"{word}=: {nothing(name)}{row}")
            records[0].need(name, f"{word}=")

    def _uses(self, word: str) -> Table:
        """The table, in which a step has taken this word of ``table()``."""
        return self._with(_used=self._used | {(self._common[0], word)})

    def _check_used(self) -> None:
        for one in self._common:
            for word in one.said:
                if (one, word) not in self._used:
                    step = "add_count" if word == "count_stats" else "add_summary"
                    raise InputError(
                        f"{word}=: no step uses it. It is for .{step}() without "
                        "stats=. Leave it out of table()."
                    )

    def _steps_of_the_whole(self) -> list[str]:
        """The names of the steps that are not about rows."""
        out = [name for name, *_ in self._shown]
        out += ["precision"] * bool(self._look.steps or self._by_row)
        out += ["add_denominator"] * (self._denominator is not None)
        out += [
            "add_missing" if isinstance(one, Missing) else "add_comparison"
            for one in self._beside
        ]
        return out

    @property
    def pages(self) -> list[PageView]:
        """Every page of the table: its label, columns, rows and notes, as text."""
        return [PageView(one, self) for one in self._result]

    def explain(self, row: str, column: str | None = None) -> Explanation:
        """Say where one cell comes from.

        Args:
            row: The text of the row. If several rows have it, write what stands above
                it too: ``"Week 8 > Rash"``, and first the page: ``"Sex: F > Rash"``.
                A label between them can be left out.
            column: The label, ``"Drug"`` or ``"Drug > Grade 1"``, of a comparison
                ``"Drug minus Placebo"`` or the words that print,
                ``"Risk ratio Drug / Placebo"``. After ``.column_headers()`` or
                ``.replace_text()``, write what prints, or the label from before. Not
                needed in a table with one column.

        Returns:
            Who is counted, what 100 % is, and the numbers that are not rounded. Its
            ``.records`` are the rows of your data that the cell uses.

        Raises:
            InputError: There is no such row or column, or there are several.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "sex": ["F", "M", "F"]})
            >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
            >>> table = table.add_count("sex")
            >>> table.explain("F", "A")
            F | A: 1 (50.0)
            Counts 1 record: arm: A; sex: F.
            100 % is 2 records: all records of this column and page.
            n = 1
            percent = 50
        """
        row = re.sub(r" \(N ?= ?\d+\)(?= > )", "", row)  # as the label of a page prints
        return explain(self._boards, row, column, self._printed, self._in_words)

    @property
    def _printed(self) -> list[Said]:
        """The steps that change a text, first those of the themes."""
        return [*theme_of(self._steps)[1], *(Said(*one) for one in self._shown)]

    @property
    def _boards(self) -> list[tuple[list[str], Board]]:
        """The names of each page, and its table."""
        return [(self._names_of(page), page.board) for page in self._result]

    @property
    def frame(self) -> Any:
        """The finished table as a data frame: every row and cell as it prints."""
        return Report(self).frame

    @property
    def numbers(self) -> Any:
        """All numbers of the table, not rounded, one in each row of a data frame."""
        floats = ("value", "count", "denominator", "confidence")
        schema = {
            name: nw.Float64() if name in floats else nw.String()
            for name in ("page", *NUMBER_COLUMNS)
        }
        rows: list[dict[str, Any]] = []
        pages = with_rows(self._boards, self._printed, self._in_words)
        for page, numbers in zip(self._result, pages, strict=True):
            for one in numbers:
                row: dict[str, Any] = {"page": page.label() or ""}
                for name in NUMBER_COLUMNS:
                    value = one.get(name)
                    if name not in floats:
                        row[name] = "" if value is None else value
                    elif value is not None and not np.isnan(value):
                        row[name] = float(value)  # nan is the largest in Polars
                rows.append(row)
        return native_frame(self._people.table, rows, schema)

    def _native(self, columns: dict[str, list[Any]], _: Any = None) -> Any:
        own = nw.get_native_namespace(self._people.table.frame)
        return nw.from_dict(columns, backend=own).to_native()

    def _lines(self, page: Page) -> tuple[list[str], set[str]]:
        """The title with the values of the page, and the variables that it names."""
        used: set[str] = set()
        return [_filled(x, page.values, used, "title()") for x in self._title()], used

    def _names_of(self, page: Page) -> list[str]:
        """The whole name of a page, and the one that prints below the title."""
        both = (page.label(), page.label(self._lines(page)[1]))
        return [*dict.fromkeys(filter(None, both))]

    def _title(self) -> tuple[str, ...]:
        lines = [args for name, args, _ in self._shown if name == "title" and args]
        return lines[-1] if lines else ()

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        if hasattr(type(self), name):  # a fault inside a property: show that one
            return object.__getattribute__(self, name)
        if name in _OTHER_STEPS:
            raise NoStepError(f"There is no .{name}. Write {_OTHER_STEPS[name]}.")
        known = [n for n in dir(type(self)) if not n.startswith("_")]
        raise NoStepError(
            f"There is no .{name}. {nearest(name, known, 'The steps are')}"
        )


class PageView:
    """One page as text, for tests and programs."""

    def __init__(self, page: Page, table: Table) -> None:
        board = page.board
        self.label = page.label(table._lines(page)[1], sized=True)
        self.columns = [
            (*c.spanners, "\n".join(filter(None, (c.label, _size(board, c)))))
            for c in board.columns
        ]
        keys = [c.key for c in board.columns]
        self.rows = [(r.label, [r.cells.get(k, "") for k in keys]) for r in board.rows]
        self.notes = board.all_notes


def _row_name(label: Any, stats: Any, columns: Collection[str]) -> str | None:
    """``label=`` if it names one row, and is no line above several.

    One statistic has one row, and so have all if each has a column. A list of one
    statistic asks for a line above it.
    """
    one = isinstance(stats, str) or STATISTICS in columns
    return label if one and isinstance(label, str) else None


def _is_single(variables: Sequence[Any]) -> bool:
    """Is it one variable, ``"age"`` or ``["age"]``?"""
    several = len(variables) == 1 and isinstance(variables[0], list | tuple)
    return len(variables[0] if several else variables) == 1


def _check_labels(stats: Any, names: Sequence[str], step: str) -> None:
    """A key of ``stats=`` is the label of a row. Statistics by variable need steps."""
    if not isinstance(stats, Mapping):
        return
    own = [
        k for k in stats
        if k in names
        or (step == "add_rate" and is_pattern(k, names) and fitting(k, names))
    ]  # fmt: skip
    if not own:
        return
    more = ", ..." if step == "add_rate" else ""
    right = "".join(
        f'.{step}("{k}", stats="{stats[k]}"{more})'
        for k in own
        if isinstance(stats[k], str)
    )
    right = right or f'.{step}("{own[0]}", stats=...)'
    raise InputError(
        f"{step}(): in a dictionary for stats= the key is the label of a row, and "
        f"{own[0]!r} is a variable. Write one step for each variable: {right}."
    )


def _check_limit(names: Any, at_least: Any, sort: Any, step: str) -> None:
    if not names and (at_least is not None or sort is not None):
        raise InputError(
            f"{step}(): at_least= and sort= choose and order the values of a "
            "variable, so name one."
        )
    if at_least is not None and not callable(at_least):
        least_of(at_least)


def _check_top(names: Any, top: Any) -> None:
    if top is None:
        return
    if not names:
        raise InputError(
            "add_count(): top= chooses among the values of a variable, so name one."
        )
    check_top("add_count", top)


def _check_format(word: str, text: Any) -> None:
    """``word``: the statistic with its ``=``, or nothing for all of them."""
    if is_precision(text):
        return
    if isinstance(text, int) and not isinstance(text, bool) and text >= 0:
        raise InputError(
            f"precision(): {word}{text} is no format. For {many(text, 'decimal')} "
            f'write .precision({word}".{text}f").'
        )
    raise InputError(
        f"precision(): {word}{text!r} is no format. Write for example "
        f'.precision({word}".1f") for one decimal, or ".3g" for three significant '
        "figures."
    )


def _with_own(words: Mapping[str, Any]) -> dict[str, Any] | None:
    """``where=`` of the step, and the condition of one row of ``rows=``."""
    return {**(words["where"] or {}), **words.get("own", {})} or None


def _among(of: Word | str, names: Sequence[str], where: Rules) -> Rules:
    """The filter of the 100 %: ``where=`` chooses the records of a step.

    With ``denominator_by="term"`` in the rows of the terms, all records of the term are
    100 %, and ``where=`` is the condition of the row. Else each would be 100 %.
    """
    of_records = of == RECORD or of not in (*BASES, *names[-1:])
    return where if of_records else None


def _check_known(records: Records, name: str) -> None:
    """A class with empty values has no percentage of those with a value."""
    if mixed := records.mixes_empty(name):
        raise InputError(
            f"denominator={KNOWN} leaves the empty values of {name} out of 100 %, "
            f"and {mixed!r} counts them. Leave them out there too, "
            f'levels={{{name!r}: {{{mixed!r}: ["!=A", "not missing"]}}}}, or write '
            f"denominator={WHOLE}."
        )


def _check_known_rules(records: Records, where: Mapping[str, Any]) -> None:
    """A condition that empty values meet has no percentage of those with a value."""
    for name, want in where.items():
        if counts_empty(want):
            without = [x for x in as_list(want) if x is not None] + ["not missing"]
            hint = f"Leave it out there too, {{{name!r}: {without!r}}}, or write "
            raise InputError(
                f"denominator={KNOWN} leaves empty values out of 100 %, and the "
                f"condition {{{name!r}: {want!r}}} counts an empty value of {name}. "
                f"{hint if lets_empty(want) else 'Write '}"
                f"denominator={WHOLE} for this row."
            )


def _size(board: Any, column: Any) -> str:
    if column.count is None:
        return ""
    return str(board.count_text.replace("{n}", str(column.count)))


def _filled(text: str, values: Mapping[str, str], used: set[str], word: str) -> str:
    """``"Events, {SEX}"`` with the value of the page. ``{{`` prints one bracket."""

    def change(found: re.Match[str]) -> str:
        name = found[1]
        if name is None:
            return found[0]  # the report makes one of the two
        if name in ("page", "pages") and name not in values:
            raise InputError(
                f"{word}: the page number stands in the header or footer of the page: "
                '.page_header(right="Page {page} of {pages}").'
            )
        if not values:
            raise InputError(
                f"{word}: {{{name}}} stands for the value of a page, and this table "
                f"has no pages=. Write pages={name!r} in table(), or leave it out."
            )
        if name not in values:
            raise InputError(
                f"{word}: {{{name}}} in {text!r} is no variable of pages=. "
                + nearest(name, values, "The variables are")
            )
        used.add(name)
        return values[name]

    names = [r"\w+", *map(re.escape, sorted(values, key=len, reverse=True))]
    name = "|".join(names[::-1])
    return re.sub(rf"\{{\{{|\}}\}}|\{{({name})\}}", change, text)


# ---- the way in

LEVELS = '{"sex": {"Women": "F", "Men": "M"}}'
LABELS = '{"age": "Age (years)"}'


def person_column(id: Any) -> Any:
    """The variable that says who a row is. None: each row counts for itself."""
    return None if id is Word.EACH_ROW else id


def new_table(
    people: People, data: IntoDataFrame | None, words: Mapping[str, Any],
    levels: Mapping[str, Any], labels: Mapping[str, str], crossover: bool = False,
    is_study: bool = True, usual: Mapping[str, Any] | None = None,
    stats: Mapping[str, Any] | None = None,
    missing: tuple[Codes | None, Codes | None] = (None, None),
) -> Table:  # fmt: skip
    """The table without rows. ``words`` are those of ``table()``.

    ``usual``: the levels of the subject data. ``stats``: its other words.
    ``missing``: what the subject data and the table say. ``people`` has it already.
    """
    need_dictionary(words["per_subject"], "per_subject=", '{"grade": "highest"}')
    common = read_common(words, stats or {})
    as_layout(words["layout"], "layout=")
    if words["layout"] == "tabular" and words["subgroups"]:
        one = _tuple(words["subgroups"], "subgroups=")[0]
        raise InputError(
            'layout="tabular": with subgroups= the same rows come again below each '
            "subgroup, and no column is left for its name. Write "
            f'row_groups={one!r} in place of subgroups=, or layout="compact".'
        )
    pages = _tuple(words["pages"], "pages=")
    row_groups = _tuple(words["row_groups"], "row_groups=")
    said = words["columns"]
    native = None if data is None else without_codes(Data(data), *missing)
    if said is None:
        used = {*pages, *row_groups, *_tuple(words["subgroups"], "subgroups=")}
        columns = tuple(name for name in people.by if name not in used)
    else:
        found = {*people.table.names, *(native.names if native else ())}
        columns = () if said is False else _columns(said, found.__contains__)
    columns = (*columns, *_in_columns(words))
    total = words["total"]
    if not isinstance(total, bool | str) or total == "":
        raise InputError(f'total=: write a label, total="All subjects", not {total!r}.')
    label = ("Total" if total is True else total) or None
    own = {
        "levels": levels, "labels": labels, "crossover": crossover, "usual": usual
    }  # fmt: skip
    whose = None
    if label is not None:
        places = [n for n in (*columns, *pages) if n not in WORDS]
        treatment = [n for n in people.by if n in places]
        first = [n for n in columns if n in people.table.names]
        whose = next(iter([*treatment, *first]), None)
        if whose is None:
            raise InputError(
                "total= adds all subjects beside the treatments, and no treatment "
                "stands in columns= or pages=."
            )
    asked = Asked(
        columns, pages, _tuple(words["subgroups"], "subgroups="), label, whose,
        chosen=said is not None,
    )  # fmt: skip
    cls = Table if is_study else _Single
    made = cls._of(
        people, native, asked,
        words["denominator"], own, row_groups, words["where"], words["per_subject"],
    )  # fmt: skip
    return made._with(
        _common=(common,), _codes=missing, _layout=words["layout"]
    )


class _Single(Table):
    """A table of one data frame, without ``ts.subject_data``."""

    _is_study = False


class _Finished(Table):
    """``ts.table()`` without data: all its rows come from ``add_numbers()``."""

    _is_study = False

    def _stop(self, step: str) -> NoReturn:
        raise InputError(
            f"{step}: ts.table() without data calculates nothing, so it takes only "
            ".add_numbers(). To calculate, give it the data: ts.table(data, id=...)."
        )

    def _variables(
        self, names: Sequence[Any], step: str, exact: bool = False
    ) -> tuple[str, ...]:
        self._stop(f"{step}()")

    def add_comparison(self, *_: Any, **__: Any) -> NoReturn:
        """Not here. A comparison needs the data, or comes as one of your numbers."""
        self._stop("add_comparison()")

    def add_all(self, *_: Any, **__: Any) -> NoReturn:
        """Not here. There are no columns to look at."""
        self._stop("add_all()")

    def add_missing(self, *_: Any, **__: Any) -> NoReturn:
        """Not here. Nobody knows the empty values of finished numbers."""
        self._stop("add_missing()")

    def add_denominator(self, *_: Any, **__: Any) -> NoReturn:
        """Not here. Finished numbers have their own denominators."""
        self._stop("add_denominator()")

    def _within(
        self, step: str, own: Own, label: Any = None, where: Rules = None
    ) -> tuple[Table, bool]:
        if step != "add_numbers":
            self._stop(f"{step}()")
        return super()._within(step, own, label, where)

    def _add(self, step: RowStep, call: Call | None = None) -> Table:
        if not step.given:
            self._stop("This step")
        return super()._add(step, call)

    @property
    def _part(self) -> Part:
        return self._parts[-1] if self._parts else self._stop("This step")

    def _for_numbers(self, data: Data, columns: tuple[str, ...]) -> Table:
        """The first frame gives the column headers, in its order."""
        if self._parts:
            return self
        for name in columns:
            data.need(name, "add_numbers(): columns=")
        asked = replace(self._asked, columns=(*columns, *self._asked.columns))
        words = {"levels": {name: Found(data.codes(name)[1]) for name in columns}}
        made = self._of(People(data), None, asked, WHOLE, words, (), None, None)
        own = ("_people", "_words", "_asked", "_parts")
        return self._with(**{name: getattr(made, name) for name in own})


def _finished_table(words: Mapping[str, Any]) -> Table:
    """``ts.table()``, or ``ts.table(stats_in_columns=True)``."""
    as_layout(words["layout"], "layout=")
    of_numbers = ("stats_in_columns", "layout")
    said = [k for k, v in words.items() if v and k not in of_numbers]
    _columns(words["columns"] or None, lambda _: False)
    columns = _in_columns(words)
    if said:
        raise InputError(
            f"table(): {said[0]}= needs data: ts.table(data, id=...). Without data the "
            "table takes finished numbers, and only stats_in_columns= and layout= can "
            'stand here. The columns come from .add_numbers(frame, columns="arm").'
        )
    asked = Asked(columns, (), (), None, None, finished=True)
    made = _Finished._of(None, None, asked, WHOLE, {}, (), None, None)
    return made._with(_layout=words["layout"])


@known_words
def table(
    data: IntoDataFrame | None = None,
    *,
    id: str | None = None,
    one_row_per_subject: bool = False,
    count_rows: bool = False,
    where: Rules = None,
    columns: str | Sequence[str] | bool | None = None,
    row_groups: Names = None,
    subgroups: Names = None,
    pages: Names = None,
    layout: Layout = "compact",
    stats_in_columns: bool = False,
    variables_in_columns: bool = False,
    total: bool | str = False,
    denominator: Denominator | None = None,
    denominator_by: str | None = None,
    per_subject: Mapping[str, Any] | None = None,
    count_stats: Any = None,
    summary_stats: Any = None,
    levels: Mapping[str, Any] | None = None,
    labels: Mapping[str, str] | None = None,
    na_values: Mapping[str, Any] | None = None,
    weight: str | None = None,
) -> Table:
    """Start a table of one data frame. The steps behind it add the rows.

    For a study with several data frames, `ts.subject_data` says once who is counted.

    Args:
        data: Data frame of pandas or Polars. Without it, the table takes numbers that
            somebody else calculated: ``ts.table().add_numbers(frame, ...)``. Then only
            ``stats_in_columns=`` and ``layout=`` can be written here.
        id: Who a row is: the variable with the subject, ``"USUBJID"``. N counts the
            subjects of ``data``. Adverse events hold only subjects with an event; for
            the percent of all subjects write
            ``ts.subject_data(subjects, id="USUBJID").table(events)``.
        one_row_per_subject: ``True`` in place of ``id``: each row of the data is
            another person. Nothing checks it: a person with two rows counts twice.
        count_rows: ``True`` in place of ``id``: the rows are counted, such as events,
            and not persons. N and 100 % are rows too, and a note says so.
        where: Uses only these records, ``{"TRTEMFL": "Y"}``. N does not change. The
            limit can stand in the same data, a number times a variable:
            ``{"AVAL": ">3*ANRHI"}``, also in ``levels=`` and ``rows=``. In a variable
            of dates, ``{"ASTDT": "2024-03-09"}`` is the whole day and ``"2024-03"`` the
            whole month. Text counts as a date if at least half of the different values
            are dates such as 2024-03-09, and one is a whole day.
        columns: Variables beside each other, the outer one first.
        row_groups: Variables with a name for each value above its rows, such as the
            visit.
        subgroups: Variables of the subjects, such as the sex. The rows repeat for all
            subjects and for each value.
        pages: Variables with a page for each value, or for each combination.
        layout: Where the names at the left stand. No number depends on it.

            - ``"compact"``: all in one column, each step down indented.
            - ``"tabular"``: each step in a column of its own, the first name on the
              line of its first row. Take it for visits, doses and grades.
            - ``{"AVISIT": "tabular"}``: only this variable of ``row_groups=`` has a
              column of its own.
        stats_in_columns: ``True``: each statistic has a column of its own, below each
            treatment, such as n and %.
        variables_in_columns: ``True``: each variable of ``.add_summary()`` has a column
            of its own.
        total: Adds a column with all subjects: ``True``, or its label.
        denominator: What 100 % is.

            - ``"column_n"``: all subjects of the column, also those without a record.
              This is the default.
            - ``"with_record"``: those with a record in this column and row group, also
              if the value is missing.
            - ``"with_value"``: those with a value. In a row with a condition: with a
              value in each variable of the condition.
            - ``"row_total"``: the subjects of the row, all treatments together. If
              another variable stands beside the treatment, within each treatment.
        denominator_by: A variable in place of a rule: 100 % is the subjects with the
            same value of it, such as the grade at baseline.
        per_subject: Chooses one value for each subject: ``{"AETOXGR": "highest"}``,
            ``"lowest"``, or for a text its values in a list, the lowest first. Or
            the names of all classes of ``levels`` in a list: the last one counts.
            ``None`` in this list is a missing value.
            ``"each"`` allows several. A condition on another variable in ``rows`` or
            ``where`` comes first, and the value is chosen from the rows that are left.
        count_stats: The statistics of every ``add_count`` without ``stats=``, such as
            ``"n (%) [events]"``. ``stats=`` of a step replaces them.
        summary_stats: The statistics of every ``add_summary`` without ``stats=``, such
            as ``["n", "mean (sd)"]``. In both words, a dictionary gives a variable its
            own: ``{"AGE": "median", "*": "mean (sd)"}``.
        levels: Order, names and classes of the values of a variable:
            ``{"SEX": {"Women": "F", "Men": "M"}}``. A class takes the conditions of
            ``where``: ``{"DOSE": {"None": 0, "Any dose": ">0"}}``. The name of another
            variable sorts by it: ``{"AVISIT": "AVISITN"}``. A star stands for any
            letters of the variable: ``{"LB*": ["LOW", "NORMAL", "HIGH"]}``.
        labels: Texts for your variables, ``{"AGE": "Age (years)"}``.
        na_values: Values that stand for a missing one, by variable:
            ``{"AGE": [999], "LB*": [-9]}``. They become empty before every ``where=``,
            and a note says how many.
        weight: The variable that says how many persons a row stands for, if the data
            are counted already: ``weight="count"``, in place of ``id``. Only whole
            numbers, for at most 5,000,000 persons.

    Returns:
        A `Table`. Add rows with ``.add_count()`` and ``.add_summary()``.

    Raises:
        InputError: A variable does not exist, or stands in two places.

    Examples:
        >>> import pandas as pd, tabsummary as ts
        >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "age": [61, 70, 58]})
        >>> table = ts.table(people, one_row_per_subject=True, columns="arm")
        >>> table.add_summary("age", stats="median")
        ───────────────────
               A       B
              N=2     N=1
             Median  Median
        ───────────────────
        age   65.5    58.0
        ───────────────────
    """
    words = {
        "where": where, "columns": columns, "row_groups": row_groups,
        "subgroups": subgroups, "pages": pages, "layout": layout,
        "stats_in_columns": stats_in_columns,
        "variables_in_columns": variables_in_columns, "total": total,
        "denominator": chosen_one(
            denominator, denominator_by, DENOMINATORS, "denominator"),
        "per_subject": per_subject,
        "count_stats": count_stats, "summary_stats": summary_stats,
    }  # fmt: skip
    if data is None:
        more = {"levels": levels, "labels": labels, "na_values": na_values,
                "weight": weight}  # fmt: skip
        who = {"id": id, "one_row_per_subject": one_row_per_subject,
               "count_rows": count_rows}  # fmt: skip
        return _finished_table({**who, **words, **more})
    need_dictionary(levels, "levels=", LEVELS)
    who = each_row_or_id(
        id, one_row_per_subject=one_row_per_subject, count_rows=count_rows
    )
    with_labels(labels, LABELS)
    check_codes(na_values)
    native = without_codes(Data(data, labels), na_values)
    usual: Mapping[str, Any] = {}
    if weight is not None:
        if who is not None:
            raise InputError(
                "weight=: each row stands for several persons, so nothing else says "
                "who a row is. Leave id=, one_row_per_subject= and count_rows= out."
            )
        native, usual = repeated(native, weight)
    elif who is None:
        raise InputError(
            'table(): say who a row is: id="id" names the variable with the subject. '
            "If there is none and each row is one person, write "
            "one_row_per_subject=True. To count rows and not persons, such as events, "
            "write count_rows=True: then N and 100 % are rows too."
        )
    people = People(native, id=person_column(who))
    if count_rows:
        people.counts_rows = True
    people.single = True
    return new_table(people, None, words, levels or {}, labels or {}, is_study=False,
                     usual=usual, missing=(None, na_values))  # fmt: skip


def study_table(
    study: SubjectData, data: IntoDataFrame | None, words: Mapping[str, Any],
    levels: Mapping[str, Any] | None, labels: Mapping[str, str] | None,
    na_values: Mapping[str, Any] | None,
) -> Table:  # fmt: skip
    """``SubjectData.table``."""
    need_dictionary(levels, "levels=", LEVELS)
    check_codes(na_values)
    check_not_of_subjects(na_values, study._data)
    own = study._options
    table = new_table(
        study._people, data, words, levels or {},
        with_labels(labels, LABELS, own["labels"]), bool(own.get("crossover")),
        usual=own["levels"], stats=own, missing=(own["na_values"], na_values),
    )  # fmt: skip
    chosen = tuple(own["where"] or ())
    return table._with(
        _plot_theme=study._plot_theme, _study_theme=study._study_theme,
        _chosen_by=chosen,
    )  # fmt: skip


__all__ = ["STATISTICS", "VARIABLES", "Table", "table"]
