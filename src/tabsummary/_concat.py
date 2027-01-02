"""``ts.concat()``: small tables below each other, as one table."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

import narwhals.stable.v2 as nw

from ._arrange import Part
from ._errors import InputError
from ._groups import many
from ._own_words import equal
from ._patterns import spread
from ._rows_words import written
from ._table import Table

EXAMPLE = '{"Baseline": table.add_summary("age"), "Events": events.add_count("term")}'
Block = tuple[str, Table]


def concat(tables: Mapping[str, Table] | Sequence[Table]) -> Table:
    """Put small tables below each other, as one table with a line above each of them.

    Use it for a line above several steps, and for blocks with other data. Each block is
    a table with its own steps. All of them have the same subjects and the same columns.
    For a line above one step write ``label=`` in the step.

    Args:
        tables: A dictionary with the text above each block, ``{"Baseline": one,
            "Adverse events": other}``. An empty text prints no line. Or a list of
            tables, without any text. The blocks stand in this order.

    Returns:
        A `Table` with the rows of all blocks. Title, footnotes, look, comparisons and
        ``.save()`` come after it, once for the whole table. No rows can follow: write
        them as a block.

    Raises:
        InputError: A block has other subjects, other treatments or other columns than
            the first one, a study with another theme, a title or a footnote of its
            own, or no rows.

    Examples:
        >>> import pandas as pd, tabsummary as ts
        >>> people = pd.DataFrame({"id": [1, 2], "age": [61, 70], "sex": ["F", "M"]})
        >>> events = pd.DataFrame({"id": [1, 1], "term": ["Rash", "Cough"]})
        >>> study = ts.subject_data(people, id="id")
        >>> ts.concat({
        ...     "Baseline": study.table().add_summary("age", stats="mean")
        ...         .add_count("sex"),
        ...     "Adverse events": study.table(events).add_count("term", label=False),
        ... })
        ──────────────────────
                        N=2
        ──────────────────────
        Baseline
          age, mean  65.5
        <BLANKLINE>
          sex, n (%)
            F         1 (50.0)
            M         1 (50.0)
        <BLANKLINE>
        Adverse events, n (%)
          Cough       1 (50.0)
          Rash        1 (50.0)
        ──────────────────────
        Each subject is counted once in each row and can be in more than one
        row.
    """
    blocks = _blocks(tables)
    first = blocks[0][1]
    parts: list[Part] = []
    place = 0
    for i, (text, one) in enumerate(blocks):
        name = _name(text, i)
        _check_alone(one, name)
        _check_same(one, first, name, _name(blocks[0][0], 0))
        own = [part for part in one._parts if part.steps]
        if text and one._is_concat:
            _check_no_lines(own, name)
        parts += _below(own, text, name, place + 1)
        place = max(part.place for part in parts)
    first._asked.check_columns([step for part in parts for step in part.steps])
    start = replace(first._parts[0], steps=(), calls=(), heading=None, place=0)
    return first._with(
        _parts=(start, *parts), _is_concat=True, _layout=_layout(blocks),
        _heard=set().union(*(one._heard for _, one in blocks)),
        _common=tuple(dict.fromkeys(x for _, one in blocks for x in one._common)),
        _used=frozenset().union(*(one._used for _, one in blocks)),
    )  # fmt: skip


def _blocks(tables: Any) -> list[Block]:
    """The text and the table of each block. A list has no texts."""
    if isinstance(tables, Table) or not isinstance(tables, Mapping | list | tuple):
        raise InputError(
            f"concat(): write a dictionary with the text above each table, {EXAMPLE}, "
            "or a list of tables."
        )
    if not tables:
        raise InputError(f"concat(): there is no table. Write for example {EXAMPLE}.")
    found = tables.items() if isinstance(tables, Mapping) else (("", x) for x in tables)
    out: list[Block] = []
    for i, (text, one) in enumerate(found):
        if not isinstance(text, str):
            raise InputError(
                f"concat(): the text above a table is a text, not {text!r}. "
                'For a table without a line write an empty one, "".'
            )
        if not isinstance(one, Table):
            more = "Write .table() and the steps behind it. " * hasattr(one, "table")
            raise InputError(
                f"concat(): {_name(text, i)} is no table, but a {type(one).__name__}. "
                f"{more}A block is a table with its steps, "
                'safety.table().add_summary("age").'
            )
        out.append((text.strip() and text, one))
    return out


def _name(text: str, i: int) -> str:
    """How a message names a block."""
    return f"the block {text!r}" if text else f"block {i + 1}"


def _check_alone(one: Table, name: str) -> None:
    """A block has rows, and nothing that belongs to the whole table."""
    if one._asked.finished:
        raise InputError(
            f"concat(): {name} holds finished numbers without the subjects, so nobody "
            "can compare its N. Add them to a table with data: "
            ".table().add_numbers(frame, ...)."
        )
    if not any(part.steps for part in one._parts):
        raise InputError(
            f'concat(): {name} has no rows. Add some, for example .add_summary("age").'
        )
    if steps := one._steps_of_the_whole():
        raise InputError(
            f"concat(): {name} has .{steps[0]}(), and this belongs to the whole table. "
            f"Write it after ts.concat: ts.concat({{...}}).{steps[0]}(...)."
        )


def _check_no_lines(own: list[Part], name: str) -> None:
    """A block that ``ts.concat()`` made has the texts of its own blocks."""
    texts = dict.fromkeys(part.heading for part in own if part.heading)
    if texts:
        blocks = ", ".join(f"{written(one)}: ..." for one in texts)
        raise InputError(
            f"concat(): {name} is made by ts.concat() already, and only one line can "
            "stand above a block. Write all blocks in one call: "
            f"ts.concat({{{blocks}}}), with the other blocks behind them."
        )


def _below(own: list[Part], text: str, name: str, place: int) -> list[Part]:
    """The parts of a block, below its text."""
    if not text:
        return [replace(part, place=place + part.place) for part in own]
    if above := [part.heading for part in own if part.heading]:
        raise InputError(
            f"concat(): {name} has the line {above[0]!r} above an N or the row groups "
            "of one step, and only one line can stand there. Leave one of them out: "
            f'write "" in place of {written(text)}, or no label= in the step.'
        )
    if len({part.own_unit for part in own}) > 1 or (
        own[0].own_unit and any(part.records is not own[0].records for part in own)
    ):
        raise InputError(
            f"concat(): in {name} a step has id= and another one has not the same. "
            "Below one line all steps have the same 100 %, so they need the same id=, "
            "data= and where=. Make two blocks."
        )
    return [replace(part, heading=text, place=place) for part in own]


# ---- the same subjects in the same columns


def _check_same(one: Table, first: Table, name: str, of: str) -> None:
    """Else a number would stand below the wrong treatment, or a wrong N."""
    if one is first:
        return
    if _theme(one) != _theme(first):
        raise InputError(
            f"concat(): {name} and {of} come from studies with different themes, and "
            "one table has one. Begin all blocks with the same subjects, such as "
            "safety = ts.subject_data(...).theme(ours), or leave the theme out there "
            "and write ts.concat(...).theme(ours)."
        )
    for word, have, want in (
        ("columns=", one._asked.columns, first._asked.columns),
        ("pages=", one._asked.pages, first._asked.pages),
        ("subgroups=", one._asked.subgroups, first._asked.subgroups),
        ("total=", one._asked.total, first._asked.total),
    ):
        if have != want:
            raise InputError(
                f"concat(): {name} has {word}{_said(have)}, and {of} has "
                f"{word}{_said(want)}. All blocks stand in the same columns, so write "
                "the same in both."
            )
    split = [*first._asked.columns, *first._asked.pages, *first._asked.subgroups]
    for column in split:
        if not equal(_levels(one, column), _levels(first, column)):
            raise InputError(
                f"concat(): {name} has other levels= of {column} than {of}, so the "
                "columns are not the same. Write them once: "
                "table = safety.table(levels=...), and begin each block with table."
            )
    _check_subjects(one, first, split, f"concat(): {name}", of)


def _layout(blocks: Sequence[Block]) -> Any:
    """``layout=`` of all blocks. One may have row groups that another has not."""
    whole, *_ = said = [one._layout for _, one in blocks]
    if all(one == whole for one in said):
        return whole
    each: dict[str, tuple[str, str]] = {}
    for i, (text, one) in enumerate(blocks):
        name = _name(text, i)
        if one._layout == "tabular":
            other = next(k for k, x in enumerate(said) if x != "tabular")
            raise InputError(
                f'concat(): {name} has layout="tabular", and '
                f"{_name(blocks[other][0], other)} has not. All blocks stand in the "
                "same columns, so write the same in both."
            )
        groups = [x for part in one._parts for x in part.row_groups]
        its = {} if isinstance(one._layout, str) else one._layout
        for group in groups:
            form = its.get(group, "compact")
            before, where = each.setdefault(group, (form, name))
            if before != form:
                raise InputError(
                    f"concat(): {group} has a column of its own in "
                    f"{name if form == 'tabular' else where}, and not in "
                    f"{where if form == 'tabular' else name}. Write the same layout= "
                    "in both."
                )
    return {name: form for name, (form, _) in each.items()}


def _theme(table: Table) -> Any:
    """What the theme of its study says."""
    ours = table._study_theme
    return ours and (ours.base, ours.steps)


def _said(value: Any) -> str:
    if isinstance(value, tuple):
        return written([*value]) if value else "None"
    return written(value)


def _levels(table: Table, name: str) -> Any:
    words = table._words
    both = (words["levels"], words["usual"] or {})
    return next((x[name] for x in (spread(y, [name], "") for y in both) if name in x),
                None)  # fmt: skip


def _check_subjects(
    one: Table, first: Table, split: Sequence[str], name: str, of: str
) -> None:
    have, want = one._people, first._people
    if have is want or nw.to_native(have.table.frame) is nw.to_native(want.table.frame):
        return
    if have.count != want.count:
        raise InputError(
            f"{name} has N={have.count}, and {of} has N={want.count}. One table has "
            "one N, so all blocks need the same subjects."
        )
    if have.id is None or want.id is None:
        raise InputError(
            f"{name} has other data than {of}, and without id= nobody knows if they "
            "are the same subjects. Write id= with the variable of the subject."
        )
    groups = [x for x in split if x in have.table.names and x in want.table.names]
    ours, theirs = (_who(one, groups) for one in (have, want))
    if ids := sorted({who for who, *_ in ours} ^ {who for who, *_ in theirs}, key=str):
        raise InputError(
            f"{name} has the same N as {of}, but other subjects: {ids[0]} is in one of "
            f"them only{_and_more(ids)}. All blocks need the same subjects."
        )
    if ids := sorted({who for who, *_ in ours ^ theirs}, key=str):
        raise InputError(
            f"{name} has subject {ids[0]} in another group than {of}"
            f"{_and_more(ids)}. Its numbers would stand below the wrong "
            f"{groups[0]}."
        )


def _and_more(ids: Sequence[Any]) -> str:
    return f", and {many(len(ids) - 1, 'more subject')}" if len(ids) > 1 else ""


def _who(people: Any, groups: Sequence[str]) -> set[tuple[Any, ...]]:
    """Each subject with its groups."""
    texts = []
    for name in (people.id, *groups):
        codes, values = people.table.codes(name)
        texts.append([values[code] if code >= 0 else None for code in codes])
    return {*zip(*texts, strict=True)}
