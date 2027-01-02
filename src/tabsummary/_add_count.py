"""The rows of ``.add_count()``: how many subjects."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cached_property, partial
from typing import Any

import numpy as np

from ._adjust import listed
from ._arrange import (
    ACROSS,
    EVERYBODY,
    JUST_N,
    KNOWN,
    LIMIT,
    OF_VALUE,
    RECORD,
    SHARES,
    WHOLE,
    WORDS,
    Arranged,
    Body,
    Leaf,
    Line,
    Lost,
    Pairs,
    RowStep,
    Side,
    level_of,
    set_apart,
)  # fmt: skip
from ._board import Have
from ._cells import EMPTY, MISSING, Chosen, Records, unknown_risk
from ._compare import Source
from ._compared import units_from
from ._data import Codes, Mask, text_of
from ._errors import InputError, nearest
from ._explain import Behind, in_words
from ._groups import JOINED, SINGLE, Level, kinds_of, many, natural, spelled_apart
from ._order import last_of, least_of, least_text, top_notes
from ._package_words import SORT_RULES, Word, rule_instead
from ._rows_words import not_of_subject
from ._words import CUMULATIVE, Pattern, ci, joined_name, said_elsewhere
from ._yes_rows import KEY, missing_beside_yes, notes_of_missing


@dataclass(frozen=True)
class Count(RowStep):
    """``.add_count()``."""

    variables: tuple[str, ...]
    label: str | None
    stats: tuple[Pattern, ...]
    where: Mapping[str, Any] | None = None
    denominator: Word | str = WHOLE
    at_risk: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    """Who can have the event, by the text of the row. For all rows see ``risk``."""
    at_least: Any = None
    top: int | None = None
    sort: Word | str | None = None
    heading: str | bool = True
    among: Mapping[str, Any] | None = None
    """``where=`` of the step without the condition of this row: who counts as "with a
    record" has to meet it too."""
    above: bool = False
    """Is it the row above the values of a step, see ``everybody``?"""
    yes: str | None = None
    """The yes/no variable of this row, from a list in ``rows=``."""
    counts_all: bool = False
    """Has the row no condition of its own? Then it prints always, in its place."""
    together: Any = None
    """The `Together` of a call whose rows are chosen and sorted as one."""
    risk: Mapping[str, Any] | None = None
    """Who can have the event, for all rows of the call."""
    has_missing = True

    @cached_property
    def everybody(self) -> Count | None:
        """The row of ``rows=`` above the values, as the step that it could be.

        So its numbers are those of ``.add_count(rows=)`` alone. A limit and an order
        are about values, and it has none.
        """
        if self.label is None or not self.variables:
            return None
        return replace(self, variables=(), heading=True, above=True)

    @property
    def has_whole(self) -> bool:  # type: ignore[override]
        return self.has_percent

    @property
    def own_whole(self) -> bool:  # type: ignore[override]
        return self.denominator != WHOLE or bool(self.at_risk or self.risk)

    @property
    def by_value(self) -> bool:  # type: ignore[override]
        return bool(self.variables)

    @property
    def blocks(self) -> int:
        return 1 if self.variables else 0

    @property
    def kinds(self) -> frozenset[str]:  # type: ignore[override]
        return frozenset({"share", "table"} if self.variables else {"share"})

    def lines(self, body: Body, scope: Pairs) -> list[Line]:
        return self.within(body, scope).lines()

    def within(self, body: Body, scope: Pairs) -> _Counted:
        """Its rows in one section."""
        return _Counted(body, self, scope)

    def in_order(self, steps: Sequence[Any], body: Body, scope: Pairs) -> list[Count]:
        """The rows of ``rows=`` that print, chosen as the values of a variable are."""
        made = [one.within(body, scope) for one in steps]
        free = [x for x in made if not x.step.counts_all]
        if self.at_least is not None:
            made[0].note_least(self.together.rows("rows"))
            free = [x for x in free if x.is_frequent(())]
        if self.top is not None:
            free = made[0].most_frequent_rows(free)
        free.sort(key=lambda x: x.size(()))
        in_order, left = iter(free), {id(x) for x in free}
        return [
            x.step if x.step.counts_all else next(in_order).step
            for x in made
            if x.step.counts_all or id(x) in left
        ]

    def finish(self, table: Arranged) -> None:
        for page, text in notes_of_missing(table.kept):
            table.note(text, page=page)


@dataclass(frozen=True, eq=False)
class Together:
    """One call with several rows, and the text above them."""

    label: str | None

    def rows(self, text: str) -> str:
        """``text`` at the beginning of a note: "Diseases: rows ..."."""
        return f"{self.label}: {text}" if self.label else text[0].upper() + text[1:]


class _ByColumn(dict[str, float]):
    def __missing__(self, key: str) -> float:
        raise InputError(
            f"at_least=: there is no variable {key!r}. "
            + nearest(key, self, "The variables are")
        )


@dataclass(frozen=True)
class Facts:
    """What a function in ``at_least=`` gets: ``row.percent["Drug"]``."""

    label: str
    n: Mapping[str, float]
    percent: Mapping[str, float]


@dataclass(frozen=True)
class Condition:
    """A value of a variable: one row of ``add_count("AEBODSYS")``."""

    name: str
    label: str
    rows: Level
    kind: str = SINGLE


# ---- add_count


class _Counted:
    """The rows of one ``add_count()`` in one section."""

    kind = "count"
    """What ``.numbers`` calls them."""

    def __init__(self, body: Body, step: Count, scope: Pairs) -> None:
        self.body, self.step, self.scope = body, step, scope
        self.table, self.records = body.table, body.records
        splits = [body.table.subjects_only(leaf.splits) for leaf in body.leaves]
        self.groups = [
            pairs
            for pairs in dict.fromkeys(splits)
            if all(self.table.cut(self.records, *p).kind == SINGLE for p in pairs)
        ] or [()]
        """The treatments. A total takes no part in ``at_least=`` and ``sort=``."""
        self.hides = False
        """Does ``top=`` leave out a value?"""
        self.limit = ""
        """The note on ``at_least=``."""
        self.gone: list[str] = []
        """The variables with a class that ``at_least=`` leaves out with its terms."""
        self.only_events = {s.base for p in step.stats for s in p.slots} == {"events"}

    def lines(self) -> list[Line]:
        step = self.step
        if not step.variables:
            return [self._only_row()]
        above = step.everybody.lines(self.body, self.scope) if step.everybody else []
        if step.denominator == KNOWN and self.body.is_absent(
            step.variables[0], self.scope
        ):
            return above  # a change does not exist at baseline
        self._note_levels()
        if step.at_least is not None:
            term = self.records.label(step.variables[self._limited])
            self.note_least(f"{term}: rows" if len(step.variables) > 1 else "Rows")
        found = self._levels((), 0)
        self._note_gone()
        if above and len(step.variables) == 1:
            return [self._with_values(above[0], found)]
        below = self._below_heading(found)
        if above and below:
            below[0].gap = True  # each class is a block, and this row is none of them
        return [*above, *below]

    def _note_gone(self) -> None:
        """Behind the note on ``at_least=``, which it speaks of."""
        notes = self.table.notes
        behind = [i for i, one in enumerate(notes) if one == self.limit]
        for name in reversed(dict.fromkeys(self.gone)):
            text = f"{self.records.label(name)}: not shown without such a row."
            if text not in notes:
                notes.insert(behind[0] + 1, text)

    def _note_levels(self) -> None:
        """What ``levels=`` leaves out, among the records of this step."""
        step, records, rows = self.step, self.records, None
        if ("levels", id(step)) in self.body.kept:
            return  # each row group asks again
        self.body.kept["levels", id(step)] = True
        if step.where or step.risk:
            rows = records.kept & records.meets(step.where, "where=")
            risk = self._can_have(step.risk or {})
            rows &= np.append(risk, False)[records.subject]
        for name in step.variables:
            for text in records.notes_of(name, rows):
                self.table.note_about(name, text, self.table.at)

    def _only_row(self) -> Line:
        """The row of ``rows=``."""
        line = self._line(str(self.step.label), ())
        line.said = line.label
        if self.body.unsaid is None:
            line.label = self._named(line.label)
        self._find_missing(line.said)
        return line

    def _find_missing(self, label: str) -> None:
        """For the note on a list in ``rows=``: a missing value is not yes."""
        name, where = self.step.yes, self.step.where
        if name is None or where is None or self.step.denominator == KNOWN:
            return  # with NON_MISSING the note on 100 % says it
        found = self.table.kept.setdefault(KEY, {}).setdefault(self.body.page, {})
        if label not in found:
            at = self.body.chosen(self.body.page, None).at
            risk = self._risk(())
            found[label] = missing_beside_yes(self.records, where, name, at, risk)

    def _with_values(self, row: Line, found: list[Line]) -> Line:
        """The values below the row, which stands in place of their heading."""
        row.variable = self.step.variables[-1]
        if found:
            found[0].unseen = self._heading(found, empty=False)
        row.below += found
        return row

    def _below_heading(self, found: list[Line]) -> list[Line]:
        """The values below the name of their variable, if this table needs it."""
        variable = self.step.variables[-1]
        empty = self.table.shows_missing and self._is_empty(variable)
        named = self.body.headed or isinstance(self.step.heading, str)
        if not empty and not (named and found):
            return found
        head = self._heading(found, empty)
        alone = not empty and not head.said
        if isinstance(self.step.heading, str) and self.table.sets_apart:
            set_apart(found)
        (found[0] if alone else head).variable = variable
        if not alone:
            return [head]
        found[0].unseen = head
        if self.body.unsaid is None:
            for line in found:
                line.said, line.label = line.said or line.label, self._named(line.label)
        return found

    def _heading(self, found: list[Line], empty: bool) -> Line:
        label = self.step.line(self.records)
        if empty:  # its number of empty values needs a name
            label = self.step.name(self.records)
        head = Line(self._named(label), kind="heading", said=label, below=found)
        head.source = replace(self._source_of_levels(), hides=self.hides)
        return head

    def _named(self, label: str) -> str:
        """The text with what the cells show, if no other place says it."""
        stats, table = self.step.stats, self.table
        if table.across or len(stats) > 1 or stats[0].listed:
            return label
        level = level_of(stats[0])
        if table.same is not None:
            return said_elsewhere(label, stats[0], level)
        if label.lower() == stats[0].label(level).lower():
            return label
        return joined_name(label, stats[0], level)

    def _is_empty(self, variable: str) -> bool:
        """Has nobody a value? Then ``add_missing()`` still says how many have none."""
        here = self.body.chosen(self.scope, self.step.where).at
        known = self.records.codes(variable)[0][here] >= 0
        return bool(len(here) and not known.any())

    # ---- which rows

    def _levels(self, above: tuple[Condition, ...], depth: int) -> list[Line]:
        """The rows of a variable, with those of the next one below them."""
        name = self.step.variables[depth]
        limited = self._limited
        last = depth == len(self.step.variables) - 1
        shown: list[tuple[Condition, list[Line]]] = []
        for one in self._conditions(name, above):
            path = (*above, one)
            always = self._always(name, one, above)
            if not always and not any(self._n(path, g) for g in self._all_groups):
                self._note_not_at_risk(one.label, path)
                continue
            if one.kind == EMPTY and (
                self.step.denominator == KNOWN or self.table.shows_missing
            ):
                continue
            inner = not last and self._applies(self.step.variables[depth + 1], path)
            below = self._levels(path, depth + 1) if inner else []
            if self.step.at_least is not None and depth <= limited:
                by_inner = inner and depth < limited
                if not (below if by_inner else self.is_frequent(path)):
                    if by_inner and not callable(self.step.at_least):
                        self.gone.append(name)
                    continue
            shown.append((one, below))
        self._check_once(name, above, [one for one, _ in shown])
        if self.step.top is not None and depth == limited:
            shown = self._most_frequent(shown, above)
        if name in self._sorted:
            shown.sort(key=lambda pair: self._weight(pair[0], (*above, pair[0])))
        out: list[Line] = []
        before: list[Condition] = []
        for one, below in shown:
            before.append(one)
            line = self._line(one.label, (*above, one), [*before])
            line.below += below
            line.kind = "level" if last else "outer"
            line.kind = "missing" if one.kind == EMPTY else line.kind
            line.at = name, one.label
            out.append(line)
        return out

    def _applies(self, name: str, above: tuple[Condition, ...]) -> bool:
        """Has anybody on the page with the value above a value of this variable?

        The reason why somebody stopped says nothing about those who completed. If the
        page has nobody with the value above, the whole table says it. A row for the
        empty value that the user wrote in levels= prints always.
        """
        levels = self.records.levels_of(name)
        if self.records.is_listed(name) and any(one.hits[-1] for one in levels):
            return True
        known = self.records.codes(name)[0] >= 0
        for scope in (self.body.page, ()):
            at = self._chosen(above, (), scope, where=None).at
            if len(at):
                return bool(known[at].any())
        return True

    @cached_property
    def _sorted(self) -> Sequence[str]:
        """The variables that ``sort=`` puts in order.

        Grades below a term keep their own order. If all variables have one, the user
        means the last.
        """
        names = self.step.variables
        return [x for x in names if not self.records.is_ordered(x)] or names[-1:]

    @property
    def _limited(self) -> int:
        """The variable that ``at_least=`` limits: the term, not its highest grade."""
        ranks = self.records.ranks
        names = self.step.variables
        own = [i for i, name in enumerate(names) if ranks.get(name) is None]
        return own[-1] if own else len(names) - 1

    @property
    def _all_groups(self) -> list[Pairs]:
        """Every column of subjects, also the total."""
        return [
            *dict.fromkeys(self.table.subjects_only(x.splits) for x in self.body.leaves)
        ]

    def _conditions(
        self, name: str, above: tuple[Condition, ...]
    ) -> Iterator[Condition]:
        codes = self.records.codes(name, "add_count()")[0]
        at = self._chosen(above).at
        here = np.unique(codes[at])
        listed = self.records.prints_all(name)
        subject = self.records.of_subject(name)
        levels = self.records.levels_of(name)
        split = dict(self.scope).get(name)  # the page of the women has no row of men
        for one, (kind, _) in zip(levels, kinds_of(levels), strict=True):
            if split not in (None, one.label):
                continue
            if listed or subject or one.hits[here].any():
                yield Condition(name, one.label, one, kind)
        if split in (None, MISSING) and not any(one.hits[-1] for one in levels):
            empty = self.records.no_value(name)
            here = self.body.chosen((), self.step.where).at if subject else at
            if empty[here].any():
                yield Condition(name, empty.label, empty, EMPTY)

    def _always(self, name: str, one: Condition, above: Sequence[Condition]) -> bool:
        """Does this row print without a subject too?"""
        records = self.records
        if one.kind == EMPTY and not records.of_subject(name):
            return False
        if above and records.of_subject(name):  # a country stands in its region only
            rows = np.flatnonzero(records.kept)
            for cond in (one, *above):
                rows = rows[cond.rows[rows]]
            return len(rows) > 0
        if records.prints_all(name):
            return True
        return records.of_subject(name) and not self.step.where

    def is_frequent(self, path: tuple[Condition, ...]) -> bool:
        least = self.step.at_least
        n = {_name(g): self._n(path, g) for g in self.groups}
        whole = {_name(g): self._base(path, g) for g in self.groups}
        if callable(least):
            share = {k: 100 * v / whole[k] if whole[k] else 0.0 for k, v in n.items()}
            try:
                label = path[-1].label if path else str(self.step.label)
                facts = Facts(label, _ByColumn(n), _ByColumn(share))
                return bool(least(facts))
            except (AttributeError, TypeError) as error:
                raise InputError(
                    f"at_least=: your function stopped: {error}. A row has row.label, "
                    'row.n["Drug"] and row.percent["Drug"].'
                ) from error
        found = least_of(least)
        assert found is not None
        limit, percent = found
        if percent:
            if self.step.denominator == ACROSS:
                # Of the row, one group always has many percent, also with one event.
                whole = {
                    _name(g): len(self._can(path, self._everybody(g)))
                    for g in self.groups
                }
            return any(whole[k] and 100 * n[k] >= limit * whole[k] for k in n)
        return any(v >= limit for v in n.values())

    def note_least(self, rows: str) -> None:
        """``rows``: which rows have the limit, at the beginning of the note."""
        least = self.step.at_least
        if callable(least):
            self.table.note("Only some of the rows are shown.")
            return
        where = " in any group" if self.groups != [()] else ""
        if self.step.denominator == ACROSS and isinstance(least, str):
            where = f" of N{where}"
        self.limit = f"{rows} with at least {least_text(least)}{where} are shown."
        self.table.note(self.limit)

    def _most_frequent(
        self, shown: list[tuple[Condition, list[Line]]], above: tuple[Condition, ...]
    ) -> list[tuple[Condition, list[Line]]]:
        """The first ``top`` values, and those as frequent as the last of them.

        The missing values and a value that joins others are not counted among them.
        """
        top = self.step.top
        assert top is not None
        often = {
            id(one): sum(self._often((*above, one), g) for g in self.groups)
            for one, _ in shown
            if one.kind == SINGLE
        }
        if len(often) <= top:
            return shown
        self.hides = True
        last = last_of(often.values(), top)
        kept = [pair for pair in shown if often.get(id(pair[0]), last) >= last]
        names = self.step.variables[: self._limited + 1]
        *outer, term = map(self.records.label, names)
        more = sum(id(one) in often for one, _ in kept) > top
        for text in top_notes(term, top, outer[-1] if outer else None, more):
            self.table.note(text)
        return kept

    def most_frequent_rows(self, rows: list[_Counted]) -> list[_Counted]:
        """The same for the rows that the user wrote."""
        top, together = self.step.top, self.step.together
        assert top is not None
        if len(rows) <= top:
            return rows
        often = [sum(x._often((), g) for g in x.groups) for x in rows]
        last = last_of(often, top)
        which = f"{top} most frequent rows are" if top > 1 else "most frequent row is"
        self.table.note(f"{together.rows(f'only the {which}')} shown.")
        kept = [x for x, count in zip(rows, often, strict=True) if count >= last]
        if len(kept) > top:
            text = together.rows("rows as frequent as the last are shown too.")
            self.table.note(text)
        return kept

    def _weight(self, one: Condition, path: tuple[Condition, ...]) -> Any:
        """The place of a row. Python keeps the order of equal ones."""
        return one.kind == EMPTY, self.size(path)

    def size(self, path: tuple[Condition, ...]) -> Any:
        """What ``sort=`` orders by: the largest number first, or A to Z."""
        sort = self.step.sort
        if sort is None:
            return 0
        if sort == Word.ALPHABETICAL:
            return natural(path[-1].label if path else self.step.label)
        if sort == Word.EVENTS:
            self._check_events(f"sort={sort}")
            return -sum(len(self._rows(path, g)) for g in self.groups)
        if sort == Word.FREQUENCY:
            return -sum(self._often(path, g) for g in self.groups)
        assert isinstance(sort, str)
        return -self._often(path, self._group_named(sort))

    def _often(self, path: tuple[Condition, ...], splits: Pairs) -> int:
        """What ``sort=`` compares: what the reader sees, subjects or events."""
        if self.only_events:
            return len(self._rows(path, splits))
        return self._n(path, splits)

    def _group_named(self, label: str) -> Pairs:
        exact = [g for g in self._all_groups if label == _name(g)]
        found = exact or [g for g in self._all_groups if g and label == g[-1][1]]
        if len(found) == 1:
            return found[0]
        if found:
            some = " or ".join(repr(_name(g)) for g in found[:3])
            raise InputError(
                f"sort_by=: {label!r} stands below several headers. Write one of "
                f"them: {some}."
            )
        raise InputError(
            f"sort_by=: no column has the name {label!r}. "
            + (
                rule_instead(label, SORT_RULES, "sort")
                or nearest(label, map(_name, self._all_groups), "The columns are")
            )
        )

    # ---- numbers

    def _chosen(
        self, path: Sequence[Condition], splits: Pairs = (),
        scope: Pairs | None = None, *, where: Any = ...,
    ) -> Chosen:  # fmt: skip
        """``where``: the filter for the 100 % of the row, without its condition."""
        pairs = (self.scope if scope is None else scope) + splits
        where = self.step.where if where is ... else where
        key = ("path", id(self.step), pairs, tuple(id(c) for c in path), id(where))
        kept = self.body.kept
        if key not in kept:
            found = self.body.chosen(pairs, where)
            ranked = False
            for one in path:  # below the highest grade only its own records count
                found = found.then(one.rows) if ranked else found.with_class(
                    one.name).and_(one.name, one.rows)  # fmt: skip
                ranked |= self.records.ranks.get(one.name) is not None
            kept[key] = found, path  # the path stays, so that its id is not used again
        out: Chosen = kept[key][0]
        return out

    def _subjects(self, path: Sequence[Condition], splits: Pairs) -> Any:
        """The subjects of a cell, only those at risk."""
        found = self._chosen(path, splits).subjects
        risk = self._risk(path)
        return found if risk is None else found[risk[found]]

    def _n(self, path: Sequence[Condition], splits: Pairs) -> int:
        return len(self._subjects(path, splits))

    def _without_ranked(self, pairs: Pairs) -> Pairs:
        """100 % is no matter of the highest grade: it is chosen in each row again."""
        ranks = self.records.ranks
        return tuple(p for p in pairs if ranks.get(p[0]) is None)

    def _base(self, path: Sequence[Condition], splits: Pairs) -> int:
        """The number of subjects that is 100 %."""
        return len(self._whole(path, splits))

    def _everybody(self, splits: Pairs, path: Sequence[Condition] = ()) -> Codes:
        """The subjects of a column on this page, in this section.

        ``path``: only those who stand in these rows, also without a record.
        """
        pairs, kept = self.table.subjects_only(self.scope + splits), self.table.kept
        rows = self._own_of_subjects(path)
        key = ("everybody", id(self.records.people), pairs, rows)
        if key not in kept:  # each row of the table asks again
            who = self.table.who(pairs) & self._who_in(rows)
            kept[key] = np.unique(self.records.people.subject[who])
        found: Codes = kept[key]
        return found

    def _own_of_subjects(self, path: Sequence[Condition]) -> Pairs:
        """The rows above and this one that say who somebody is, such as the sex."""
        table = self.table
        return tuple((x.name, x.label) for x in path if table.is_subject(x.name))

    def _who_in(self, rows: Pairs) -> Mask:
        """The rows of the subject data with these values."""
        out = np.ones(self.records.table.count, bool)
        for name, label in rows:
            out &= self.records.cuts(name, "denominator_by=")[label].who
        return out

    def _whole(self, path: Sequence[Condition], splits: Pairs) -> Codes:
        """The subjects that are 100 %, only those at risk."""
        return self._can(path, self._whole_of(path, splits))

    def _can(self, path: Sequence[Condition], found: Codes) -> Codes:
        """Those of ``found`` at risk."""
        risk = self._risk(path)
        return found if risk is None else found[risk[found]]

    def _whole_of(self, path: Sequence[Condition], splits: Pairs) -> Codes:
        of, table = self.step.denominator, self.table
        pairs = self.scope + splits
        if of == WHOLE:
            return self._everybody(splits)
        if of == RECORD:
            return self.body.chosen(
                self._without_ranked(pairs), self.step.among
            ).subjects
        if of == KNOWN:
            scope, own = map(self._without_ranked, (self.scope, splits))
            wants = {path[-1].name: None} if path else self.step.where or {}
            found = self._chosen(
                (), own, scope, where=self.step.where if path else None
            )
            # those of the condition, if the row counts no column
            for name, want in wants.items():
                if name in self.records.ranks:
                    found = found.without(self.records.without_limit(name, want))
                found = found.with_class(name)
                found = found.and_(name, self.records.knows(name, want))
            return found.subjects
        subjects = table.subjects_only(splits)
        if of == ACROSS:
            return self._chosen(path, table.row_total(splits)).subjects
        assert isinstance(of, str)
        names = [one.name for one in path]
        if path and of in self.step.variables:  # a class above it is its own 100 %
            above = path[: names.index(of) + 1] if of in names else path
            if table.is_subject(of):  # those without a record too
                return self._everybody(splits, above)
            return self._chosen(above, subjects, where=self.step.among).subjects
        if table.is_subject(of):
            who = table.who(table.subjects_only(self._up_to(of, splits)))
            return np.unique(self.records.people.subject[who])
        return self.body.chosen(self._visit(of, splits), self.step.among).subjects

    def _visit(self, of: str, splits: Pairs) -> Pairs:
        """The page, row group and column of ``denominator_by="AVISIT"``.

        A visit stays inside its test, and does not look at what divides it again. A
        treatment or a sex always stays, because it says whose percentage it is.
        """
        pairs = self._without_ranked(self.scope + splits)
        at = next((i for i, (name, _) in enumerate(pairs) if name == of), -1)
        return tuple(
            p for i, p in enumerate(pairs) if i <= at or self.table.is_subject(p[0])
        )

    def _up_to(self, of: str, splits: Pairs) -> Pairs:
        """Page, row group and column of ``denominator_by="SEX"``, and what is outside.

        A row group of the women stays inside its treatment.
        """
        outside, inside = ([name for name, _ in p] for p in (self.scope, splits))
        if of in inside:
            return self.scope + splits[: inside.index(of) + 1]
        if of not in outside:  # the rows of all subjects above the subgroups
            return self.scope + splits
        scope = self.scope[: outside.index(of) + 1]
        return scope if of in self.records.people.by else scope + splits

    def _line(
        self, label: str, path: tuple[Condition, ...], before: Sequence[Condition] = ()
    ) -> Line:
        """One row. ``before``: the values above it and its own, for "cumulative n"."""
        line = Line(label)
        self._note_risk(label, path)
        empty = bool(path) and self.step.denominator == KNOWN
        empty = empty and not path[-1].rows.hits[:-1].any() and path[-1].rows.hits[-1]
        if any("events" in p.names for p in self.step.stats):
            self._check_events()
        cells = {}
        within = self._within(path)

        def cell(p: Pattern, leaf: Leaf) -> str:
            subjects = self._subjects(path, leaf.splits)
            base = self._base(path, leaf.whole or leaf.splits)
            if leaf.is_whole:
                return str(base) if p.has(("percent",)) and not empty else ""
            cells[leaf] = subjects
            have = _share(len(subjects), base, p)
            rows = self._rows(path, leaf.splits)
            have.values["events"] = len(rows)
            self._more(have, p, rows, path, leaf)
            if p.has(CUMULATIVE):
                self._add_cumulative(have, path[:-1], before, leaf.splits, base)
            if empty and "n" not in p.names:
                return ""
            if empty:
                p = JUST_N
            if base == 0 and "N" in p.names and "percent" in p.names:
                have.values["percent"] = "-"
            self._note_interval(p)
            said = {label, *map(self.records.label, self.step.variables)}
            self.body.board.look = self.body.look_of(
                self.step, said, self.scope, p,
                tuple((one.name, one.label) for one in path),
            )  # fmt: skip
            return self.body.board.write(
                p, have, kind=self.kind,
                column=path[-1].name if path else None, level=label,
                within=within, group=leaf.key,
            )  # fmt: skip

        out = self.body.with_statistics(
            line, self.step.stats, cell, lambda _: "",
            lambda leaf: self._behind(path, leaf, before),
            lambda stats: self._source(label, path, stats),
        )  # fmt: skip
        self._check_columns(cells)
        self.table.note(self.records.picked)
        for text in self._not_chosen():
            self.table.note(text, page=self.body.page)
        self._note_base()
        return out

    def _within(self, path: Sequence[Condition]) -> str:
        """The row group and the rows above, for ``.numbers``."""
        outer = [f"{one.name} = {one.label}" for one in path[:-1]]
        return ", ".join([*filter(None, [self.body.section]), *outer])

    def _more(
        self, have: Have, p: Pattern, rows: Any, path: Sequence[Condition], leaf: Leaf
    ) -> None:  # fmt: skip
        """More numbers for a cell, from a step that builds on this one."""

    def _add_cumulative(
        self, have: Have, above: tuple[Condition, ...], rows: Sequence[Condition],
        splits: Pairs, base: int,
    ) -> None:  # fmt: skip
        """The subjects of this row and all rows above it, each counted once."""
        found = [self._subjects((*above, one), splits) for one in rows]
        count = len(np.unique(np.concatenate(found)))
        have.values["cumulative n"] = count
        have.values["cumulative percent"] = 100 * count / base if base else None
        have.parts = {"cumulative percent": (count, base)}

    def _rows(self, path: Sequence[Condition], splits: Pairs) -> Any:
        """The records of a cell, only those of subjects at risk."""
        rows, risk = self._chosen(path, splits).rows, self._risk(path)
        return rows if risk is None else rows[risk[self.records.subject[rows]]]

    def _note_risk(self, label: str, path: Sequence[Condition]) -> None:
        if self.step.risk:
            self._note_risk_of_step(path)
        if label not in self.step.at_risk:  # the row above says it for those below
            return
        self.table.note(text := self._risk_in_words(label), page=self.body.page)
        self.table.of_row[text] = self._alike(label, path)
        self._note_not_at_risk(label, path)

    def _risk_in_words(self, label: str) -> str:
        said = ", ".join(in_words(self.step.at_risk[label], self.records))
        if not any(p.has(("percent", "N")) for p in self.step.stats):
            return f"{label}: only the subjects at risk are counted ({said})."
        what = "is the" if self.step.denominator == WHOLE else "holds only"
        return f"{label}: 100 % {what} subjects at risk ({said})."

    def _note_risk_of_step(self, path: Sequence[Condition]) -> None:
        """What 100 % is, and who has a row without being at risk."""
        assert self.step.risk is not None
        said = ", ".join(in_words(self.step.risk, self.records))
        if not self.step.has_percent:
            self.table.note(f"Only the subjects at risk are counted ({said}).")
        else:
            what = "is" if self.step.denominator == WHOLE else "holds only"
            self.table.note(f"{SHARES}100 % {what} the subjects at risk ({said}).")
        if self.records.own and path:
            return  # each subject has a sex, and the women are no mistake

        def text(n: int) -> str:
            who = f"{many(n, 'subject')} with one of these rows"
            return f"{who} {_is(n)} not at risk ({said}) and {_is(n)} not counted."

        key = id(self.step.risk), self.body.page  # one note for the whole call
        self._lose(key, text, [], self._can_have(self.step.risk), path)

    def _note_not_at_risk(self, label: str, path: Sequence[Condition]) -> None:
        """Name them also if the row does not print, because nobody else has it."""
        if self.step.risk:
            self._note_risk_of_step(path)
        risk = self._risk(path[-1:])
        if risk is None or label not in self.step.at_risk:
            return
        page, above = self.body.page, self._risk_in_words(label)
        why = ", ".join(in_words(self.step.at_risk[label], self.records))

        def text(n: int) -> str:
            says = page in (self.table.on.get(above) or ())  # the row prints
            rule = "" if says else f" ({why})"
            who = f"{label}: {many(n, 'subject')} with it"
            return f"{who} {_is(n)} not at risk{rule} and {_is(n)} not counted."

        key = id(self.step), label, page
        self._lose(key, text, self._alike(label, path), risk, path)

    def _lose(
        self, key: Any, text: Callable[[int], str],
        rows: list[tuple[Any, RowStep]], risk: Mask, path: Sequence[Condition],
    ) -> None:  # fmt: skip
        """Who has this row without being at risk."""
        table, found = self.table, self._chosen(path).subjects
        lost = Lost(self.body.page, text, [*table.at], rows)
        who = table.lost.setdefault(key, lost).who
        who |= {*found[~risk[found]].tolist()}

    def _alike(
        self, label: str, path: Sequence[Condition]
    ) -> list[tuple[Any, RowStep]]:
        """All steps that can have a row of this name, also without its rule."""
        variable = path[-1].name if path else None
        return [
            (part, step)
            for part in self.table.parts
            for step in part.steps
            if variable in step.variables or step.label == label
        ]

    def _risk(self, path: Sequence[Condition]) -> Mask | None:
        """The subjects who can have the event of this row at all.

        Who cannot have an event of a class cannot have one of its terms either.
        """
        limits = self._limits(path)
        if not limits:
            return None
        key = ("risk", id(self.step), tuple(limits))
        if key not in self.body.kept:
            own = [self._can_have(rules) for rules in limits.values()]
            self.body.kept[key] = np.logical_and.reduce(own)
        found: Mask = self.body.kept[key]
        return found

    def _limits(self, path: Sequence[Condition]) -> dict[str | None, Mapping[str, Any]]:
        """What ``at_risk=`` says about this row and the rows above it.

        ``None``: about all rows.
        """
        step, said = self.step, self.step.at_risk
        above = [str(step.label)] if len(step.variables) < 2 else []
        labels = [*above, *(one.label for one in path)]
        every = {None: step.risk} if step.risk else {}
        return every | {label: said[label] for label in labels if label in said}

    def _can_have(self, rules: Mapping[str, Any]) -> Mask:
        table, people = self.records.table, self.records.people
        for name in rules:
            if not self.records.of_subject(name):
                raise InputError(not_of_subject(name))
            for text in spelled_apart(
                table.codes(name), table.label(name), np.ones(table.count, bool),
                "subject", partial(table.where, {name: rules[name]}), people.subject,
            ):  # fmt: skip
                self.table.note(text)
        for text in unknown_risk(people, rules):
            self.table.note(text)
        out = np.zeros(people.count, bool)
        out[people.subject[table.where(rules, "at_risk=")]] = True
        return out

    def _behind(
        self, path: tuple[Condition, ...], leaf: Leaf, before: Sequence[Condition]
    ) -> Behind:
        """For ``.explain()``."""
        if leaf.whole is not None:
            who = np.isin(self.records.subject, self._whole(path, leaf.whole))
            leaf = replace(leaf, splits=leaf.whole)
            said = tuple(self._whole_in_words(path, leaf))
            return Behind(said, self.records, np.flatnonzero(who & self.records.kept))
        found, count = self._rows(path, leaf.splits), self._n(path, leaf.splits)
        values = [(one.name, one.label) for one in path]
        where = self.body.where_in_words(
            self.scope + leaf.splits, self.step.where, *values
        )
        rows = "" if self.records.own else f" with {many(len(found), 'record')}"
        text = f"Counts {many(count, 'subject')}{rows}"
        lines = [f"{text}: {where}." if where else f"{text}."]
        for name, rank in self.records.ranks.items():
            if rank is not None:
                name = self.records.label(name)
                lines.append(f"Each subject has one value of {name}, see per_subject=.")
        lines += self._whole_in_words(path, leaf)
        lines += self._unknown(path, leaf)
        if len(before) > 1 and any(p.has(CUMULATIVE) for p in self.step.stats):
            lines.append(f"Cumulative: this row and {len(before) - 1} above it.")
        return Behind(tuple(lines), self.records, found)

    def _unknown(self, path: tuple[Condition, ...], leaf: Leaf) -> Iterator[str]:
        """Who is in the 100 %, but has no value for the condition of the row."""
        if self.step.denominator == KNOWN:
            return
        who, records = self._everybody(leaf.splits, path), self.records
        for name in (self.step.where or ()) if records.own else ():
            empty = records.people.subject[records.table.codes(name)[0] < 0]
            if (count := len(np.intersect1d(who, empty))) and count < len(who):
                yield (
                    f"{many(count, 'subject')} of the 100 % without a value of "
                    f"{records.label(name)}."
                )

    def _whole_in_words(self, path: tuple[Condition, ...], leaf: Leaf) -> list[str]:
        """What the count is divided by."""
        base = many(self._base(path, leaf.splits), "subject")
        limits = self._limits(path)
        said = {k: f"({'; '.join(in_words(v, self.records))})" for k, v in
                limits.items()}  # fmt: skip
        of = " and ".join(f"{k} {v}" for k, v in said.items() if k is not None)
        parts = [said.get(None, ""), f"of {of}" if of else ""]
        only = f", only those at risk {' and '.join(filter(None, parts))}"
        only = only if limits else ""
        return [f"100 % is {base}: {self._base_in_words(path=path)}{only}."]

    # ---- for a comparison

    def _source(
        self, label: str, path: tuple[Condition, ...], stats: Sequence[Pattern]
    ) -> Source | None:
        """Who has this row, and who is 100 %, in each group."""
        if not any(p.has(("n", "percent")) for p in stats):
            return None  # events are no subjects
        if path and path[-1].kind == EMPTY:
            return None

        def counted(side: Side) -> tuple[Codes, Any, None]:
            who = self._whole(path, side.splits)
            if (
                self.step.denominator == ACROSS
                and side.names[0]
                not in dict(self.table.row_total(side.splits)).values()
            ):
                who = self._everybody(side.splits)  # 100 % holds all treatments there
            return who, np.isin(who, self._subjects(path, side.splits)), None

        def of(side: Side) -> tuple[int, int]:
            who, hit, _ = counted(side)
            return int(hit.sum()), len(who)

        return Source(
            "share", of, path[-1].name if path else None, label, self._within(path),
            names=tuple(name for p in stats for name in p.names),
            units=lambda sides: units_from(self.body, sides, counted, self._records_of),
            label=self.records.label(path[-1].name) if path else label,
            above=self.step.above,
        )  # fmt: skip

    def _source_of_levels(self) -> Source:
        """The number of subjects with each value of the first variable."""
        name = self.step.variables[0]
        every = [*self._conditions(name, ())]
        levels = [one for one in every if one.kind == SINGLE]
        wide = [one for one in every if one.kind == JOINED]

        def counted(side: Side) -> tuple[Codes, Any, None]:
            found = [self._subjects((one,), side.splits) for one in levels]
            place = np.repeat(np.arange(len(found)), [len(own) for own in found])
            return np.concatenate([np.zeros(0, int), *found]), place, None

        def of(side: Side) -> list[int]:
            return [self._n((one,), side.splits) for one in levels]

        def outside(side: Side) -> tuple[int, str]:
            known = counted(side)[0]
            for one in wide:
                own = self._subjects((one,), side.splits)
                if left := len(np.setdiff1d(own, known)):
                    return left, one.label
            return 0, ""

        return Source(
            "table", of, name, None, self.body.section,
            units=lambda sides: units_from(self.body, sides, counted, self._records_of),
            levels=tuple(one.rows.mask for one in levels), outside=outside,
            label=self.records.label(name),
        )  # fmt: skip

    def _records_of(self, side: Side) -> Any:
        """All records of a group here, also those that are not counted."""
        return self.body.chosen(self.scope + side.splits, self.step.among).rows

    # ---- checks and notes

    def _check_events(self, word: str = 'stats=: "events"') -> None:
        for name, rank in self.records.ranks.items():
            if rank is not None:
                raise InputError(
                    f"{word} counts all records, but per_subject= keeps one "
                    f"value of {name} for each subject. Write a step for the "
                    f'events with per_subject={{{name!r}: "each"}}.'
                )

    def _check_columns(self, cells: Mapping[Leaf, Any]) -> None:
        """A subject in the columns of grade 1 and grade 3 would count twice."""
        for name in self.table.asked.columns:
            if name in (*WORDS, *self.records.ranks) or self.table.is_subject(name):
                continue
            beside: dict[Any, list[Any]] = {}
            for leaf, subjects in cells.items():
                if self.table.cut(self.records, *_pair(leaf, name)).kind == SINGLE:
                    rest = tuple(p for p in leaf.splits if p[0] != name)
                    beside.setdefault((rest, leaf.statistic), []).append(subjects)
            for own in beside.values():
                together = np.concatenate(own)
                if len(np.unique(together)) < len(together):
                    self._stop_twice(name, "columns", together)

    def _check_once(
        self, name: str, above: tuple[Condition, ...], shown: Sequence[Condition]
    ) -> None:
        if name in self.records.ranks or self.records.of_subject(name):
            return
        single = [one for one in shown if one.kind == SINGLE]
        for pairs in self._all_groups:
            found = [self._chosen((*above, one), pairs).subjects for one in single]
            together = np.concatenate(found) if found else np.zeros(0, int)
            if len(np.unique(together)) == len(together):
                continue
            if self.records.has_order(name):
                self._stop_twice(name, "rows", together)
            if any(p.has(("n", "percent")) for p in self.step.stats):
                self.table.note(
                    "Each subject is counted once in each row and can be in more than "
                    "one row."
                )
            return

    def _stop_twice(self, name: str, where: str, subjects: Any) -> None:
        ids, often = np.unique(subjects, return_counts=True)
        people, records = self.records.people, self.records
        count = int((often > 1).sum())
        who = int(ids[often.argmax()])
        shown = (
            f"subject {people.table.codes(people.id)[1][who]!r}" if people.id else ""
        )
        raise InputError(
            f"{name}: {many(count, 'subject')} would stand in several {where}, for "
            f"example {shown}. For a grade, count each subject once: per_subject="
            f"{{{name!r}: {_order_of(records, name)}. For a visit, where a "
            f"subject belongs in several {where}, write per_subject="
            f'{{{name!r}: "each"}}.'
        )

    def _not_chosen(self) -> list[str | None]:
        """Who has a missing value, or one in a higher class, beside the chosen one."""
        ranks, rows = self.records.ranks, self.step.variables
        ranked = (i for i, name in enumerate(rows) if ranks.get(name) is not None)
        places = (*self.scope, *(p for leaf in self.body.leaves for p in leaf.splits))
        each = [name for name, _ in self._without_ranked(places)]
        each += rows[: next(ranked, 0)]  # with inside= it is chosen in each row
        names = dict.fromkeys(n for n in each if not self.table.is_subject(n))
        key, kept = ("also empty", id(self.step), *names), self.body.kept
        if key not in kept:  # each row of the table asks again
            at = self.body.chosen(self.body.page, self.step.where).at
            kept[key] = [self.records.also_empty(at, [*names])]
            used = {*rows, *(name for name, _ in places)}
            if any(ranks.get(name) is not None for name in used):
                kept[key].append(self.records.higher_class(at, [*names]))
        found: list[str | None] = kept[key]
        return found

    def _note_base(self) -> None:
        of = self.step.denominator
        if not self.step.has_percent:
            return
        if of == WHOLE:
            counted = "records" if self.records.counts_records else "subjects"
            self.body.board.percent_of_n = counted
            return
        text, short = (
            f"{SHARES}100 % is {self._base_in_words(short)}." for short in (False, True)
        )
        self.table.note(text, short)
        one_row = of == KNOWN and not self.step.variables and text == short
        if one_row and LIMIT not in text:
            plain = f"{SHARES}100 % is the subjects with a value{self._same('in')}."
            self.table.of_value[text] = plain

    def _base_in_words(
        self, short: bool = False, path: Sequence[Condition] = ()
    ) -> str:
        """``short``: without the conditions, if the label of the rows says them.

        ``path``: of this row only.
        """
        of = self.step.denominator
        if of == WHOLE:
            return self._everybody_in_words()
        if of == KNOWN and not self.step.variables:
            wants = self.step.where or {}
            own = [x for x in wants if x not in self._dividing] or wants
            said = " and ".join(map(self.records.label, own))
            rules = self._rules_in_words(None, short)
            limited = any(self.records.lacks_limit(*one) for one in wants.items())
            return f"{OF_VALUE} {said}{LIMIT * limited}{self._same('in')}{rules}"
        if of in (RECORD, KNOWN):
            where = self.step.among if of == RECORD else self.step.where
            rules = self._rules_in_words(where, short)
            if of == RECORD and self.records.counts_records:
                section = " and row group" if self._row_groups else ""
                return f"the records of this column{section}{rules}"
            if of == RECORD:
                return f"the subjects with a record{self._same('of')}{rules}"
            limited = any(map(self.records.lacks_limit, self.step.variables))
            what = f"value{LIMIT * limited}{self._same('in')}"
            return f"the subjects with a {what}{rules}"
        if of == ACROSS:
            return f"the total of the row {self._total_in_words()}"
        assert isinstance(of, str)
        names = self._names_of_base(of, path)
        if not names:
            return self._everybody_in_words()
        label = {x: self.records.label(x).strip() or x for x in names}
        rows = " or ".join(label.pop(x) for x in names if x in self.step.variables)
        said = listed([*label.values(), *([rows] if rows else [])])
        if all(map(self.table.is_subject, names)):
            return f"the subjects with the same {said}"
        rules = self._rules_in_words(self.step.among, short)
        if rows and self.step.where and self.step.among is None:
            what = " and ".join(in_words(self.step.where, self.records))
            what = "the condition in the label above the rows" if short else what
            rules += f", with or without {what}"
        return f"the subjects with a record of the same {said}{rules}"

    def _everybody_in_words(self) -> str:
        within = self.table.subjects_only(self._row_groups)
        places = ["column", "page", *(["row group"] if within else [])]
        return f"all subjects of this {listed(places)}"

    @property
    def _row_groups(self) -> Pairs:
        """The row groups of these rows, without a subgroup."""
        start = len(self.body.page)
        return self.scope[start : start + len(self.body.nested)]

    @property
    def _dividing(self) -> list[str]:
        """What divides the 100 % beside the treatments.

        The row groups, and a visit that has columns. Each page is a table of its own.
        """
        columns = [p for p in self._first_splits if not self.table.is_subject(p[0])]
        return [x for x, _ in self._without_ranked((*self._row_groups, *columns))]

    def _same(self, word: str) -> str:
        names = [self.records.label(x).strip() or x for x in self._dividing]
        return f" {word} the same {listed(names)}" if names else ""

    def _says_itself(self, name: str) -> bool:
        """Does a row group or a column with this value say what a filter says?"""
        kinds = (kind for kind, _ in kinds_of(self.records.levels_of(name)))
        return name in self._dividing and JOINED not in kinds

    def _rules_in_words(self, where: Mapping[str, Any] | None, short: bool) -> str:
        """Which records can be among the 100 %.

        ``where``: the filter of the step. One that chose the records before the step
        looked at them is part of every 100 %. That of the table is named only if other
        rows have none or another one.
        """
        part = self.body.part
        rules = self.table.filter_of(part, self.step)
        if part.own.data is None:
            rules |= part.own.where or {}
        rules |= where or {}
        rules = {k: v for k, v in rules.items() if not self._says_itself(k)}
        said = "; ".join(in_words(rules, self.records))
        if not said:
            return ""
        return " for the label above the rows" if short else f" ({said})"

    @property
    def _first_splits(self) -> Pairs:
        return next(x.splits for x in self.body.leaves if not x.is_whole)

    def _total_in_words(self) -> str:
        """Do the percentages of a row add up in each treatment, or over all?"""
        table, splits = self.table, self._first_splits
        within = [table.first.label(name) for name, _ in table.row_total(splits)]
        if within:
            return f"within each {' and '.join(within)}"
        over = [self.records.label(name) for name, _ in splits]
        return f"over all values of {' and '.join(over)}" if over else "of the table"

    def _names_of_base(self, of: str, path: Sequence[Condition]) -> list[str]:
        """The row groups too: a visit stays in its test, and women in a treatment.

        The rows above ``of`` are their own 100 %. Without a name it is every subject.
        """
        inside, splits = self._row_groups, self._first_splits
        if of in (rows := self.step.variables):
            rows, is_subject = rows[: rows.index(of) + 1], self.table.is_subject
            if path:
                rows = rows[: len(path)][-1:]
            if is_subject(of):
                inside = self.table.subjects_only(inside)
                rows = tuple(filter(is_subject, rows))
            around = [p[0] for p in inside if p[0] not in rows]
            return [*around, *rows] if rows else []
        if self.table.is_subject(of):
            inside, kept = self.table.subjects_only(inside), self._up_to(of, splits)
        else:
            kept = self._visit(of, splits)
        return [*(p[0] for p in inside if p[0] != of and p in kept), of]

    def _note_interval(self, p: Pattern) -> None:
        if any(slot.name.startswith("percent ci") for slot in p.slots):
            from .stat.shares import SHARE_INTERVALS

            method = SHARE_INTERVALS[p.method or "wilson"][0]
            self.table.note(f"{ci(level_of(p))} for percentages: {method}.")


def _is(count: int) -> str:
    return "is" if count == 1 else "are"


def _pair(leaf: Leaf, name: str) -> tuple[str, str]:
    return next(p for p in leaf.splits if p[0] == name)


def _name(pairs: Pairs) -> str:
    return " | ".join(label for _, label in pairs) or EVERYBODY


def _order_of(records: Records, name: str) -> str:
    """What to write for a grade: ``"highest"``, or for a text its values.

    The user must write the order: from A to Z, "High" stands below "Low".
    """
    values = records.codes(name)[1]
    if records.knows_order(name):
        return '"highest"}'
    shown = sorted(map(text_of, values), key=natural)
    return (
        "[...]}, with all values in your order, the lowest first. From A to Z they are "
        + ", ".join(map(repr, shown[:8]))
    )


def _share(count: int, denominator: int, p: Pattern) -> Have:
    """n, N and percent, and its interval if the cell shows it."""
    values: dict[str, Any] = {
        "n": count, "N": denominator,
        "percent": 100 * count / denominator if denominator else None,
    }  # fmt: skip
    methods = {}
    if denominator and any(slot.name.startswith("percent ci") for slot in p.slots):
        from .stat.shares import SHARE_INTERVALS, proportion

        method = p.method or "wilson"
        found = proportion(count, denominator, method, level_of(p))
        assert found.conf_low is not None and found.conf_high is not None
        values["percent ci"] = (100 * found.conf_low, 100 * found.conf_high)
        methods = {"percent ci": SHARE_INTERVALS[method][0]}
    return Have(values, count, denominator, methods=methods, confidence=level_of(p))
