"""``.column_headers({"difference (ci)": "Difference (95% CI)"})``.

The word of a step names the columns that it made, in every step with columns.
`tabreport` knows a column by its printed label only. A text of the user comes first: a
treatment that is called "difference (ci)" is meant before the word.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from typing import Any

from ._board import Column
from ._errors import InputError, nearest

JOIN = " > "
COLUMNS = ("columns", "repeat_columns")
"""The words of a step that name columns."""
_LEVEL = re.compile(r"\b\d+(\.\d+)?% ")
Step = tuple[str, tuple[Any, ...], dict[str, Any]]
Made = Mapping[str, Sequence[tuple[str, str]]]
"""The name of each column that a word made, and the treatments above its label."""
Above = dict[str, list[tuple[str, str]]]
"""The headers above each column after the calls so far, each with its name and text."""


def _parts(column: Column) -> tuple[str, ...]:
    return tuple(filter(None, column.path or (*column.spanners, column.label)))


def name_of(column: Column) -> str:
    """``"Drug > Grade 1"``: all labels of a column, from the top down."""
    return JOIN.join(_parts(column))


def _made(columns: Sequence[Column], names: Sequence[str]) -> Made:
    made: dict[str, list[tuple[str, str]]] = {}
    for name, column in zip(names, columns, strict=True):
        for word in dict.fromkeys(column.said):
            made.setdefault(word, []).append((name, column.whom))
    of_user = {x for one in columns for x in _parts(one) if x not in one.said}
    made = {word: own for word, own in made.items() if word not in of_user}
    # "Drug" below "Narrow" and below "Broad": its label names it in each block.
    taken = {*made, *names, *(x for one in columns for x in _parts(one)[:-1])}
    for name, column in zip(names, columns, strict=True):
        label = _parts(column)[-1:]
        if len(_parts(column)) > 1 and label[0] not in taken:
            made.setdefault(label[0], []).append((name, ""))
    return made


def with_names(
    steps: Iterable[Any], columns: Sequence[Column], names: Sequence[str] = (),
    top: Mapping[str, str] | None = None,
) -> list[Step]:  # fmt: skip
    """The steps of the user with the name of each column in place of its word.

    ``top``: the header over all values, for each column that stands below it.
    """
    top = top or {}
    names = names or [*map(name_of, columns)]
    made = _made(columns, names)
    over: Above = {
        name: [(one, one) for one in (top.get(name), *_parts(column)[:-1]) if one]
        for name, column in zip(names, columns, strict=True)
    }
    out: list[Step] = []
    for name, args, words in steps:
        words = {
            k: _each(v, made) if k in COLUMNS else v for k, v in words.items()
        }  # fmt: skip
        if name != "column_headers":
            out.append((name, args, words))
            continue
        said = args[0] if args else words.get("headers")
        tops = {
            name: heads[0][1]
            for name, heads in over.items()
            if heads and heads[0][0] == top.get(name)
        }
        rest = _named(_with_columns(said, over, made), made)
        if tops and isinstance(said, Mapping):
            rest = _below_top(rest, over, tops, top)
        above = _above(said, over, made)
        if above:
            rest = {k: v for k, v in rest.items() if k not in above}
        if args:
            args = (rest, *args[1:])
        elif "headers" in words:
            words = {**words, "headers": rest}
        if rest or not above or len(words) > ("headers" in words):
            out.append((name, args, words))
        out += [(name, (one,), {}) for one in above.values()]
    return out


def _each(said: Any, made: Made) -> Any:
    """``["difference (ci)", "High"]`` with the names of the columns."""
    if not isinstance(said, str | list | tuple):
        return said
    given = [said] if isinstance(said, str) else said
    if not any(isinstance(one, str) and one in made for one in given):
        return said
    return [n for one in given for n, _ in made.get(one, [(one, "")])]


def _with_columns(said: Any, over: Above, made: Made) -> Any:
    """``{"Active": {"High": "81 mg"}}`` if "High" itself stands above columns.

    The columns below "High" follow it, as ``{"Active": {"81 mg": ["High > n", ...]}}``.
    ``over`` gets the headers that stand above each of them now.
    """
    if not isinstance(said, Mapping):
        return said

    def below(key: Any, new: str | None, path: list[tuple[str, str]]) -> Any:
        """What stands below a header, or None if the name is not one."""
        if key in over or key in made:
            return None
        out: dict[str, Any] = {}
        for name, heads in over.items():
            at = _place(key, heads)
            if at is None:
                continue
            first = (heads[at][0], heads[at][1] if new is None else new)
            _put(out, [text for _, text in (first, *heads[at + 1 :])], name)
            over[name] = [*path, first, *heads[at + 1 :]]
        return out or None

    def read(inner: Any, path: list[tuple[str, str]]) -> Any:
        if isinstance(inner, str):
            return inner
        if isinstance(inner, list | tuple):
            found = [below(one, None, path) for one in inner]
            if found and None not in found:
                return {text: under for one in found for text, under in one.items()}
            if any(found):
                heads = [x for x, one in zip(inner, found, strict=True) if one]
                columns = [x for x in inner if x not in heads]
                for one in columns:
                    if one not in over and one not in made:
                        raise InputError(
                            f"column_headers(): there is no column {one!r}. "
                            + nearest(one, _heads(over))
                        )
                raise InputError(
                    f"column_headers(): {heads[0]!r} stands above several columns, and "
                    f"{columns[0]!r} is one column. Name either headers or columns."
                )
            for one in inner:
                for name in [one] if one in over else [n for n, _ in made.get(one, [])]:
                    over[name] = path
            return inner
        if not isinstance(inner, Mapping):
            return inner
        out: dict[Any, Any] = {}
        for key, new in inner.items():
            under = below(key, new, path) if isinstance(new, str) else None
            if under is not None and not new:
                raise InputError(
                    f"column_headers(): the header {key!r} needs a text, because it "
                    "stands above several columns."
                )
            text = key if under is None else new
            if text in out:
                raise InputError(
                    f"column_headers(): two headers beside each other are {text!r}. "
                    "Give each its own text."
                )
            if under is not None:
                out[text] = under[new]
                continue
            out[text] = read(new, [*path, (key, key)])
            if isinstance(new, str) and key in over:
                over[key] = path
        return out

    return {key: read(new, [(key, key)]) for key, new in said.items()}


def _below_top(
    said: Mapping[str, Any], over: Above, tops: Mapping[str, str],
    top: Mapping[str, str],
) -> dict[str, Any]:  # fmt: skip
    """``{"Both": ["Drug", "Placebo"]}``: "Both" stands below the header over all.

    ``tops``: the text of this header, for each column that stands below it now.
    """
    out: dict[str, Any] = {}
    for key, new in said.items():
        own = [] if isinstance(new, str) else [*_keys({key: new})]
        texts = {tops.get(name) for name in own}
        text = texts.pop() if len(texts) == 1 else None
        beside = out.get(text or "", {})
        if text is None or key in (text, top[own[0]]) or isinstance(beside, list):
            out[key] = new
            continue
        if not isinstance(beside, str):  # its new text is for all its columns
            out[text] = {**beside, key: new}
        for name in own:
            over[name] = [(top[name], text), *over[name]]
    return out


def _heads(over: Above) -> list[str]:
    return [*dict.fromkeys(name for heads in over.values() for name, _ in heads)]


def _place(key: Any, heads: Sequence[tuple[str, str]]) -> int | None:
    """Where the header with this name stands above a column."""
    return next((i for i, (name, _) in enumerate(heads) if name == key), None)


def _put(into: dict[str, Any], over: Sequence[str], name: str) -> None:
    """Add a column below these headers."""
    *first, last = over
    for one in first:
        into = into.setdefault(one, {})
    into.setdefault(last, []).append(name)


def _named(said: Any, made: Made) -> Any:
    """``{"difference (ci)": "Difference"}`` with the names of the columns."""
    if isinstance(said, list | tuple):  # {"Results": ["difference (ci)", "p-value"]}
        return _each(said, made)
    if not isinstance(said, Mapping):
        return said
    out: dict[str, Any] = {}
    for key, new in said.items():
        if key not in made or not isinstance(new, str):
            out[key] = _named(new, made)
            continue
        # Several treatments keep their names, and the text stands below them.
        several = len({whom for _, whom in made[key]}) > 1
        for name, whom in made[key]:
            if name == key or name not in said:
                out[name] = "\n".join(filter(None, (whom if several else "", new)))
    return out


def _above(said: Any, over: Above, made: Made) -> dict[str, dict[str, Any]]:
    """``{"Crude": "Unadjusted"}``: the new label over all columns below "Crude"."""
    renamed = [
        (key, new) for key, new in (said.items() if isinstance(said, Mapping) else ())
        if isinstance(new, str) and key not in over and key not in made
    ]  # fmt: skip
    for key, new in renamed:
        for name, heads in over.items():
            at = _place(key, heads)
            if at is not None:
                over[name] = [*heads[:at], (key, new), *heads[at + 1 :]]
    out: dict[str, dict[str, Any]] = {}
    for key, _ in renamed:
        for name, heads in over.items():
            if _place(key, heads) is not None:
                _put(out.setdefault(key, {}), [text for _, text in heads], name)
    return out


def new_labels(steps: Iterable[Any]) -> Iterator[tuple[str, str]]:
    """Each new label that the user wrote for one column or one label above others."""
    for name, args, words in steps:
        said = args[0] if args else words.get("headers")
        if name == "column_headers" and isinstance(said, Mapping):
            yield from ((k, v) for k, v in said.items() if isinstance(v, str))


def check_names(
    steps: Iterable[Step], columns: Sequence[Column], names: Sequence[str],
    known: Collection[str],
) -> None:  # fmt: skip
    """Stop at a name without a column, and show the word that works.

    ``known``: all columns of the data frame, also those that the user never sees.
    """
    made = _made(columns, names)
    offered = [*made, *(n for n, c in zip(names, columns, strict=True) if not c.said)]
    offered = [*dict.fromkeys(offered)]
    heads = dict.fromkeys(x for one in columns for x in _parts(one)[:-1])
    alike = {_LEVEL.sub("", word): word for word in made}
    steps = [*steps]
    new = {text for _, text in new_labels(steps)}
    for step, args, words in steps:
        if step == "column_headers":
            for name in _keys(args[0] if args else words.get("headers")):
                if name not in known:
                    raise InputError(
                        f"column_headers(): there is no column {name!r}. "
                        + nearest(name, [*offered, *heads])
                    )
        for given in (words.get(word) for word in COLUMNS):
            for name in [given] if isinstance(given, str) else given or ():
                word = alike.get(_LEVEL.sub("", str(name)), name)
                if word != name and name not in {*known, *new}:
                    raise InputError(
                        f"{step}(): there is no column {name!r}. Did you mean {word!r}?"
                    )


def _keys(said: Any) -> Iterator[Any]:
    """The names of columns in ``{"Results": ["a", "b"], "High": "High dose"}``."""
    for key, new in said.items() if isinstance(said, Mapping) else ():
        if isinstance(new, Mapping):
            yield from _keys(new)
        else:
            yield from new if isinstance(new, list | tuple) else (key,)
