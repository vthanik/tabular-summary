"""``ts.subject_data``: say once who the subjects are and how they are grouped."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import copy
from typing import TYPE_CHECKING, Any, Literal, Self

import numpy as np
from narwhals.stable.v2.typing import IntoDataFrame

from ._ask import Ask, ask
from ._cells import Records, _said
from ._common_stats import check_common, stats_of
from ._data import Data
from ._errors import InputError, nearest, need_dictionary, with_labels
from ._groups import Level, People, levels_of, unfit, values_by_level
from ._missing import (
    check_codes,
    check_found,
    columns_used,
    note_on_codes,
    without_codes,
)
from ._package_words import DENOMINATORS, Denominator, chosen_one, each_row_or_id
from ._patterns import spread
from ._table import (
    LABELS,
    LEVELS,
    Layout,
    Table,
    known_words,
    person_column,
    study_table,
)

if TYPE_CHECKING:
    from tabreport import Report, Theme

    from .plot._parts import Say
    from .plot._subjects import SubjectPlots

_GROUPS = ("by", "levels", "total")


def _values(table: Data, name: str, level: Level) -> list[Any]:
    """The values of the data that this level stands for."""
    values = table.codes(name)[1]
    return [value for value, hit in zip(values, level.hits, strict=False) if hit]


class SubjectData:
    """The subjects of a study, for its tables and figures: see `ts.subject_data`."""

    _plot_theme: tuple[Say, ...] | None = None
    """What ``.plot_theme()`` and ``.theme()`` say, for all figures."""
    _figure_theme: Any = None
    """The theme of ``.plot_theme()``. It lies on top of that of the study."""
    _study_theme: Theme | None = None
    """``.theme()``, for all tables, listings and figures."""
    _call: Mapping[str, Any] | None = None
    """All words of a figure, which name the variables that it uses."""

    def __init__(self, data: Data, options: Mapping[str, Any]) -> None:
        self._data, self._options = data, dict(options)
        # A value that nobody has stops here.
        data.strict = {k: _said(v) for k, v in (options.get("levels") or {}).items()}
        self._people = self._groups_of({}, None)
        data.strict = None
        self._check_rows()
        self._known: dict[str, Any] = {}
        """For one page of several: the categories of all subjects."""

    def _check_rows(self) -> None:
        """One row for each subject, in a crossover also for each treatment."""
        people = self._people
        if not self._options.get("crossover"):
            people.check_one_row()
            return
        if not people.by:
            raise InputError(
                "crossover=True: name the treatment with by=, because each subject has "
                "one row for each treatment."
            )
        codes = [people.subject, *(people.table.codes(name)[0] for name in people.by)]
        if len(np.unique(np.stack(codes), axis=1).T) < people.table.count:
            raise InputError(
                "crossover=True: the data must have one row for each subject and "
                f"{' and '.join(people.by)}, but some have more."
            )

    @known_words
    def table(
        self,
        data: IntoDataFrame | None = None,
        *,
        where: Mapping[str, Any] | None = None,
        columns: str | Sequence[str] | bool | None = None,
        row_groups: str | Sequence[str] | None = None,
        subgroups: str | Sequence[str] | None = None,
        pages: str | Sequence[str] | None = None,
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
    ) -> Table:
        """Start a table of these subjects. The steps behind it add the rows.

        Without ``columns``, the treatment of ``by`` stands beside each other. All words
        are explained at `ts.table`.

        Args:
            data: Records such as adverse events or visits, joined through ``id``.
                Without it, the table is about the subject data themselves.
            where: Uses only these records. To count other subjects in N, write
                ``where`` in `ts.subject_data`.
            columns: Variables beside each other, the outer one first.
            row_groups: Variables with a name for each value above its rows.
            subgroups: Variables of the subjects whose values repeat the rows.
            pages: Variables with a page for each value, or for each combination.
            layout: ``"compact"``: all names at the left in one column, each step down
                indented. ``"tabular"``: each step in a column of its own.
            stats_in_columns: ``True``: each statistic has a column of its own.
            variables_in_columns: ``True``: each numeric variable has one.
            total: Adds a column with all subjects: ``True``, or its label.
            denominator: What 100 % is: ``"column_n"``, all subjects of the column
                (default), ``"with_record"``, ``"with_value"`` or ``"row_total"``.
            denominator_by: A variable in its place: 100 % is the subjects with the same
                value of it.
            per_subject: Chooses one value for each subject.
            count_stats: The statistics of every ``add_count`` without ``stats=``, such
                as ``"n (%) [events]"``. It replaces that of the subject data.
            summary_stats: The statistics of every ``add_summary`` without ``stats=``,
                such as ``["n", "mean (sd)"]``.
            levels: Order, names and classes of the values of a variable.
            labels: Texts for your variables.
            na_values: Values of these records that stand for a missing one, by
                variable: ``{"AVAL": [999]}``. Those of the subjects stand in
                `ts.subject_data`.

        Returns:
            A `Table`. Add rows with ``.add_count()`` and ``.add_summary()``.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"id": [1, 2, 3], "arm": ["A", "A", "B"]})
            >>> events = pd.DataFrame({"id": [1, 1, 3], "term": ["Rash"] * 3})
            >>> study = ts.subject_data(people, id="id", by="arm")
            >>> study.table(events).add_count("term")
            ───────────────────────
                     A         B
                    N=2       N=1
            term   n (%)     n (%)
            ───────────────────────
            Rash  1 (50.0)  1 (100)
            ───────────────────────
        """
        if data is not None:
            self._need_id("table")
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
        return study_table(self, data, words, levels, labels, na_values)

    @property
    def n(self) -> int:
        """The number of subjects, for a title: ``f"Placebo (N = {placebo.n})"``.

        One number for all subjects, also with ``by``.
        """
        return self._people.count

    def __counts__(self, columns: Mapping[str, Any]) -> int:
        """N for a label of a finished table: ``tr.Report(...)`` with ``n=safety``.

        ``columns``: the label, with the name ``"by"``, and the values of the page.
        """
        own, people = self._options, self._people
        records = Records(
            people, None, levels=own["levels"], labels=own["labels"],
            crossover=bool(own.get("crossover")),
        )  # fmt: skip
        who = np.ones(people.table.count, bool)
        for name, value in columns.items():
            if name == "by" and not people.by:
                raise InputError(
                    "the subject data have no by=, so nobody knows the treatments."
                )
            who &= records.who(people.by[0] if name == "by" else name, value)
        return records.persons(who)

    def _part(self, where: Mapping[str, Any]) -> SubjectData:
        """These subjects, with the groups and categories of all subjects."""
        table, options = self._people.table, self._options
        known = {
            name: values_by_level(table, name)
            for name in table.names
            if name not in where
            and not (table.is_number(name) and name not in self._people.by)
            and not table.is_date(name)
            and not table.is_yes_no(name)
        }  # fmt: skip
        groups = {name: known[name] for name in self._people.by if name in known}
        levels = {**groups, **(options["levels"] or {})}
        for name in {*self._people.by} & {*where}:  # its own group only
            labels = [
                x.label for x in levels_of(table, name, options["levels"])
                if {*map(str, _values(table, name, x))} & {*map(str, where[name])}
            ]  # fmt: skip
            levels[name] = {labels[0]: where[name]} if len(labels) == 1 else where[name]
        new = SubjectData(
            self._data,
            options
            | {
                "where": {**(options["where"] or {}), **where},
                "levels": levels,
            },
        )
        new._plot_theme, new._call = self._plot_theme, self._call
        new._study_theme = self._study_theme
        new._known = {**self._known, **known}
        return new

    def _groups_of(
        self, own: Mapping[str, Any], where: Any, data: Data | None = None
    ) -> People:
        said = {k: own.get(k, self._options[k]) for k in _GROUPS}
        people = People(
            data or self._data, id=self._options["id"], where=self._options["where"],
            also=where, **said,
        )  # fmt: skip
        people.before = getattr(self, "_people", None)
        if people.table is not self._data:  # a value of another subject is no mistake
            people.table.other = self._data
        return people

    def _called(self, words: Mapping[str, Any]) -> SubjectData:
        """The same subjects, for a figure with these words."""
        new = copy(self)
        new._call = words
        return new

    def _question(self, name: str, data: Any, said: Mapping[str, Any]) -> Ask:
        """The data, the subjects and the groups of a figure.

        ``said``: the words of the call, without those that say nothing.
        """
        options = dict(said)
        codes = self._options["na_values"]
        where, id = options.pop("where", None), options.pop("id", None)
        own = {k: options.pop(k) for k in _GROUPS if k in options}
        if not own.get("levels", True):  # None and {} say nothing new
            del own["levels"]
        levels = own.get("levels")
        if levels is not None and not isinstance(levels, Mapping):
            raise InputError('levels=: write {"sex": ["female", "male"]}.')
        if levels:
            own["levels"] = {**(self._options["levels"] or {}), **levels}
        if data is None and self._known:  # a page prints the categories of all
            own["levels"] = {
                **self._known, **(self._options["levels"] or {}), **(levels or {}),
            }  # fmt: skip
        labels = options.pop("labels", None)
        if data is None:
            if id is not None:
                raise InputError(
                    f"{name}(): id= names the subject in another data frame. Give that "
                    f"data frame first, {name}(data, ...), or leave id= out."
                )
            people = self._people
            if own or where or labels:
                base = Data(self._data, {**self._data.labels, **(labels or {})})
                people = self._groups_of(own, where, base)
            table = people.table
        else:
            self._need_id(name)
            table = without_codes(Data(data), codes)
            table.labels = {
                **self._data.labels, **table.labels,
                **(self._options["labels"] or {}), **(labels or {}),
            }  # fmt: skip
            self._check_names(table, id, own, where)
            table.other = self._data
            table = table.chosen(where)
            people = self._groups_of(own, None) if own else self._people
            people = people.named(labels) if labels else people
        if table.emptied:
            used = columns_used(name, table, self._call, self._options["where"],
                                people.by)  # fmt: skip
            same, people, table = table is people.table, copy(people), copy(table)
            table.emptied = {one: table.emptied[one] for one in used}
            people.table = table if same else people.table
            people.notes = [*people.notes, *note_on_codes(table)]
        return ask(name, table, people, id=id, levels=levels, **options)

    def _need_id(self, name: str) -> None:
        """Records of another data frame need a subject."""
        if self._people.id is None:
            raise InputError(
                f"{name}(): the subject data have one_row_per_subject=True, so nobody "
                "knows whose records these are. Name the variable with the subject in "
                'ts.subject_data(), id="id". Both data frames must have it.'
            )

    def _check_names(
        self, table: Data, id: Any, own: Mapping[str, Any], where: Any
    ) -> None:
        """A variable can be in the other of the two tables. Then say so."""
        subject = self._options["id"]
        if id is None and subject not in table.names:
            raise InputError(
                f"id=: this table has no variable {subject!r}. If the subject has "
                'another name here, write it: id="...". '
                + nearest(subject, table.names, "The variables are")
            )
        by = own.get("by") or ()
        for name in [by] if isinstance(by, str) else by:
            if name in table.names and name not in self._data.names:
                raise InputError(
                    f"by=: {name!r} is only in this table. The groups come from the "
                    "table of the subjects, so that subjects without a row here count "
                    f"too. Name a variable of that table, or add {name!r} to it, with "
                    "one value for each subject. If a subject had several, as in a "
                    "crossover study, give ts.subject_data() one row for each subject "
                    f"and {name!r}, with crossover=True."
                )
        for name in where if isinstance(where, Mapping) else ():
            if name in self._data.names and name not in table.names:
                raise InputError(
                    f"where=: {name!r} is a variable of the subjects, and this where= "
                    "picks rows of the other table. To pick subjects, write it in "
                    f"ts.subject_data(..., where={{{name!r}: {where[name]!r}}})."
                )

    @property
    def plot(self) -> SubjectPlots:
        """Figures of these subjects: ``safety.plot.waterfall(adtr, "PCHG")``."""
        from .plot._subjects import SubjectPlots

        return SubjectPlots(self)

    @known_words
    def listing(
        self,
        data: IntoDataFrame | None = None,
        *,
        columns: str | Sequence[str | Sequence[str]] | None = None,
        where: Mapping[str, Any] | None = None,
        row_groups: str | Sequence[str | Sequence[str]] | None = None,
        pages: str | Sequence[str] | None = None,
        layout: Layout = "tabular",
        levels: Mapping[str, Any] | None = None,
        labels: Mapping[str, str] | None = None,
    ) -> Report:
        """List the records of these subjects, one line for each. Nothing is counted.

        Each record is joined with the data of its subject, so a variable can come from
        both. The names of the variables and the values print as in ``.table()``. Pages
        and row groups stand in the order of their values, or in that of ``levels=``,
        and an empty value comes last. Within them the lines keep the order of your
        data.

        Records of subjects that ``where=`` of ``ts.subject_data`` leaves out do not
        print, and a footnote counts them. Decimals print as the data have them, so
        round a calculated variable first.

        Args:
            data: Records such as adverse events, joined through ``id``. Without it,
                the listing has one line for each row of the subject data.
            columns: The columns that print, from left to right. A list in the list is
                one column with several variables below each other:
                ``[["class", "term"], "day"]``.
            where: Prints only these records, ``{"AESER": "Y"}``. Here a variable of the
                subjects works too, because a listing has no N.
            row_groups: Variables whose values print once, each in a column of its own
                at the left. A list in the list is one column, as in ``columns=``.
            pages: Variables with a page for each value, or for each combination.
            layout: ``"tabular"``: each row group has a column of its own.
                ``"compact"``: it has a line above its rows. A dictionary says it for
                one variable, ``{"SITEID": "compact"}``.
            levels: Order and names of the values of a variable, as in ``.table()``.
            labels: Texts for your variables.

        Returns:
            A ``tabreport.Report``. It has the steps for the title, the footnotes and
            the look, and ``.save()``.

        Raises:
            InputError: A variable does not exist, or stands in two places.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"id": [1, 2], "age": [54, 61]})
            >>> events = pd.DataFrame({
            ...     "id": [1, 1, 2], "term": ["Rash", "Cough", "Rash"],
            ...     "serious": ["N", "Y", "Y"],
            ... })
            >>> study = ts.subject_data(people, id="id", labels={"age": "Age"})
            >>> study.listing(
            ...     events, columns=["id", "age", "term"], where={"serious": "Y"})
            ──────────────
            id  Age  term
            ──────────────
            1   54   Cough
            2   61   Rash
            ──────────────
        """
        from ._listing import listing

        if data is not None:
            self._need_id("listing")
        places = {"columns": columns, "row_groups": row_groups, "pages": pages}
        return listing(self, data, places, where, levels, labels, layout)

    def theme(self, theme: Theme | Literal["clinical", "journal", "fda"]) -> Self:
        """Give all tables, listings and figures of the study one look.

        Write it once, in place of ``.theme(ours)`` behind each table. What a table
        does not have is skipped, such as the decimals of a mean.

        Args:
            theme: ``"clinical"``, ``"journal"``, ``"fda"`` (the safety guide of the
                FDA), or a ``tabreport.Theme`` with your fonts, decimals, footnotes and
                names of statistics. ``.theme()`` and the other steps of a table or a
                figure lie on top of it. A figure prints its footnotes too, and its page
                header only in a report, ``tr.Report(figure)``. A second ``.theme()`` of
                the study replaces the first one.

        Returns:
            The same subjects, with this look.

        Raises:
            InputError: The theme names a statistic that does not exist, or nearly the
                name of a treatment.

        Examples:
            >>> import pandas as pd, tabreport as tr, tabsummary as ts
            >>> people = pd.DataFrame({"arm": ["A", "A", "B"], "age": [61, 70, 58]})
            >>> ours = tr.Theme().precision(mean=".2f").add_footnote("Draft.")
            >>> study = ts.subject_data(people, one_row_per_subject=True, by="arm")
            >>> study = study.theme(ours)
            >>> study.table().add_summary("age", stats="mean")
            ─────────────────
                   A      B
                  N=2    N=1
                 Mean   Mean
            ─────────────────
            age  65.50  58.00
            ─────────────────
            Draft.
        """
        from ._study_theme import checked
        from .plot._theme import of_the_study

        names = self._treatments
        ours = checked(theme, stats_of(self._options), names, self._data.names)
        own = self._figure_theme
        said, below = (ours, None) if own is None else (own, ours)
        look = of_the_study(self._plot_theme or (), said, None, names, below)
        return self._copy(_study_theme=ours, _plot_theme=look)

    def plot_theme(
        self, theme: Any = None, *, colors: Mapping[str, str] | None = None
    ) -> Self:
        """Give all figures of the study one look, and each treatment its color.

        It lies on top of ``.theme()``, in any order of the two.

        Args:
            theme: As in ``.theme(...)`` of a figure: ``"clinical"``, ``"journal"``,
                ``"fda"`` or a theme of your own. What a figure itself says lies on top,
                and its own ``.theme(...)`` takes the place of this one.
            colors: A color for each treatment,
                ``colors={"Placebo": "gray", "Drug": "#1D4E9E"}``. A figure without one
                of them leaves it out. A treatment that you do not name keeps its color.

        Returns:
            The same subjects. Their figures, and the figures of their tables, have
            this look.

        Raises:
            InputError: There is no such theme, treatment or color.

        Examples:
            >>> import pandas as pd, tabsummary as ts
            >>> people = pd.DataFrame({"id": [1, 2, 3], "age": [54, 61, 47]})
            >>> study = ts.subject_data(people, id="id").plot_theme("journal")
            >>> plot = study.plot.boxplot("age")
        """
        from .plot._theme import of_the_study

        names = self._treatments
        ours = self._study_theme
        look = of_the_study(self._plot_theme or (), theme, colors, names, ours)
        own = self._figure_theme if theme is None else theme
        return self._copy(_plot_theme=look, _figure_theme=own)

    @property
    def _treatments(self) -> list[str]:
        people = self._people
        return [", ".join(g.names) for g in people.groups] if people.by else []

    def _copy(self, **changes: Any) -> Self:
        new = object.__new__(type(self))
        new.__dict__.update(self.__dict__ | changes)
        return new

    def __repr__(self) -> str:
        people = self._people
        parts = [f"{people.count} subject{'s' * (people.count != 1)}"]
        if people.by:
            groups = ", ".join(f"{g.key} (N = {g.count})" for g in people.groups)
            parts.append(f"by {' and '.join(people.by)}: {groups}")
        return "\n".join(parts)


def subject_data(
    data: IntoDataFrame,
    *,
    id: str | None = None,
    one_row_per_subject: bool = False,
    by: str | Sequence[str] | None = None,
    where: Mapping[str, Any] | None = None,
    levels: Mapping[str, Any] | None = None,
    labels: Mapping[str, str] | None = None,
    count_stats: Any = None,
    summary_stats: Any = None,
    na_values: Mapping[str, Any] | None = None,
    crossover: bool = False,
) -> SubjectData:
    """Define the subjects of a study once, for all of its tables and figures.

    ``.table()`` starts a table and ``.plot`` a figure. Both know the subjects, the
    groups and N. Data frames of events and visits are joined through ``id``.

    Args:
        data: Data frame with one row for each subject, such as ``adsl``. It must
            contain every subject of the study, also those without an event or a visit,
            because N and the percentages are based on it. Two rows for the same subject
            raise an error.
        id: Variable that identifies the subject, for example ``id="USUBJID"``. The
            other data frames are joined on this variable.
        one_row_per_subject: ``True`` in place of ``id``, if no variable identifies the
            subject: each row is another person. Then no other data frame can be joined.
        by: Variable that defines the groups, for example the treatment. Each of its
            values becomes a column of the table, with N in its label.
        where: Selects the subjects, for example the safety population, with
            ``where={"SAFFL": "Y"}``. Only these subjects count in N, and only their
            events and visits are used.
        levels: Order and names of the values of a variable, for the groups and for
            every other variable of the subjects. For example
            ``{"TRT01A": ["Placebo", "Low Dose", "High Dose"]}``. The name of another
            variable sorts by it: ``{"TRT01A": "TRT01AN"}``. A class of several values
            can stand beside them:
            ``{"DOSE": {"Low": "Low", "High": "High", "Any": ["Low", "High"]}}``.
        labels: Labels for your variables, for example
            ``labels={"AGE": "Age (years)"}``. They apply to all tables, also to
            variables of events and visits. Names that a table does not use are ignored.
            A label in the call of a table takes precedence.
        count_stats: The statistics of every ``add_count`` without ``stats=``, in all
            tables: ``"n (%) [events]"``. The table can replace them, and ``stats=`` of
            a step too.
        summary_stats: The same for every ``add_summary``, ``["n", "mean (sd)"]``. In
            both words, a dictionary gives a variable its own statistics:
            ``{"AGE": "median", "*": "mean (sd)"}``.
        na_values: Values that stand for a missing one, by variable:
            ``{"AGE": [999], "LB*": [-9]}``. A star stands for any letters. They become
            empty before every ``where=``, in all tables and figures, and in other data
            with the same variable. A note says how many.
        crossover: ``True`` if a subject gets several treatments. Then the data have one
            row for each subject and treatment, and a subject counts in each of them.

    Returns:
        A `SubjectData` object with ``.table()``, ``.plot`` and ``.n``.

    Raises:
        InputError: A variable does not exist, or a subject has two rows.

    Examples:
        >>> import pandas as pd, tabsummary as ts
        >>> people = pd.DataFrame(
        ...     {"id": [1, 2, 3], "arm": ["A", "A", "B"], "age": [61, 70, 58]}
        ... )
        >>> effects = pd.DataFrame({"id": [1, 1, 3], "effect": ["Rash"] * 3})
        >>> subjects = ts.subject_data(people, id="id", by="arm")
        >>> subjects.table(effects).add_count("effect")
        ─────────────────────────
                   A         B
                  N=2       N=1
        effect   n (%)     n (%)
        ─────────────────────────
        Rash    1 (50.0)  1 (100)
        ─────────────────────────
    """
    who = each_row_or_id(id, one_row_per_subject=one_row_per_subject)
    if who is None:
        raise InputError(
            'subject_data(): say who a row is: id="id" names the variable with '
            "the subject. If there is none, write one_row_per_subject=True."
        )
    need_dictionary(levels, "levels=", LEVELS)
    with_labels(labels, LABELS)
    check_codes(na_values)
    table = without_codes(Data(data, labels), na_values)
    check_found(na_values, [table])
    common = {"count_stats": count_stats, "summary_stats": summary_stats}
    check_common(common)
    every = spread(levels or {}, table.names, "levels=") or levels
    for _, text in unfit(levels, every or {}, [table]):
        raise InputError(text)
    options = {
        "id": person_column(who), "by": by, "where": where, "levels": every,
        "total": False, "labels": labels, "crossover": crossover,
        "na_values": na_values,
        **common,
    }  # fmt: skip
    return SubjectData(table, options)
