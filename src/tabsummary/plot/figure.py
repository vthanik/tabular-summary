"""`Figure`: every part that you see is a method with its name.

A method changes nothing in place. It gives a new figure, so a chain of them can start
from any figure, and nothing is drawn before a file or a notebook asks for it.
"""

from __future__ import annotations

import base64
import contextlib
import copy
import functools
import html
import inspect
import math
import os
import re
import sys
import warnings
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from numbers import Real
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Self, TypeVar, cast

from .._ask import listed
from .._data import text_of
from .._errors import InputError, nearest, warn
from .._words import is_statistic
from . import _dates, _labels, _shades
from ._codes import cleaned
from ._comparison import (
    NOT_BESIDE,
    Comparable,
    Comparison,
    P,
    again,
    can_add,
    compared,
    with_formats,
    with_level,
    word_level,
)
from ._decimals import checked_format, formats, of_theme
from ._foreign import not_asked, unknown
from ._layout import Layout, Page, TooSmall, another_unit, arrange
from ._levels import in_known_order
from ._measure import installed
from ._pages import OF_ROWS, in_parts, paged
from ._parts import (
    ADDED,
    EACH,
    GROUPS,
    NOT_AROUND,
    PARTS,
    Looks,
    Say,
    checked,
    checked_list,
    not_a_list,
    not_known,
    one_line,
    parts_of,
)
from ._read import no_table
from ._spec import Ref, Spec
from ._theme import on_top
from ._where import check_where, id_said, levels_said, total_said

F = TypeVar("F", bound=Callable[..., Any])
Linestyle = Literal["solid", "dashed", "dotted", "dashdot"] | tuple[float, ...]
Loc = Literal[
    "top", "bottom", "left", "right", "lines", "upper left", "upper center",
    "upper right", "center left", "center", "center right", "lower left",
    "lower center", "lower right",
]  # fmt: skip
OUTSIDE = ("top", "bottom", "left", "right", "lines")
OWN_COLORS = ("flow", "forest", "missing")
"""Their groups are not those of a study, so the colors of a theme are not for them."""
BOTH = ("self", "first", "second")
WIDE = 7.2
"""Width of a figure in inches, if nothing is said."""


def part(function: F) -> F:
    """A method for one part: checks that the figure has it, and its words."""
    name = function.__name__
    says = inspect.signature(function).parameters
    known = [k for k, p in says.items() if k != "self" and p.kind != p.VAR_POSITIONAL]

    @functools.wraps(function)
    def call(self: Any, *args: Any, **words: Any) -> Any:
        self._has(name)
        if name == "group":
            not_a_list(words)
        for word in words:
            if word not in known:
                raise not_known(f"{name}()", word, known)
        try:
            out = self
            for one in _each_panel(name, words):
                out = function(out, *args, **one)
        except TypeError as error:
            if "positional" in str(error):
                raise InputError(
                    f"{name}(): write the names, for example {known[0]}=..."
                ) from None
            raise
        # Those that a step takes itself are part of it.
        return out._with(_steps=(*self._steps, (name, args, words)))

    return cast(F, call)


def _each_panel(name: str, words: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """``panel=["ALT", "AST"]`` is a call for each of them."""
    panels = words.get("panel")
    if not isinstance(panels, list | tuple):
        return [words]
    if not panels:
        raise InputError(
            f"{name}(): panel= is an empty list. Without panel=, it is for all panels."
        )
    once = [p for i, p in enumerate(panels) if p not in panels[:i]]
    return [{**words, "panel": one} for one in once]


def known_words(function: F) -> F:
    """An unknown word is an error that names ours, not one of Python."""
    all_ = inspect.signature(function).parameters
    known = [*all_]
    name = function.__qualname__.removesuffix(".__init__").split(".")[-1]

    @functools.wraps(function)
    def call(*args: Any, **words: Any) -> Any:
        for word in words:
            if word not in known:
                if name in ("Figure", "combine"):
                    raise not_asked(name, word, known, ())
                raise not_known(f"{name}()", word, [k for k in known if k != "self"])
        check_places(name, args, all_)
        return function(*args, **words)

    return cast(F, call)


def _times_of(said: Any) -> list[float]:
    """The times of ``.error_bars(times=)``, also from numpy, pandas or a range."""
    try:
        times = [] if isinstance(said, str) else [*said]
    except TypeError:
        times = []
    wrong = any(isinstance(t, bool) or not isinstance(t, Real) for t in times)
    if not times or wrong or not all(0 <= t < math.inf for t in times):
        raise InputError(
            f"error_bars(): times= is a list, times=[6, 12, 24], not {said!r}."
        )
    return [float(t) for t in times]


def check_places(
    name: str, args: Sequence[Any], known: Mapping[str, inspect.Parameter]
) -> None:
    """Too many values without a word stop, and the message names the words."""
    kinds = [one.kind for one in known.values()]
    places = kinds.count(inspect.Parameter.POSITIONAL_OR_KEYWORD)
    if len(args) > places and inspect.Parameter.VAR_POSITIONAL not in kinds:
        value = args[places]
        if name == "combine":
            raise InputError(
                "combine(): put the figures into one list: combine([a, b]). To place "
                "one below the other, write combine([[a], [b]])."
            )
        short = isinstance(value, str | int | float | list | tuple | Mapping)
        what = repr(value) if short else f"this {type(value).__name__}"
        raise InputError(
            f"{name}(): write the name of the parameter in front of "
            f"{what}. The parameters are "
            f"{', '.join(f'{k}=' for k in [*known][places:])}."
        )


def _bound(
    function: Callable[..., Any], args: Sequence[Any], words: Mapping[str, Any]
) -> dict[str, Any]:
    """What the call says, by name. A call that does not fit stops by itself."""
    try:
        return inspect.signature(function).bind(*args, **words).arguments
    except TypeError:
        return {}


def _on_pages(function: Callable[..., Any], said: Mapping[str, Any]) -> Any:
    """The figure for each page, if ``pages=`` asks for it."""
    if said.get("pages") is None:
        return None
    return paged(function.__name__, functools.partial(_drawn, function), said)


def _drawn(function: Callable[..., Any], **said: Any) -> Any:
    """The figure of one page, with a plot for each variable if ``said`` names several.

    ``per_page=`` counts its plots, or its rows, which the function does itself.
    """
    from ._columns import several

    size = None if function.__name__ in OF_ROWS else said.pop("per_page", None)
    plot = several(function, said) or function(**said)
    return plot if size is None else in_parts(plot, size, "panels" in said)


def _call(
    function: Callable[..., Any], args: Sequence[Any], words: Mapping[str, Any]
) -> Any:
    if not (said := _bound(function, args, words)):
        return function(*args, **words)
    return _on_pages(function, said) or _drawn(function, **said)


@dataclass(frozen=True)
class _Made:
    """The call that made a figure, to make it again with other decimals.

    It keeps the data as they were: who changes a data frame later still gets the same
    numbers. It names the function, because a function with another around it cannot go
    to another process.
    """

    module: str
    name: str
    args: tuple[Any, ...]
    words: Mapping[str, Any]

    def __call__(self) -> Figure:
        function = getattr(sys.modules[self.module], self.name).__wrapped__
        return cast("Figure", _call(function, self.args, self.words))


def _kept(value: Any) -> Any:
    try:
        return copy.deepcopy(value)
    except TypeError:  # such as a query of a database, which nobody changes in place
        return value


def _side_by_side(plot: Figure, words: Mapping[str, Any]) -> Figure:
    """Groups in panels of their own cannot be compared."""
    can, panels = plot._comparable, words.get("panels")
    if can is None or can.no or panels is None:
        return plot
    by = words.get("by") or getattr(words.get("subject_data"), "_options", {}).get("by")
    if panels not in ([by] if isinstance(by, str) else by or ()):
        return plot
    return plot._with(_comparable=replace(can, no=NOT_BESIDE))


def _with_own(plot: Figure, said: Mapping[str, Any]) -> Figure:
    """In which panel does a row of ``add_points()`` stand? Every figure knows it."""
    from ._own import Source

    panels = said.get("panels")
    split = panels if isinstance(panels, str) else None
    source: Source = plot._own or Source(plot._spec.data, None, None, split)

    def known(one: Source) -> Source:
        named = {**levels_said(said), **one.named}  # a page knows its own group
        names = replace(one, named=named, total=total_said(said), id=id_said(said))
        bare = not (one.panels or one.inside)
        return replace(names, panels=split) if bare and split else names

    return plot._with(_own=replace(known(source), pages=(*map(known, source.pages),)))


def of_study(function: F) -> F:
    """A figure of a table or of ``ts.subject_data`` has the theme of the study."""
    known = inspect.signature(function).parameters

    @functools.wraps(function)
    def call(*args: Any, **words: Any) -> Any:
        for word, value in words.items():
            if word not in known:
                have = parts_of(function.__name__)
                there = [m for m in dir(Figure) if m not in PARTS or m in have]
                raise not_asked(function.__name__, word, [*known], there)
            if known[word].annotation == "bool" and value not in (True, False):
                raise InputError(
                    f"{function.__name__}(): {word}= is True or False, not {value!r}."
                )
        check_places(function.__name__, args, known)
        said = _bound(function, args, words)
        no_table(function.__name__, said.get("data"))
        finished = callable(getattr(said.get("data"), "__tabreport__", None))
        if said and not finished:  # a table has read its na_values= itself
            args, words = (), (said := cleaned(function.__name__, said))
        if called := getattr(words.get("subject_data"), "_called", None):
            words = {**words, "subject_data": called(said)}
        given = (*args, *words.values())
        themes = (getattr(one, "_study_theme", None) for one in given)
        ours = next(filter(None, themes), None)
        with warnings.catch_warnings(), formats(of_theme(ours)):
            for text in check_where(said):
                warnings.filterwarnings("ignore", text)
            plot = _call(function, args, words)
        plot = _with_own(_side_by_side(plot, words), said)
        prints = plot._prints_p() or plot._spec.name == "forest"
        if plot._comparable is None and prints and not finished:
            # A finished table has its own decimals, and a comparison its own data.
            kept = tuple(map(_kept, args)), {k: _kept(v) for k, v in words.items()}
            made = _Made(function.__module__, function.__name__, *kept)
            plot = plot._with(_make=made)
        for one in given:
            if (theme := getattr(one, "_plot_theme", None)) is not None:
                plot = plot._with_theme(theme)._with(_study_look=theme)
        return plot._with(_study_theme=ours) if ours else plot

    return cast(F, call)


class Saved:
    """What a figure and a combined figure share: how they become a file."""

    @property
    def alt(self) -> str:
        """What the figure shows, in words, for people who cannot see it."""
        raise NotImplementedError

    def _bytes(self, kind: str, dpi: float = 300, page: Any = None) -> bytes:
        raise NotImplementedError

    def _save(self, name: str, dpi: float) -> None:
        path, kind = Path(name).expanduser(), _kind(name)
        if kind == "html":
            path.write_text(self._html(), encoding="utf-8")
        else:
            path.write_bytes(self._bytes(kind, dpi))

    def _html(self) -> str:
        svg = self._bytes("svg").decode()
        name = html.escape(self.alt)
        return (
            '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
            f"<title>{name}</title>\n<style>body{{margin:1.5rem;background:#fff}}"
            "figure{margin:0}svg{max-width:100%;height:auto}</style>\n"
            f'<figure role="img" aria-label="{name}">{svg[svg.index("<svg") :]}'
            "</figure>\n</html>\n"
        )


class Figure(Saved):
    """A figure. Every part that you see has a method with its name.

    The functions of ``ts.plot`` give one. ``Figure(data, x="week", by="arm")`` starts
    an empty one, for your own numbers: see ``add_line``, ``add_points``, ``add_bars``
    and ``add_table``.

    Each method gives a new figure, so write ``plot = plot.grid()``.
    """

    _spec: Spec
    _says: tuple[Say, ...] = ()
    _theme: tuple[Say, ...] = ()
    _study_theme: Any = None
    """``.theme()`` of the study, for a page of a report."""
    _study_look: tuple[Say, ...] = ()
    """``.plot_theme()`` of the study, also below a ``.theme()`` of this figure."""
    _themed: bool = False
    """The theme is its own, not that of the study or of `combine`."""
    _study: tuple[Say, ...] = ()
    """The ``.replace_text()`` of the table that a forest plot is made from."""
    _size: tuple[float | None, float | None] = (None, None)
    _across: int | None = None
    _change: tuple[Callable[..., Any], ...] = ()
    _own: Any = None
    """Where the numbers of ``add_points()`` and its sisters come from, and go to."""
    _beside: tuple[Spec, ...] = ()
    """All pictures of the figure, if this is one of them."""
    _steps: tuple[tuple[str, tuple[Any, ...], dict[str, Any]], ...] = ()
    """All steps so far. A comparison draws the figure anew, and they come again."""
    _comparable: Comparable | None = None
    """What ``.add_comparison()`` can compare here."""
    _compared: Comparison | None = None
    _make: Callable[[], Figure] | None = None
    """The call that made the figure, if its texts are calculated here."""
    _formats: Mapping[str, str] | None = None
    """How its p-values are printed, if ``.precision()`` says so."""

    @known_words
    def __init__(  # noqa: D107
        self, data: Any = None, *, x: str | None = None, by: str | None = None,
        panels: str | None = None, levels: Mapping[str, Any] | None = None,
        labels: Mapping[str, str] | None = None,
    ) -> None:  # fmt: skip
        from ._own import start

        self._own = start(data, x=x, by=by, panels=panels, levels=levels, labels=labels)
        self._spec = self._own.spec()

    @classmethod
    def _of(cls, spec: Spec, says: Sequence[Say] = ()) -> Figure:
        out = object.__new__(cls)
        out._spec, out._says = spec, tuple(says)
        return out

    # ---- what fits this figure

    def _needs_axes(self, name: str) -> bool:
        """A sheet of boxes has no axes, and no place for data."""
        on_axes = name.endswith("_axis") or (
            name.startswith("add_") and name not in (*PARTS, "add_comparison")
        )
        if self._spec.round and name != "y_axis":
            return on_axes or name in (
                *ADDED,
                "axis_lines",
                "axis_labels",
                "minor_grid",
                "borders",
            )
        return on_axes and self._spec.sheet is not None

    def _only_rows(self) -> bool:
        """Do rows with their names stand where the y axis would be?"""
        panels = self._spec.panels
        return bool(panels) and all(p.y.kind == "none" for p in panels)

    def _no_y_axis(self, where: str) -> InputError:
        return InputError(
            f"{where}: a {self._spec.name} plot has no y axis. The texts of its rows: "
            "text_columns()."
        )

    def _has(self, name: str) -> None:
        if self._needs_axes(name) and self._spec.round:
            raise InputError(
                f"{name}(): not for a {self._spec.name} plot. The percents have "
                ".y_axis(limits=(0, 60), ticks=[20, 40, 60]). For other names of the "
                "spokes write levels= where the figure is made."
            )
        if self._needs_axes(name):
            raise InputError(f"{name}(): a {self._spec.name} plot has no axes.")
        if name == "y_axis" and self._only_rows():
            raise self._no_y_axis("y_axis()")
        if name in ("font", "group", "title", "add_footnote") or name not in PARTS:
            return
        if name in ("data_labels", "brackets") and self._spec.brackets:
            return
        if name in self._spec.needs and not self._spec.has_mark(name):
            raise InputError(f"{name}(): {self._spec.needs[name]}")
        spec = self._spec
        if name == "panel_labels" and not (
            spec.sheet or spec.heading or spec.page or any(p.name for p in spec.panels)
        ):
            word = "by" if spec.name == "states" else "panels"
            raise InputError(
                "panel_labels(): this figure has one plot, so no labels. Write "
                f"{word}= where the figure is made."
            )
        lines = name in ("reflines", "shading")
        if name in self._spec.parts and not lines:
            return
        if lines and any(
            name == ("shading" if len(r.at) > 1 else r.part) for r in self._spec.refs
        ):
            return
        if name in ADDED and self._spec.has_mark(name):
            return
        kind = self._spec.name
        have = [k for k in self._spec.parts if not PARTS[k].around]
        added = {
            "reflines": " Put one in with add_refline(x=12)."
            + (
                " The lines to the medians are .medians()."
                if kind == "survival"
                else ""
            ),
            "shading": " Put it in with add_shading(x=(0, 6)).",
            "data_labels": " Put a text in with add_text(...).",
            "brackets": ' Put one in with add_bracket("Placebo", "Drug").',
            "arrows": ' Put one in with add_text("...", x=6, y=50, arrow_to=(9, 48)).',
        }
        hint = f" It has: {', '.join(have)}." if have else ""
        if self._spec.sheet is None:
            hint = added.get(name, hint)
        article = "an" if kind[0] in "aeiou" else "a"
        kind = kind.replace("_", " ").removesuffix("plot").strip()
        word = name.replace("_", " ")
        if name == "add_stats":
            word, hint = "statistics in the legend", " plot.results has the numbers."
            if (below := self._spec.below) and "axis_table" in self._spec.parts:
                first = next(w for w in below.heads if w not in below.needs)
                hint = f' Write numbers below the axis: .axis_table("{first}").'
        raise InputError(f"{name}(): {article} {kind} plot has no {word}.{hint}")

    def __dir__(self) -> list[str]:
        """An editor or a notebook lists only the parts of this figure."""
        have = {*self._spec.parts, "title", "add_footnote", "legend"}
        return sorted(
            n for n in object.__dir__(self)
            if not n.startswith("_") and (n not in PARTS or n in have)
            and not self._needs_axes(n) and not (n == "y_axis" and self._only_rows())
            and (n != "add_comparison" or self._comparable)
            and (n != "precision" or self._can_print_p())
        )  # fmt: skip

    def _checked_axis(self, where: str, axis: str) -> None:
        if axis == "y" and self._only_rows():
            raise self._no_y_axis(where)
        ends = [getattr(p, axis) for p in self._spec.panels]
        if where == "tick_labels()" and all(
            a.kind == "none" and a.ticks is None for a in ends
        ) and not self._looks().words(f"{axis}_axis").get("ticks"):  # fmt: skip
            raise InputError(
                f"{where}: the {axis} axis of a {self._spec.name} plot has no numbers "
                "and no names."
            )

    def _checked_group(self, where: str, group: str) -> None:
        if not any(self._spec.groups):
            raise InputError(
                f"{where}: this figure has no groups. Without group= a method changes "
                "all of a part."
            )
        if group not in self._spec.groups:
            raise InputError(
                f"{where}: there is no group {group!r}. "
                + nearest(group, self._spec.groups or ("",), "The groups are")
            )

    def _checked_panel(self, where: str, panel: Any) -> None:
        names = [p.name for p in self._spec.panels]
        if panel not in names:
            raise InputError(
                f"{where}: there is no panel {panel!r}. "
                + (nearest(panel, names, "The panels are") if names != [""] else
                   "This figure has no panels.")
            )  # fmt: skip

    def _checked_words(self, words: Mapping[str, Any]) -> None:
        """Does each word of ``.group()`` change a part of this figure?"""
        for word in words:
            if says := self._lack(word):
                raise InputError(says)

    def _lack(self, said: str) -> str:
        """Why a word of ``.group()`` or ``.groups()`` would change nothing."""
        spec, word = self._spec, EACH.get(said, said)
        marks = [m for p in spec.panels for m in p.marks]
        there = {*spec.parts} - {*spec.needs}
        if spec.name == "figure":  # it has what was put in
            there = {m.part for m in marks}
        # Lines that belong to no group: the mean difference, or those between rings.
        there -= {m.part for m in marks} - {
            m.part for m in marks if m.group in spec.groups
        }
        there -= {r.part for r in spec.refs}
        there -= {"lines"} if spec.sheet else set()
        if not there or word not in GROUPS or there.intersection(GROUPS[word]):
            return ""
        what = {
            "hatch": "areas to fill", "edgecolor": "areas to fill",
            "marker": "symbols", "markersize": "symbols",
        }.get(word, "lines")  # fmt: skip
        if word[:4] == "line" and "error_bars" in there:
            says = f"Their intervals: .error_bars(group=..., {word}=...)."
        else:
            says = f"{said}= would change nothing."
        where = "groups()" if said in EACH else "group()"
        return f"{where}: the groups of this figure have no {what}. {says}"

    def _groups(self) -> tuple[str, ...]:
        """The names for a list, in the order of the legend. Events are no groups."""
        spec = (*self._beside, self._spec)[0]
        marks = [m for p in spec.panels for m in p.marks]
        events = {m.group for m in marks if m.part in ("marks", "arrows")}
        events -= {m.group for m in marks if m.part not in ("marks", "arrows")}
        return tuple(g for g in spec.groups if g and g not in events)

    def _checked_lists(self, words: Mapping[str, Sequence[Any]]) -> None:
        names = self._groups()
        if not names:
            raise InputError(
                "groups(): this figure has no groups. A method with the name of a part "
                "changes all of it."
            )
        self._checked_words(words)
        for word, values in words.items():
            if len(values) != len(names):
                n, many = len(values), len(names)
                raise InputError(
                    f"groups(): {word}= has {n} {'value' if n == 1 else 'values'}, and "
                    f"the figure has {many} {'group' if many == 1 else 'groups'}: "
                    f"{', '.join(map(repr, names))}."
                )

    def _each_group(
        self, says: Sequence[Say], theme: bool = False
    ) -> tuple[list[Say], dict[str, None]]:
        """A list becomes one word for each group, below those of ``.group()``.

        Also the groups for which the list of a theme is too short.
        """
        out, lost = list[Say](), dict[str, None]()
        own = {(s.group, w) for s in says if s.part == "group" for w in s.words}
        others = theme and self._spec.name in OWN_COLORS
        names = () if others else self._groups()
        ranked = theme and in_known_order(names)
        for say in says:
            if say.part != "groups":
                if not (others and say.part == "group"):
                    out.append(say)
                continue
            for word, values in say.words.items():
                if (ranked and word == "colors") or (theme and self._lack(word)):
                    continue
                if theme and word == "markers" and "censored" in self._spec.parts:
                    continue  # a plus stays a plus, and there are no other points
                for i, name in enumerate(names):
                    if (name, EACH[word]) in own:
                        continue
                    if i < len(values):
                        out.append(Say("group", {EACH[word]: values[i]}, name))
                    else:
                        lost[name] = None
        return out, lost

    def _with_theme(self, says: tuple[Say, ...]) -> Self:
        _, lost = self._each_group(says, theme=True)
        if lost:
            warn(
                "theme(): the lists of groups() are too short for this figure. "
                f"{', '.join(map(repr, lost))} "
                + ("keeps its look." if len(lost) == 1 else "keep their look."),
            )  # fmt: skip
        return self._with(_theme=says)

    def _checked_times(self) -> None:
        if self._spec.intervals_at is None:
            raise InputError(
                "error_bars(): times= is for the curves of survival and "
                "cumulative_incidence. Here each estimate has its interval already."
            )

    def _checked_loc(self, loc: Any) -> None:
        spec = self._spec
        named = spec.named in spec.parts
        places = [p for p in OUTSIDE if p != "lines" or named]
        if spec.sheet is not None and loc is not None and loc not in places:
            raise InputError(
                f"legend(): a {spec.name} plot has no axes, so {loc!r} is no place. "
                f"Places are {listed(map(repr, places))}."
            )
        marks = [m for p in spec.panels for m in p.marks]
        if loc == "lines" and spec.sheet is None and spec.name != "figure" and not any(
            m.part == spec.named and m.shape == "line" and m.group for m in marks
        ):  # fmt: skip
            raise InputError(
                "legend(): this figure has no lines of groups, so 'lines' is no "
                "place. Others are 'right' and 'upper right'."
            )

    def _checked_labels(self, stats: Any, format: Any, group: str, panel: Any) -> None:
        said = self._looks().words("data_labels", group, panel)
        _labels.check(self._spec, stats, format, said)

    def _one_panel(self, where: str) -> None:
        """In panels with their own y axes, a value has a place only in one of them."""
        names = [p.name for p in self._spec.panels]
        own = self._spec.stacked or self._spec.matrix or "y" in self._spec.own
        if own and len(names) > 1:
            raise InputError(
                f"{where}: each panel has its own y axis. Say in which one: "
                f"panel={names[0]!r}."
            )

    def _one_x_axis(self, where: str) -> None:
        """The same for panels that measure different things from left to right."""
        if self._spec.own_x:
            some = dict.fromkeys(p.name for p in self._spec.panels if not p.stats)
            names = " or ".join(f"panel={name!r}" for name in some)
            raise InputError(
                f"{where}: each plot has its own x axis. Say which one: {names}."
            )

    def _pages(self) -> list[Self]:
        """One figure for each picture. Most have only one."""
        every = tuple(self._spec.pictures())
        if len(every) < 2:
            return [self]
        return [self._with(_spec=s, _beside=every) for s in every]

    def _checked_inside(self, where: str, loc: Any) -> None:
        """A corner of the plot, or two numbers from 0 to 1."""
        if isinstance(loc, tuple | list):
            ok = len(loc) == 2 and all(
                isinstance(v, int | float) and 0 <= v <= 1 for v in loc
            )
            if not ok:
                raise InputError(
                    f"{where}: two numbers from 0 to 1 are a place in the plot, for "
                    f"example (0.6, 0.9), not {loc!r}."
                )
        elif loc not in Layout.INSIDE:
            raise InputError(
                f"{where}: {loc!r} is no place in the plot. "
                + nearest(loc, Layout.INSIDE, "Places are")
            )

    def _say(self, part: str, words: Mapping[str, Any], **only: Any) -> Self:
        where = f"{part}()"
        given = {
            k: v for k, v in words.items()
            if v is not None and k not in ("self", "group", "panel", "axis")
        }  # fmt: skip
        for word in ("color", "linewidth", "linestyle", "alpha", "marker", "markersize",
                     "hatch", "edgecolor", "fontsize", "bold", "italic", "underline",
                     "border", "align", "visible"):  # fmt: skip
            if word in given:
                given[word] = checked(where, word, given[word])
        one_line(where, given)
        group, panel = words.get("group"), words.get("panel")
        axis = words.get("axis")
        if group is not None:
            self._checked_group(where, group)
        if part == "group":
            self._checked_words(given)
        if panel is not None:
            self._checked_panel(where, panel)
        if axis not in (None, "x", "y"):
            raise InputError(f"{where}: axis= is 'x' or 'y', not {axis!r}.")
        if axis is not None:
            self._checked_axis(where, axis)
        say = Say(part, given, group, panel, axis, **only)
        return self._with(_says=(*self._says, say))

    def _with(self, **new: Any) -> Self:
        out = object.__new__(type(self))
        out.__dict__.update(self.__dict__ | new)
        return out

    # ---- the whole figure

    if not TYPE_CHECKING:  # so that an editor still marks a wrong name

        def __getattr__(self, name: str) -> Any:  # noqa: D105
            # A private name is none of ours. A property that failed has its own error.
            if name[0] == "_" or hasattr(type(self), name):
                return object.__getattribute__(self, name)
            raise unknown(name, dir(self))

    @part
    def font(
        self, *names: str, fontsize: float | None = None, color: str | None = None
    ) -> Self:
        """Set the font of all texts.

        Args:
            *names: One or more fonts. The first that is installed is used, for example
                ``.font("Arial", "Liberation Sans")``. If none is, this is an error.
            fontsize: Size in points. Title and notes follow in proportion.
            color: Color of all texts.
        """
        names = _spread(names)
        for name in names:
            if not isinstance(name, str):
                raise InputError(f"font(): a font is a name, not {name!r}.")
        if names and not installed().intersection(names):
            raise InputError(
                f"font(): {' and '.join(map(repr, names))} "
                f"{'is' if len(names) == 1 else 'are'} not installed here. "
                + nearest(names[0], sorted(installed()), "Write another one, such as")
            )
        words = {"names": names or None, "fontsize": fontsize, "color": color}
        return self._say("font", words)

    @part
    def group(
        self, group: str, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, marker: str | None = None,
        markersize: float | None = None, hatch: str | None = None,
        edgecolor: str | None = None, alpha: float | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how one group looks: its line, area, symbols, bars and legend.

        Args:
            group: Name of the group, for example ``.group("Placebo", color="gray")``.
            color: A name such as ``"gray"`` or a code such as ``"#1D4E9E"``.
            linewidth: Width of its lines in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            marker: Its symbol, for example ``"circle"`` or ``"open circle"``.
            markersize: Size of its symbols in points.
            hatch: Pattern of its bars, for example ``"//"``.
            edgecolor: Color of the outline of its bars, boxes or areas, for example
                ``"black"``. ``"none"`` removes it.
            alpha: From 0, clear, to 1, full.
            visible: ``False`` leaves the group out. The statistics do not change.
        """
        return self._say("group", locals())

    @part
    def groups(
        self, *, colors: Sequence[str] | None = None,
        linestyles: Sequence[Linestyle] | None = None,
        markers: Sequence[str] | None = None, hatches: Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Set the colors, line styles, symbols or patterns of all groups at once.

        A list follows the order of the groups in the legend. What ``.group()`` says
        for one group wins, wherever it stands. In a theme for several figures,
        ``.group("Placebo", color="gray")`` is safer: another figure can have other
        groups, or the same ones in another order.

        In a figure, a list has one value for each group. In a theme, it can have more,
        and groups without a value keep their look. The colors of a response (CR, PR,
        SD, PD) and of severity change only with a list in the figure itself.

        Args:
            colors: Names or codes, for example ``["black", "gray", "#1D4E9E"]``.
            linestyles: For example ``["solid", "dashed", (8, 2)]``.
            markers: For example ``["circle", "open circle"]``.
            hatches: Patterns, for example ``["", "//", "xx"]``. ``""`` is none.
        """
        said = {
            k: checked_list(k, v)
            for k, v in locals().items() if k != "self" and v is not None
        }  # fmt: skip
        if not said:
            raise InputError(
                'groups(): write what all groups get, for example colors=["black", '
                '"gray"].'
            )
        self._checked_lists(said)
        return self._with(_says=(*self._says, Say("groups", said)))

    # ---- around the data

    @part
    def title(
        self, *lines: str, color: str | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Write a title above the figure. In a report, use the title of the report.

        A second title replaces the first. Without a text only its look changes.

        Args:
            *lines: The lines of the title, for example
                ``.title("Figure 1", "Overall survival")``.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say(
            "title", {**locals(), "lines": _texts("title()", _spread(lines)) or None}
        )

    @part
    def add_footnote(
        self, *lines: str | Mapping[str, str], color: str | None = None,
        fontsize: float | None = None, bold: bool | None = None,
        italic: bool | None = None, underline: bool | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Add notes below the figure, after those that it writes by itself.

        Each call adds more. The other words set how all notes look.
        ``visible=False`` hides all of them, and ``plot.notes`` still has those of the
        figure.

        Args:
            *lines: The text of each note. A dictionary explains abbreviations:
                ``{"SD": "standard deviation"}``. They stand in one line with those that
                the figure explains by itself.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` hides it, ``True`` shows it.
        """
        words, where = locals(), "add_footnote()"
        lines = _spread(lines)
        texts = _texts(where, [one for one in lines if not isinstance(one, Mapping)])
        short = dict[str, str]()
        for one in lines:
            if isinstance(one, Mapping):
                short |= dict(zip(one, _texts(where, [*one.values()]), strict=True))
        more = {"lines": texts or None, "short": short or None}
        return self._say("add_footnote", {**words, **more})

    @part
    def grid(
        self, *, axis: Literal["x", "y"] | None = None, color: str | None = None,
        linewidth: float | None = None, linestyle: Linestyle | None = None,
        alpha: float | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Show the lines behind the data, at the numbers of the axes.

        ``.grid()`` shows them for both axes, ``.grid(axis="y")`` for one.

        Args:
            axis: ``"x"`` or ``"y"``. Default: both.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("grid", locals())

    @part
    def minor_grid(
        self, *, axis: Literal["x", "y"] | None = None, color: str | None = None,
        linewidth: float | None = None, linestyle: Linestyle | None = None,
        alpha: float | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Show finer lines between those of the grid, at the minor ticks.

        Args:
            axis: ``"x"`` or ``"y"``. Default: both.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("minor_grid", locals())

    @part
    def borders(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Draw a line around each plot.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("borders", locals())

    @part
    def axis_lines(
        self, *, axis: Literal["x", "y"] | None = None, color: str | None = None,
        linewidth: float | None = None, linestyle: Linestyle | None = None,
        alpha: float | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the lines of the axes and their ticks look.

        Args:
            axis: ``"x"`` or ``"y"``. Default: both.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("axis_lines", locals())

    @part
    def axis_labels(
        self, *, axis: Literal["x", "y"] | None = None, color: str | None = None,
        fontsize: float | None = None, bold: bool | None = None,
        italic: bool | None = None, underline: bool | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the labels of the axes look. Their text: ``x_axis(label=)``.

        Args:
            axis: ``"x"`` or ``"y"``. Default: both.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("axis_labels", locals())

    @part
    def tick_labels(
        self, *, axis: Literal["x", "y"] | None = None, color: str | None = None,
        fontsize: float | None = None, bold: bool | None = None,
        italic: bool | None = None, underline: bool | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the numbers along the axes look. To turn: ``x_axis(rotation=)``.

        Args:
            axis: ``"x"`` or ``"y"``. Default: both.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("tick_labels", locals())

    @part
    def panel_labels(
        self, *, align: Literal["left", "center", "right"] | None = None,
        color: str | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the labels of the panels look, and where they stand.

        Args:
            align: ``"center"``, the default, above the middle of the panel. ``"left"``
                is the default of ``.theme("journal")``. Or ``"right"``. The labels of
                ``venn`` and ``butterfly`` keep their place until you write a word here.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` hides it, ``True`` shows it.
        """
        if align and self._spec.name == "flow":
            raise InputError(
                "panel_labels(): the names of the stages stand at the left edge. Leave "
                "out align=."
            )
        return self._say("panel_labels", locals())

    @part
    def stripes(
        self, *, color: str | None = None, alpha: float | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Show a light ground behind every second row.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            alpha: How solid the color is, from 0 (invisible) to 1.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("stripes", locals())

    @part
    def legend(
        self, loc: Loc | tuple[float, float] | None = None, *, title: str | None = None,
        ncols: int | None = None, fontsize: float | None = None,
        color: str | None = None, bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, border: bool | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Choose the place of the legend.

        Without it the legend stands below the plot, in the middle.
        ``legend("lines")`` writes the name of each group at its line instead.

        Args:
            loc: ``"top"``, ``"bottom"``, ``"left"`` or ``"right"`` is outside the plot,
                in a space of its own. A corner such as ``"upper right"`` is inside.
                ``"lines"`` writes each name at its line. Two numbers are a place in the
                plot, from ``(0, 0)`` at the lower left to ``(1, 1)``.
            title: Title of the legend: before the names in one row, above them in a
                column. ``""`` leaves it out.
            ncols: Number of columns.
            fontsize: Size of its letters in points.
            color: Color of the letters.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            border: ``True`` draws a line around the legend, also around "Censored".
            visible: ``False`` hides the legend.
        """
        if isinstance(loc, tuple | list):
            self._checked_inside("legend()", loc)
        elif loc is not None and loc not in (*OUTSIDE, *Layout.INSIDE):
            raise InputError(
                f"legend(): {loc!r} is no place. "
                + nearest(loc, [*OUTSIDE, *Layout.INSIDE], "Places are")
            )
        if ncols is not None and (not isinstance(ncols, int) or ncols < 1):
            raise InputError(f"legend(): ncols= is 1 or more, not {ncols!r}.")
        self._checked_loc(loc)
        return self._say("legend", locals())

    @part
    def colorbar(
        self, loc: Literal["bottom", "top", "left", "right"] | None = None, *,
        label: str | None = None, limits: tuple[Any, Any] | None = None,
        ticks: Any = None, colors: Sequence[str] | None = None,
        fontsize: float | None = None, color: str | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set the colors that stand for numbers, and the strip that explains them.

        Without negative values, one color gets stronger with the number. With
        negative values, two colors meet at 0, and the same distance from 0 is equally
        strong on both sides.

        Args:
            loc: ``"bottom"``, ``"top"``, ``"left"`` or ``"right"`` of the plot.
            label: What the colors show, with its unit. ``""`` leaves it out.
            limits: The values at the two ends, ``(-20, 20)``. ``None`` leaves an end as
                it is, ``(0, None)``. A value beyond them has the color of the end, and
                its printed number stays. Figures with the same limits can be compared.
            ticks: ``"every 10"`` or a list ``[0, 25, 50]``.
            colors: Two colors, for the lowest and the highest value,
                ``["white", "darkgreen"]``, or three, for the lowest value, the middle
                and the highest value. If there are negative values, the middle is 0.
            fontsize: Size of its letters in points.
            color: Color of the letters.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` hides the strip. The cells keep their colors.
        """
        if loc not in (None, "bottom", "top", "left", "right"):
            raise InputError(
                f"colorbar(): {loc!r} is no place. "
                + nearest(loc, ["bottom", "top", "left", "right"], "Places are")
            )
        _shades.check(limits, colors)
        out = self._say("colorbar", locals())
        _shades.shade_of(out._spec, out._looks())  # a wrong tick is an error here
        return out

    # ---- how the data look

    @part
    def lines(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        missing: Literal["gap", "join"] | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the lines look, all or those of one group.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            missing: Where a visit has no value, ``"gap"`` interrupts the line and
                ``"join"`` leads it on to the next value.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        if missing not in (None, "gap", "join"):
            raise InputError(f"lines(): missing= is 'gap' or 'join', not {missing!r}.")
        return self._say("lines", locals())

    @part
    def fit_lines(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the lines through the points look, for example a regression line.

        The figure calculates them with ``fit="linear"`` or ``fit="loess"``. ``bands``
        is the area around them.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("fit_lines", locals())

    @part
    def points(
        self, *, color: str | None = None, marker: str | None = None,
        markersize: float | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the symbols look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            marker: The symbol: ``"circle"``, ``"square"``, ``"triangle"``,
                ``"triangle down"``, ``"diamond"``, ``"star"``, ``"plus"``,
                ``"cross"``, ``"x"`` or ``"line"``. With ``open``, only its edge:
                ``"open circle"``.
            markersize: Size of the symbols in points.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("points", locals())

    @part
    def bars(
        self, *, color: str | None = None, hatch: str | None = None,
        edgecolor: str | None = None, linewidth: float | None = None,
        alpha: float | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the bars look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            hatch: A pattern in the area, for example ``"/"``, ``"x"`` or ``"."``.
            edgecolor: Color of the outline. A white or very light area has a dark one
                by itself. ``"none"`` removes it.
            linewidth: Width of the outline in points. ``0``: none.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("bars", locals())

    @part
    def inner_bars(
        self, *, color: str | None = None, alpha: float | None = None,
        hatch: str | None = None, edgecolor: str | None = None,
        linewidth: float | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the thinner bars look that lie on the bars.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            alpha: How solid the color is, from 0 (invisible) to 1.
            hatch: A pattern such as ``"//"`` or ``".."``.
            edgecolor: Color of the outline. A white or very light area has a dark one
                by itself. ``"none"`` removes it.
            linewidth: Width of the outline in points. ``0``: none.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("inner_bars", locals())

    @part
    def cells(
        self, *, color: str | None = None, linewidth: float | None = None,
        alpha: float | None = None, hatch: str | None = None,
        edgecolor: str | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the cells look.

        Where the color of a cell shows a number, ``colorbar(colors=...)`` chooses it.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line between the cells in points.
            alpha: How solid the color is, from 0 (invisible) to 1.
            hatch: A pattern such as ``"//"`` or ``".."``.
            edgecolor: Color of the line between the cells, white at first. White or
                very light cells have a dark one by themselves. ``"none"`` removes it.
            group: Only the cells of this kind, by its name in the legend.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        spec = getattr(self, "_spec", None)
        if color is not None and spec is not None and spec.shades is not None:
            raise InputError(
                "cells(): here the color shows the value. Write "
                f'.colorbar(colors=["white", {color!r}]).'
            )
        kinds = [e.group for e in spec.entries if e.part == "cells"] if spec else []
        if color is not None and group is None and len(kinds) > 1:
            raise InputError(
                f"cells(): {' and '.join(map(repr, kinds))} would get the same color. "
                f"Say which one: group={kinds[-1]!r}."
            )
        return self._say("cells", locals())

    @part
    def areas(
        self, *, color: str | None = None, hatch: str | None = None,
        edgecolor: str | None = None, linewidth: float | None = None,
        alpha: float | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the areas look, such as stacked percentages or circles.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            hatch: A pattern in the area, for example ``"/"``, ``"x"`` or ``"."``.
            edgecolor: Color of the outline. A white or very light area has a dark one
                by itself. ``"none"`` removes it.
            linewidth: Width of the outline in points. ``0``: none.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this area, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("areas", locals())

    @part
    def bands(
        self, *, color: str | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Show the confidence intervals as areas behind the lines.

        In `means`, `concentration` and `hazard` they stand in place of the error bars.
        For both write ``.bands().error_bars()``. A visit that no line joins to another
        one keeps its error bar. In a radar plot, they are the areas within the lines.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("bands", locals())

    @part
    def boxes(
        self, *, color: str | None = None, hatch: str | None = None,
        edgecolor: str | None = None, linewidth: float | None = None,
        alpha: float | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the boxes look, from the first to the third quartile.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            hatch: A pattern in the area, for example ``"/"``, ``"x"`` or ``"."``.
            edgecolor: Color of the outline. A white or very light area has a dark one
                by itself. ``"none"`` removes it.
            linewidth: Width of the outline in points. ``0``: none.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("boxes", locals())

    @part
    def whiskers(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the lines beyond the boxes look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("whiskers", locals())

    @part
    def medians(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the medians look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("medians", locals())

    @part
    def means(
        self, *, color: str | None = None, marker: str | None = None,
        markersize: float | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Mark the means: symbols in a box plot, thick lines over the subjects.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            marker: The symbol: ``"circle"``, ``"square"``, ``"triangle"``,
                ``"triangle down"``, ``"diamond"``, ``"star"``, ``"plus"``,
                ``"cross"``, ``"x"`` or ``"line"``. With ``open``, only its edge:
                ``"open circle"``.
            markersize: Size of the symbols in points.
            linewidth: Width of the lines in points, where the means are lines.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        spec = getattr(self, "_spec", None)
        if spec is not None and (linewidth, linestyle) != (None, None):
            marks = [m for p in spec.panels for m in p.marks if m.part == "means"]
            if marks and all(m.shape != "line" for m in marks):
                word = "linestyle" if linewidth is None else "linewidth"
                raise InputError(
                    f"means(): {word}= is for lines. Here the means are symbols: "
                    "write marker= or markersize=."
                )
        return self._say("means", locals())

    @part
    def outliers(
        self, *, color: str | None = None, marker: str | None = None,
        markersize: float | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the values beyond the whiskers look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            marker: The symbol: ``"circle"``, ``"square"``, ``"triangle"``,
                ``"triangle down"``, ``"diamond"``, ``"star"``, ``"plus"``,
                ``"cross"``, ``"x"`` or ``"line"``. With ``open``, only its edge:
                ``"open circle"``.
            markersize: Size of the symbols in points.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("outliers", locals())

    @part
    def error_bars(
        self, *, times: Sequence[float] | None = None, color: str | None = None,
        linewidth: float | None = None, linestyle: Linestyle | None = None,
        alpha: float | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Show the confidence intervals, or what the figure asks for, as lines.

        Args:
            times: For curves, the times at which they stand, for example
                ``[6, 12, 24]``.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        if times is not None:
            times = _times_of(times)
            self._checked_times()
        return self._say("error_bars", locals())

    @part
    def censored(
        self, *, color: str | None = None, marker: str | None = None,
        markersize: float | None = None, alpha: float | None = None,
        border: bool | None = None, group: str | None = None,
        panel: str | Sequence[str] | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the marks of the censored subjects look.

        The word "Censored" stands beside 0, 0, or in the legend if a curve lies there.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            marker: The symbol, by default ``"plus"``. Others are ``"circle"``,
                ``"square"``, ``"triangle"``, ``"triangle down"``, ``"diamond"``,
                ``"star"``, ``"cross"``, ``"x"`` or ``"line"``. With ``open``, only its
                edge: ``"open circle"``.
            markersize: Size of the symbols in points.
            alpha: How solid the color is, from 0 (invisible) to 1.
            border: ``True`` draws a line around the word "Censored", ``False`` none.
                Default: as the legend.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        if border is not None and (group is not None or panel is not None):
            raise InputError(
                'censored(): border= belongs to the word "Censored", which is there '
                "once. Write it without group= and panel=."
            )
        return self._say("censored", locals())

    @part
    def marks(
        self, *, color: str | None = None, marker: str | None = None,
        markersize: float | None = None, alpha: float | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the marks of single events look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            marker: The symbol: ``"circle"``, ``"square"``, ``"triangle"``,
                ``"triangle down"``, ``"diamond"``, ``"star"``, ``"plus"``,
                ``"cross"``, ``"x"``, ``"line"`` or ``"arrow"``. With ``open``, only
                its edge: ``"open circle"``.
            markersize: Size of the symbols in points.
            alpha: How solid the color is, from 0 (invisible) to 1.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("marks", locals())

    @part
    def arrows(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the arrows look.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("arrows", locals())

    @part
    def reflines(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how all reference lines look. ``add_refline`` puts in a new one.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("reflines", locals())

    @part
    def shading(
        self, *, color: str | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how the shaded ranges look. ``add_shading`` puts in a new one.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("shading", locals())

    @part
    def brackets(
        self, *, color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set how all brackets look. ``add_bracket`` puts in a new one.

        Args:
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            linewidth: Width of the line in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        return self._say("brackets", locals())

    @part
    def text_columns(
        self, *columns: str | Mapping[str, str],
        loc: Literal["left", "right", "center"] | None = None,
        panel: str | Sequence[str] | None = None,
        color: str | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Choose, order and move the columns of text beside the plot.

        Args:
            *columns: The columns that are shown, in this order, for example
                ``"estimate", "p-value"``. The names of the rows always stay. To write
                your own label, use a dictionary: ``{"estimate": "HR (95% CI)"}``.
            loc: Moves these columns to the ``"left"`` or ``"right"`` of the plot. With
                two panels, ``"center"`` puts them between the two plots. The others
                stay.
            panel: Only for this panel, by its label, or for a list of them.
            color: Color of the letters.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            visible: ``False`` leaves these columns out, or all of them.
        """
        words = {"color": color, "fontsize": fontsize, "bold": bold, "italic": italic,
                 "underline": underline, "visible": visible}  # fmt: skip
        if columns or loc:
            words |= self._columns_said(columns, loc, panel, visible)
        return self._say("text_columns", {**words, "panel": panel})

    @part
    def data_labels(
        self, stats: Literal["n", "percent", "n (%)"] | None = None, *,
        format: str | None = None, color: str | None = None,
        fontsize: float | None = None, bold: bool | None = None,
        italic: bool | None = None, underline: bool | None = None,
        group: str | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set what the numbers at the data show, and how the texts look.

        Args:
            stats: For bars, cells and areas that count: ``"n"``, ``"percent"`` or
                ``"n (%)"``. The length of a bar does not change.
            format: Decimals of the percent, for example ``".0f"``. In a waterfall plot
                and a heat map of values, those of the value. Rounded as in the tables.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            group: Only this group, by its name in the figure.
            panel: Only this panel, by its label, or a list of them.
            visible: ``False`` hides it, ``True`` shows it.
        """
        words = locals()
        if stats is not None or format is not None:
            self._checked_labels(stats, format, group or "", panel or "")
        return self._say("data_labels", words)

    # ---- the axes

    def _axis(self, which: str, words: Mapping[str, Any]) -> Self:
        where = f"{which}_axis()"
        given = {k: v for k, v in words.items() if k not in ("self", "which")}
        limits = given.get("limits")
        if limits is not None and (
            not isinstance(limits, tuple | list) or len(limits) != 2
        ):
            raise InputError(
                f"{where}: limits= are two values, (0, 24). None leaves an end open: "
                "(0, None)."
            )
        if self._spec.paired and which == "x" and given.get("reverse") is not None:
            raise InputError(
                f"{where}: reverse=: the two sides go in opposite directions already. "
                "The first group of levels= stands at the left."
            )
        if self._spec.paired and which == "x" and limits and any(
            isinstance(v, int | float) and v < 0 for v in limits
        ):  # fmt: skip
            end = max(abs(v) for v in limits if isinstance(v, int | float))
            raise InputError(
                f"{where}: limits=: both sides start at 0. Write the range of one "
                f"side, (0, {end:g})."
            )
        for word in NOT_AROUND:
            if self._spec.round and given.get(word) is not None:
                raise InputError(
                    f"{where}: {word}=: not for a {self._spec.name} plot. Its rings "
                    "have limits=(0, 60) and ticks=[20, 40, 60]."
                )
        scale = given.get("scale")
        scales = "'linear', 'log' or 'equal'" if which == "x" else "'linear' or 'log'"
        if scale is not None and repr(scale) not in scales:
            raise InputError(f"{where}: scale= is {scales}, not {scale!r}.")
        axes = [getattr(p, which) for p in self._spec.panels]
        if scale == "equal" and not any(a.places or a.kind == "names" for a in axes):
            raise InputError(
                f'{where}: scale="equal" gives places equal distances, such as visits. '
                "This axis has no such places."
            )
        turn = given.get("rotation")
        if turn is not None and (
            not isinstance(turn, int | float) or not -90 <= turn <= 90
        ):
            raise InputError(
                f"{where}: rotation= is an angle from -90 to 90, not {turn!r}."
            )
        named = {
            getattr(p, which).kind for p in self._spec.panels
            if given.get("panel") in (None, p.name)
        } == {"names"}  # fmt: skip
        for word in ("limits", "ticks", "minor_ticks", "scale", "format"):
            if named and given.get(word) is not None:
                raise InputError(
                    f"{where}: {word}=: this axis shows names. Choose and order them "
                    "with levels=, where the figure is made."
                )
        if isinstance(given.get("minor_ticks"), Mapping):
            raise InputError(
                f"{where}: minor ticks have no labels. Write a list, "
                "minor_ticks=[1, 2, 4]."
            )
        measures = ("label", "limits", "ticks", "minor_ticks", "scale", "format")
        if which == "x" and given.get("panel") is None and any(
            given.get(word) is not None for word in measures
        ):  # fmt: skip
            self._one_x_axis(where)
        own = self._spec.matrix or "y" in self._spec.own
        if which == "y" and own and given.get("panel") is None and any(
            given.get(word) is not None for word in measures
        ):  # fmt: skip
            self._one_panel(where)
        out = self._say(f"{which}_axis", given)
        out._layout_of(ticks_only=True)
        return out

    @part
    def x_axis(
        self, *, label: str | None = None, ticks: Any = None, minor_ticks: Any = None,
        limits: tuple[Any, Any] | None = None,
        scale: Literal["linear", "log", "equal"] | None = None,
        format: str | None = None, rotation: float | None = None,
        reverse: bool | None = None, shared: bool | None = None,
        panel: str | Sequence[str] | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set the label, the ticks and the range of the x axis.

        Args:
            label: What the axis shows, with its unit. ``""`` leaves it out.
            ticks: ``"every 6"``, ``"0 to 24 by 3"``, a list ``[0, 6, 12]``, or names
                with their places ``{"Baseline": 0, "End": 24}``. For dates
                ``"every 3 months"``. For visits also their names, ``["Week 2"]``.
            minor_ticks: Short ticks between the others. ``4`` puts four between two
                ticks, ``True`` chooses, ``False`` leaves them out, ``"every 1"`` or a
                list says where.
            limits: First and last value, ``(0, 24)``. ``None`` leaves an end as it is,
                ``(0, None)``. Only the view changes, never a statistic.
            scale: ``"log"`` or ``"linear"``. For visits also ``"equal"``: the same
                distance between all, whatever their time.
            format: ``"percent"``, ``"power"`` for 10 with an exponent, a format of
                Python such as ``",.1f"``, or for dates ``"%d %b %Y"``.
            rotation: Angle of the labels, for example ``45`` or ``90``. Default: they
                turn only if they have no room.
            reverse: ``True`` turns the direction.
            shared: ``False`` gives each panel its own range.
            panel: Only for this panel, by its label, or for a list of them.
            visible: ``False`` hides the axis.
        """
        return self._axis("x", locals())

    @part
    def y_axis(
        self, *, label: str | None = None, ticks: Any = None, minor_ticks: Any = None,
        limits: tuple[Any, Any] | None = None,
        scale: Literal["linear", "log"] | None = None,
        format: str | None = None, reverse: bool | None = None,
        shared: bool | None = None, panel: str | Sequence[str] | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Set the label, the ticks and the range of the y axis. See ``x_axis``.

        Args:
            label: What the axis shows, with its unit. ``""`` leaves it out.
            ticks: ``"every 6"``, ``"0 to 24 by 3"``, a list ``[0, 6, 12]``, or names
                with their places ``{"Baseline": 0, "End": 24}``. For dates ``"every 3
                months"``.
            minor_ticks: Short ticks between the others. ``4`` puts four between two
                ticks, ``True`` chooses, ``False`` leaves them out, ``"every 1"`` or a
                list says where.
            limits: First and last value, ``(0, 24)``. ``None`` leaves an end as it is,
                ``(0, None)``. Only the view changes, never a statistic.
            scale: ``"log"`` or ``"linear"``.
            format: ``"percent"``, ``"power"`` for 10 with an exponent, a format of
                Python such as ``",.1f"``, or for dates ``"%d %b %Y"``.
            reverse: ``True`` turns the direction.
            shared: ``False`` gives each panel its own range.
            panel: Only for this panel, by its label, or for a list of them.
            visible: ``False`` hides the axis.
        """
        return self._axis("y", locals())

    def _second_axis(self, which: str, words: Mapping[str, Any]) -> Self:
        where, first = f"{which}2_axis()", f"the {which} axis of this figure"
        kinds = {getattr(p, which).kind for p in self._spec.panels}
        if kinds & {"names", "none"}:
            raise InputError(
                f"{where}: {first} shows no numbers, so there is no second one."
            )
        for word in ("multiply", "add"):
            v = words[word]
            number = isinstance(v, Real) and not isinstance(v, bool)
            if v is not None and (not number or (word == "multiply" and v <= 0)):
                above = " above 0" * (word == "multiply")
                raise InputError(f"{where}: {word}= is a number{above}, not {v!r}.")
        given = {k: v for k, v in words.items() if k != "which"}
        given["visible"] = given["visible"] is not False
        out = self._say(f"{which}2_axis", given)
        said = out._looks().words(f"{which}2_axis")
        if another_unit(said) and "date" in kinds:
            raise InputError(f"{where}: {first} shows dates, which have no other unit.")
        if another_unit(said) and "label" not in said:
            raise InputError(
                f'{where}: this axis has another unit. Name it with label="Years".'
            )
        out._layout_of(ticks_only=True)
        return out

    @part
    def x2_axis(
        self, *, label: str | None = None, multiply: float | None = None,
        add: float | None = None, ticks: Any = None, minor_ticks: Any = None,
        format: str | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Repeat the x axis at the top, as it is or in another unit.

        It never shows other data. A second scale for other data would let two lines
        cross where nothing crosses: draw two panels instead.

        Args:
            label: What the axis shows, for example ``"Years"``. Needed with another
                unit.
            multiply: The number at the top is the number at the bottom times this:
                ``1 / 12`` for months to years.
            add: Added after that: ``multiply=1.8, add=32`` for Celsius to Fahrenheit.
            ticks: As in ``x_axis``, in the unit of this axis: ``"every 1"``.
            minor_ticks: As in ``x_axis``.
            format: As in ``x_axis``.
            visible: ``False`` hides the axis.
        """
        return self._second_axis("x", locals())

    @part
    def y2_axis(
        self, *, label: str | None = None, multiply: float | None = None,
        add: float | None = None, ticks: Any = None, minor_ticks: Any = None,
        format: str | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Repeat the y axis at the right, as it is or in another unit.

        It never shows other data. A second scale for other data would let two lines
        cross where nothing crosses: draw two panels instead.

        Args:
            label: What the axis shows, for example ``"Glucose (mmol/L)"``. Needed with
                another unit.
            multiply: The number at the right is the number at the left times this:
                ``0.0555`` for glucose from mg/dL to mmol/L.
            add: Added after that: ``multiply=1.8, add=32`` for Celsius to Fahrenheit.
            ticks: As in ``y_axis``, in the unit of this axis: ``"every 2"``.
            minor_ticks: As in ``y_axis``.
            format: As in ``y_axis``.
            visible: ``False`` hides the axis.
        """
        return self._second_axis("y", locals())

    # ---- rows and results

    def _columns_said(
        self, columns: Sequence[str | Mapping[str, str]], loc: str | None,
        panel: Any, visible: bool | None,
    ) -> dict[str, Any]:  # fmt: skip
        where = "text_columns()"
        if loc not in (None, "left", "right", "center"):
            raise InputError(
                f"{where}: loc= is 'left', 'right' or 'center', not {loc!r}."
            )
        if loc and not columns:
            raise InputError(f'{where}: name the columns that move, "estimate".')
        have = {
            c.key: c for p in self._spec.panels if panel in (None, p.name)
            for c in p.columns
        }  # fmt: skip
        chosen: dict[str, str | None] = {}
        for one in columns:
            pairs = one.items() if isinstance(one, Mapping) else [(one, None)]
            for word, head in pairs:
                if word not in have:
                    raise InputError(
                        f"{where}: there is no column {word!r}. "
                        + nearest(word, [*have], "The columns are")
                    )
                chosen[word] = head
        before = self._looks().words("text_columns", panel=panel or "")
        free: dict[str, str | None] = {
            k: None for k, c in have.items() if not (c.first or c.hidden)
        }
        now: dict[str, str | None] = before.get("columns") or free
        if visible is False:
            if first := [k for k in chosen if have[k].first]:
                raise InputError(f"{where}: the names of the rows, {first[0]!r}, stay.")
            left = {k: v for k, v in now.items() if k not in chosen}
            return {"columns": left or {"": None}, "visible": None}
        if not loc:
            return {"columns": chosen}
        sides = {**before.get("sides", {}), **dict.fromkeys(chosen, loc)}
        # A column that moves to the other side stands there as it is named.
        rest = {k: v for k, v in now.items() if k not in chosen}
        moved = {k: v or now.get(k) for k, v in chosen.items()}
        return {"columns": {**rest, **moved}, "sides": sides}

    @part
    def axis_table(
        self, *rows: str | Mapping[str, str], at: Any = None,
        beside: bool | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, color: str | None = None,
        visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """The numbers below the axis, such as the number at risk (risk table).

        In a horizontal figure they are columns at the right, each number beside its box
        or bar.

        Args:
            *rows: For curves ``"at risk"``, ``"events"`` and ``"censored"``. For means
                and box plots any statistic, such as ``"n"`` or ``"mean (sd)"``, and
                with ``.add_comparison()`` also ``"p-value"``. To write your own
                label, use a dictionary: ``{"at risk": "Still in study"}``.
            at: Their places on the axis, ``at=[0, 12, 24]``. The ticks move there too.
            beside: ``True`` puts each number right below its box, if the groups stand
                side by side. Default: a row for each group.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            color: Color of the letters.
            visible: ``False`` leaves the rows out.
        """
        below = self._spec.below
        assert below is not None
        chosen: dict[str, str] = {}
        for row in _spread(rows):
            for word, head in (
                row.items() if isinstance(row, Mapping) else [(row, None)]
            ):
                word = _spelled(word, below.heads)
                if need := below.needs.get(word):
                    raise InputError(f"axis_table(): {word!r} {need}")
                if word not in below.heads:
                    raise InputError(
                        f"axis_table(): {word!r} is not known here. "
                        + nearest(word, below.heads, "Write")
                    )
                chosen[word] = below.heads[word] if head is None else str(head)
        if beside is not None and self._spec.horizontal:
            raise InputError(
                f"axis_table(beside={beside}): in a horizontal figure each number "
                "stands at the right of its box or bar already. Leave out beside=."
            )
        if beside and not self._spec.beside:
            raise InputError(
                "axis_table(beside=True): here no groups stand side by side. That is "
                "so in a box plot with by= and x=."
            )
        words = {"rows": chosen or None, "beside": beside, "fontsize": fontsize,
                 "bold": bold, "italic": italic, "underline": underline,
                 "color": color, "visible": visible,
                 "at": None if at is None else True}  # fmt: skip
        out = self._say("axis_table", words)
        if at is None:
            return out
        return out.y_axis(ticks=at) if self._spec.horizontal else out.x_axis(ticks=at)

    @part
    def add_stats(
        self, *statistics: str | Mapping[str, str],
        loc: Loc | tuple[float, float] | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, color: str | None = None,
        border: bool | None = None, visible: bool | None = None,
    ) -> Self:  # fmt: skip
        """Print statistics beside the names in the legend: median, events, area.

        The first call replaces those that the figure prints by itself, and every
        further call adds more. What ``add_comparison`` adds stays in any case.
        ``plot.results`` has all of them as a data frame, not rounded, printed or not.

        Args:
            *statistics: For example ``"median"``, ``"hazard ratio"``, ``"p-value"``, or
                ``"at 12"`` for a time of ``times=``. The level of an interval can stand
                in the word, ``"median (90% ci)"``, and is then that of the whole
                figure. To write your own label, use a dictionary:
                ``{"events": "Deaths / N"}``.
            loc: A corner of the plot such as ``"upper right"``, instead of the legend.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            color: Color of the letters.
            border: ``True`` draws a line around them, if ``loc`` puts them into the
                plot.
            visible: ``False`` leaves them out.
        """
        every = [s.results for s in (self._spec, *self._spec.others) if s.results]
        known = {k: v for one in every for k, v in one.heads.items()}
        can = self._comparable
        chosen: dict[str, str | None] = {}
        for one in _spread(statistics):
            for word, head in (
                one.items() if isinstance(one, Mapping) else [(one, None)]
            ):
                word = _spelled(word, (*known, *every[0].missing))
                word, level = word_level("add_stats()", word, known, can)
                can = with_level(can, level, "add_stats()") if can else None
                late = word not in known and re.match(r"at \d", word)
                need = every[0].missing.get("at" if late else word)
                # A comparison may come later. The figure asks for it when it is drawn.
                if need and word not in known and not can_add(self._comparable, word):
                    raise InputError(f"add_stats(): {word!r} needs {need}.")
                if word in Layout.INSIDE:
                    raise InputError(f"add_stats(): for its place write loc={word!r}.")
                if word not in known and not need:
                    raise InputError(
                        f"add_stats(): {word!r} is not known here. "
                        + nearest(word, known, "Write")
                    )
                chosen[word] = None if head is None else str(head)
        if loc is not None:
            self._checked_inside("add_stats()", loc)
        elif border and not self._looks().words("add_stats").get("loc"):
            raise InputError(
                'add_stats(): border= needs a place in the plot, loc="upper right". In '
                "the legend the border is that of .legend(border=True)."
            )
        heads = {k: v for k, v in chosen.items() if v is not None}
        if chosen:  # after the first call, each one adds
            before = self._looks().words("add_stats")
            chosen = {**dict.fromkeys(before.get("statistics") or ()), **chosen}
            heads = {**(before.get("heads") or {}), **heads}
        out = self
        if can and can is not self._comparable:
            out = cast(Self, again(self, can, self._compared))
        words = {
            "statistics": tuple(chosen) or None, "heads": heads or None, "loc": loc,
            "fontsize": fontsize, "bold": bold, "italic": italic,
            "underline": underline, "color": color, "border": border,
            "visible": visible,
        }  # fmt: skip
        return out._say("add_stats", words)

    @known_words
    def add_comparison(
        self, *statistics: str, reference: str | None = None, tests: str | None = None,
        strata: str | Sequence[str] | None = None,
        favors: Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Compare the groups with one of them.

        All groups stay in the figure. The curves of survival print the result in the
        legend, box plots, means and bars print the p-values below the axis, and
        ``dots`` gets a second plot. ``plot.results`` has the numbers, not rounded.

        All subjects together, and groups that combine others such as "Any dose", take
        no part in a test.

        Args:
            *statistics: What is calculated. Box plots, means and bars: ``"p-value"``.
                Curves: ``"hazard ratio (ci)"``, also ``"hazard ratio (90% ci)"``, and
                ``"p-value"``. Dots:
                ``"difference (ci)"``, ``"risk ratio (ci)"`` or ``"odds ratio (ci)"``,
                also with a level and a method: ``"difference (90% newcombe ci)"``.
            reference: The group that the others are compared with, for example
                ``"Placebo"``. ``"all pairs"`` compares every two groups, for
                ``.add_bracket()``. Without it, the ``"p-value"`` of ``survival`` tests
                all groups at once.
            tests: The test for the p-value. Box plots: ``"wilcoxon"``, the default, or
                ``"t test"``. Means: the one that fits ``stats``. Bars:
                ``"chi-square"``, the default, or ``"fisher"``. Survival:
                ``"log-rank"``, the default, ``"wilcoxon"``, ``"tarone-ware"`` or
                ``"peto"``.
            strata: For ``survival``: variables such as the site. The groups are
                compared inside each of their values, ``strata=["SITE", "SEX"]``.
            favors: For ``dots``: the texts below the axis of the comparison, at the
                left and at the right of the line, for example
                ``("More with placebo", "More with the drug")``.
        """
        said = _spread(statistics)
        return cast(Self, compared(self, said, reference, tests, favors, strata))

    # ---- new things

    def _checked_place(
        self, name: str, axis: str, there: Any, value: Any, part: str
    ) -> None:
        """A number among names is most often meant for the other axis."""
        if part != "reflines" or there.kind != "names" or text_of(value) in there.names:
            return
        if isinstance(value, int | float):
            other = {"x": "y", "y": "x"}[axis]
            raise InputError(
                f"{name}: the {axis} axis shows names. Write {other}={value!r} for a "
                f"line at this value, or a name, {axis}={there.names[0]!r}."
            )

    def _add_ref(
        self, part: str, x: Any, y: Any, label: str, panel: Any,
        look: Mapping[str, Any],
    ) -> Self:  # fmt: skip
        name = "add_refline()" if part == "reflines" else "add_shading()"
        if (x is None) == (y is None):
            raise InputError(f"{name}: write x= or y=, one of them.")
        if panel is not None:
            self._checked_panel(name, panel)
        elif y is not None:
            self._one_panel(name)
        else:
            self._one_x_axis(name)
        axis, value = ("x", x) if y is None else ("y", y)
        at = tuple(value) if part == "shading" else (value,)
        key = f"{part}-{len(self._spec.refs)}"
        ref = Ref(axis, at, label or "", panel, key)
        same = (r for r in self._spec.refs if replace(r, key=key) == ref)
        if old := next(same, None):  # two equal ones are one, with the new look
            return self._say(part, look, key=old.key)
        spec = self._spec.each(lambda s: replace(s, refs=(*s.refs, ref)))
        layout = Layout(spec, self._looks(), WIDE * 72, None)
        for p in spec.panels:
            if panel in (None, p.name):
                for v in at:
                    layout.place(axis, getattr(p, axis), v)
                    self._checked_place(name, axis, getattr(p, axis), v, part)
        out = self._with(_spec=spec)
        return out._say(part, look, key=key) if any(
            v is not None for v in look.values()) else out  # fmt: skip

    @part
    def add_refline(
        self, *, x: Any = None, y: Any = None, label: str | None = None,
        color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Put in a line at a value, behind the data. On bars it lies in front.

        The same line twice is one line, with the last look.

        Args:
            x: Place on the x axis: a number, a date or a name such as ``"Week 12"``. A
                list is a line at each value, ``x=[4, 12, 20]``.
            y: Place on the y axis, or a list of them. Write ``x`` or ``y``.
            label: Text at each line, outside the plot, so that it covers nothing.
            color: Color of the line.
            linewidth: Its width in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only in this panel, by its label, or in a list of them.
        """
        if not isinstance(label, str | None):
            raise InputError(
                "add_refline(): label= is one text. For another text at each line "
                "write one .add_refline() for each."
            )
        look = {
            "color": color, "linewidth": linewidth, "linestyle": linestyle,
            "alpha": alpha,
        }  # fmt: skip
        out = self
        for one in _each_value("x", x):
            for other in _each_value("y", y):
                out = out._add_ref("reflines", one, other, label or "", panel, look)
        return out

    @part
    def add_shading(
        self, *, x: tuple[Any, Any] | None = None, y: tuple[Any, Any] | None = None,
        label: str | None = None, color: str | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Shade the range between two values, behind the data.

        For example ``.add_shading(x=(0, 6), label="Treatment")``.

        Args:
            x: First and last value on the x axis, as the axis shows them. Two names,
                ``("Week 8", "Week 16")``, are shaded with all that stands there.
            y: First and last value on the y axis. In a forest plot the names of the
                first and the last row.
            label: A text at the top of the range.
            color: A name such as ``"gray"``, or a code such as ``"#1D4E9E"``.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only this panel, by its label, or a list of them.
        """
        for value in (x, y):
            if value is not None and (
                not isinstance(value, tuple | list) or len(value) != 2
            ):
                raise InputError("add_shading(): a range is two values, x=(0, 6).")
        return self._add_ref(
            "shading", x, y, label or "", panel, {"color": color, "alpha": alpha}
        )

    @part
    def add_text(
        self, label: str, *, x: Any = None, y: Any = None,
        loc: Loc | tuple[float, float] | None = None,
        arrow_to: tuple[Any, Any] | None = None, align: str | None = None,
        border: bool = False, color: str | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None, panel: str | Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        r"""Write a text into the plot: at a place of the data, or in a corner.

        A number that the figure calculates itself, such as a hazard ratio, is better in
        ``.add_stats(loc="upper right")``: it changes with the data, and a typed one
        does not.

        Args:
            label: The text. ``\n`` starts a new line.
            x: Its place on the x axis, as the axis shows it, for example ``12``, a date
                or ``"Week 12"``. ``y`` belongs to it.
            y: Its place on the y axis. In a forest plot the name of a row, ``"Women"``.
            loc: Instead of ``x`` and ``y`` a corner of the plot, for example
                ``"upper right"``, with the words of ``.legend()``. The text gets a
                white ground.
            arrow_to: The point that an arrow goes to from the text, as x and y of the
                axes, for example ``(9, 48)``. ``.arrows()`` sets how it looks.
            align: At ``x`` and ``y``, which end of the text stands there: ``"left"``,
                ``"center"`` or ``"right"``. Default: ``"center"``. With ``loc``, how
                its lines stand below each other. Default: ``"left"``.
            border: ``True`` draws a line around the text, on a white ground.
            color: Of the text and its arrow: a name such as ``"gray"``, or a code such
                as ``"#1D4E9E"``.
            fontsize: Size of the letters in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
            panel: Only this panel, by its label, or a list. Default: all panels.
        """
        from ._own import text_mark

        where, places = "add_text()", [x, y] if loc is None else []
        if loc in OUTSIDE:
            raise InputError(
                f"{where}: {loc!r} is outside the plot. A text above it is "
                '.title("..."), one below it .add_footnote("...").'
            )
        if loc is not None:
            self._checked_inside(where, loc)
            if x is not None or y is not None:
                raise InputError(f"{where}: write loc=, or x= and y=, and not both.")
        elif x is None or y is None:
            raise InputError(
                f"{where}: say where the text stands, with x= and y=, or in a corner, "
                'loc="upper right".'
            )
        if arrow_to is not None:
            if not isinstance(arrow_to, tuple | list) or len(arrow_to) != 2:
                raise InputError(
                    f"{where}: arrow_to= is the x and the y of a point, such as "
                    f"arrow_to=(9, 48), not {arrow_to!r}."
                )
            places += arrow_to
        if not label and (loc is not None or arrow_to is None):
            raise InputError(f"{where}: the text is empty.")
        if panel is not None:
            self._checked_panel(where, panel)
        elif places:
            self._one_panel(where)
            self._one_x_axis(where)
        if align is None:
            align = "center" if loc is None else "left"
        if align not in ("left", "center", "right"):
            raise InputError(f"{where}: align= is 'left', 'center' or 'right'.")
        checked(where, "border", border)
        key = f"text-{len(self._says)}"
        layout = Layout(self._spec, self._looks(), WIDE * 72, None)
        done, lost = [], None
        for one in (replace(self._spec, others=()), *self._spec.others):
            first = next(p for p in one.panels if panel in (None, p.name))
            try:
                at = [
                    layout.place("xy"[i % 2], (first.x, first.y)[i % 2], v)
                    for i, v in enumerate(places)
                ]
            except InputError as problem:  # the row stands in another picture
                lost = problem
                done.append(one)
                continue
            if not all(map(math.isfinite, at)):
                raise InputError(f"{where}: {places!r} is no place in the plot.")
            split = 2 if loc is None else 0
            mark = text_mark(
                label, at[:split], key=key, align=align, border=border, loc=loc,
                arrow_to=tuple(at[split:]) or None,
            )  # fmt: skip
            done.append(one.with_marks(cast(str | None, panel), mark))
        if lost and not any(m.key == key for s in done for p in s.panels
                            for m in p.marks):  # fmt: skip
            raise lost
        out = self._with(_spec=replace(done[0], others=tuple(done[1:])))
        look = {"color": color, "fontsize": fontsize, "bold": bold, "italic": italic,
                "underline": underline}  # fmt: skip
        if arrow_to is not None:
            out = out._say("arrows", {"color": color}, key=key)
        return out._say("data_labels", look, key=key)

    def _each_bracket(self, words: Mapping[str, Any]) -> Self:
        """One for every two groups that were compared there and have none yet."""
        from ._bracket import WHERE, NotComparedError, compared_pairs, noted

        out, wrong = self, list[NotComparedError]()
        for pair in compared_pairs(self._spec, self._comparable):
            try:
                out = out._one_bracket(*pair, rest=True, **words)
            except NotComparedError as error:  # not at this place
                wrong.append(error)
        if out is self:
            raise InputError(str(wrong[0]))
        old, new = (sum(len(s.brackets) for s in one._spec.pictures())
                    for one in (self, out))  # fmt: skip
        if old == new:
            raise InputError(
                f"{WHERE}: these groups have brackets already. Write .add_bracket() "
                'once. Their look: .brackets(color="gray").'
            )
        for one in wrong:
            out = out._with(_spec=noted(out._spec, one.note))
        return out

    def _one_bracket(
        self, first: str, second: str, *, text: str, x: Any, y: Any, panel: Any,
        color: Any, linewidth: Any, linestyle: Any, alpha: Any, rest: bool = False,
        **letters: Any,
    ) -> Self:  # fmt: skip
        """At two groups, in every place where they were compared."""
        from ._bracket import on_every_page

        if panel is not None:
            self._checked_panel("add_bracket()", panel)
        spec, key = on_every_page(
            self._spec, self._looks(), WIDE * 72, rest, first, second, text, x, y,
            panel,
        )  # fmt: skip
        look = {
            "color": color, "linewidth": linewidth, "linestyle": linestyle,
            "alpha": alpha,
        }  # fmt: skip
        out = self._with(_spec=spec)._say("brackets", look, key=key)
        return out._say("data_labels", letters, key=key)

    @part
    def add_bracket(
        self, first: str | None = None, second: str | None = None, *,
        text: str = "p = {p-value}", x: Any = None, y: Any = None,
        panel: str | Sequence[str] | None = None, color: str | None = None,
        linewidth: float | None = None, linestyle: Linestyle | None = None,
        alpha: float | None = None, fontsize: float | None = None,
        bold: bool | None = None, italic: bool | None = None,
        underline: bool | None = None,
    ) -> Self:  # fmt: skip
        """Connect two groups with a line and a text above them.

        Without names, ``.add_bracket()``, each comparison of ``.add_comparison()`` gets
        one, if it has none yet.

        It stands higher than all boxes, whiskers, symbols and texts between the two,
        and never on a reference line. Several lie above each other. In a horizontal
        figure they stand at the right.

        Args:
            first: One of the two, for example ``"Placebo"``. Default: all groups that
                were compared, a bracket for each two of them.
            second: The other, for example ``"High Dose"``.
            text: What stands above the line. ``{p-value}`` is that of
                ``.add_comparison()``.
                Your own text is possible too: ``text="n.s."``.
            x: Place on the x axis, if each place has several groups, for example
                ``x="Week 12"``. Default: every place where the two were compared.
            y: The same in a horizontal figure, where the places stand at the y axis.
            panel: Only in this panel, by its label, or in a list of them.
            color: Color of the line.
            linewidth: Its width in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            alpha: How solid the color is, from 0 (invisible) to 1.
            fontsize: Size of the text in points.
            bold: ``True`` writes bold letters, ``False`` normal ones.
            italic: ``True`` writes italic letters.
            underline: ``True`` draws a line below the letters.
        """
        words = {k: v for k, v in locals().items() if k not in BOTH}
        from ._bracket import NotComparedError

        if first is None and second is None:
            return self._each_bracket(words)
        if first is None or second is None:
            raise InputError(
                "add_bracket(): name two groups, or none for a bracket at each "
                "comparison."
            )
        try:
            return self._one_bracket(first, second, **words)
        except NotComparedError as error:
            raise InputError(str(error)) from None

    @part
    def add_line(
        self, data: Any = None, *, y: Any, x: Any = None, by: str | None = None,
        low: str | None = None, high: str | None = None, label: str | None = None,
        color: str | None = None, linewidth: float | None = None,
        linestyle: Linestyle | None = None, marker: bool | str | None = None,
        markersize: float | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Put in lines through your own numbers, one for each group.

        Args:
            data: Data frame with the numbers. Default: that of the figure. With
                ``panels=``, a row goes to the panel that the same variable of ``data``
                names. Without this variable, the rows stand in every panel. In a figure
                of ``ts.subject_data``, rows with the id of a subject need neither
                the variable of the groups nor that of the panels.
            y: Variable with the values. Without a data frame, a list of numbers.
            x: Variable with the places. Default: that of the figure.
            by: Variable with the groups. Default: that of the figure.
            low: Variable with the lower limits of an interval. It is drawn as a band.
            high: Variable with the upper limits.
            label: Name in the legend, if there are no groups.
            color: One color for all of them.
            linewidth: Width in points.
            linestyle: ``"solid"``, ``"dashed"``, ``"dotted"``, ``"dashdot"``, or your
                own: ``(8, 2)`` is a line of 8 and a gap of 2, times the line width.
            marker: ``True`` puts a symbol at each value, another one for each group. Or
                its name, for example ``"circle"``.
            markersize: Size of the symbols in points.
            alpha: How solid the color is, from 0 (invisible) to 1.
            panel: Only in this panel, by its label, or in a list of them.
        """
        from ._own import add

        out: Self = add(self, "lines", locals())
        return out

    @part
    def add_points(
        self, data: Any = None, *, y: Any = None, x: Any = None, by: str | None = None,
        where: Mapping[str, Any] | None = None,
        low: str | None = None, high: str | None = None, label: str | None = None,
        color: str | None = None, marker: str | None = None,
        markersize: float | None = None, alpha: float | None = None,
        panel: str | Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Put in a symbol for each of your numbers. See ``add_line``.

        ``low`` and ``high`` draw an interval through each symbol. Where a group such as
        "Total" holds the rows of several treatments, a symbol stands at both. Where
        the groups share one place, as on a curve, each symbol is drawn once.

        Args:
            data: Data frame with the numbers. Default: that of the figure. With
                ``panels=``, a row goes to the panel that the same variable of ``data``
                names. Without this variable, the rows stand in every panel. In a figure
                of ``ts.subject_data``, rows with the id of a subject need neither
                the variable of the groups nor that of the panels. Rows without the id
                can be means of a group, so they stand at this group only, and not at
                "Total".
            y: Variable with the values. Default: that of a box plot, of lines, of means
                or of a scatter plot. Without a data frame, a list of numbers.
            x: Variable with the places. Default: that of the figure.
            by: Variable with the groups. Default: that of the figure.
            where: Only the rows with these values, for example ``{"sex": "F"}`` or
                ``{"change": ">=20"}``. All conditions must be true. In a figure of
                ``ts.subject_data``, the variables of the subjects can be named too.
                With ``pages=``, each page gets those of its own rows.
            low: Variable with the lower limits of an interval. It is drawn as a line.
            high: Variable with the upper limits.
            label: Name in the legend. The symbols of all groups are then the same.
            color: One color for all of them.
            marker: The symbol: ``"circle"``, ``"square"``, ``"triangle"``,
                ``"triangle down"``, ``"diamond"``, ``"star"``, ``"plus"``,
                ``"cross"``, ``"x"`` or ``"line"``. With ``open``, only its edge:
                ``"open circle"``.
            markersize: Size of the symbols in points.
            alpha: How solid the color is, from 0 (invisible) to 1. For many symbols.
            panel: Only in this panel, by its label, or in a list of them.
        """
        from ._own import add

        out: Self = add(self, "points", locals())
        return out

    @part
    def add_bars(
        self, data: Any = None, *, y: Any, x: Any = None, by: str | None = None,
        low: str | None = None, high: str | None = None, label: str | None = None,
        color: str | None = None, alpha: float | None = None, hatch: str | None = None,
        edgecolor: str | None = None, linewidth: float | None = None,
        panel: str | Sequence[str] | None = None,
    ) -> Self:  # fmt: skip
        """Put in a bar for each of your numbers, groups side by side. See ``add_line``.

        ``low`` and ``high`` draw an interval at the end of each bar.

        Args:
            data: Data frame with the numbers. Default: that of the figure. With
                ``panels=``, a row goes to the panel that the same variable of ``data``
                names. Without this variable, the rows stand in every panel. In a figure
                of ``ts.subject_data``, rows with the id of a subject need neither
                the variable of the groups nor that of the panels.
            y: Variable with the values. Without a data frame, a list of numbers.
            x: Variable with the places. Default: that of the figure.
            by: Variable with the groups. Default: that of the figure.
            low: Variable with the lower limits of an interval. It is drawn as a line.
            high: Variable with the upper limits.
            label: Name in the legend, if there are no groups.
            color: One color for all of them.
            alpha: How solid the color is, from 0 (invisible) to 1.
            hatch: A pattern in the area, for example ``"/"``, ``"x"`` or ``"."``.
            edgecolor: Color of the outline. ``"none"``: no outline.
            linewidth: Width of the outline in points. ``0``: none.
            panel: Only in this panel, by its label, or in a list of them.
        """
        from ._own import add

        out: Self = add(self, "bars", locals())
        return out

    @part
    def add_table(
        self, data: Any = None, *, text: str, x: str | None = None,
        by: str | None = None, label: str | None = None,
    ) -> Self:  # fmt: skip
        """Put a row of your numbers for each group below the axis.

        A group without a number in the data gets no row.

        Args:
            data: Data frame with one row for each group and place. With ``panels=``,
                it has the same variable too, or the numbers stand below every panel.
            text: Variable that is printed, for example ``text="n"``.
            x: Variable with the places. Default: that of the figure.
            by: Variable with the groups. Default: that of the figure.
            label: Label of the rows. Default: the name of the variable.
        """
        from ._own import add_table

        out: Self = add_table(self, data, text, x, by, label)
        return out

    # ---- the whole figure

    def theme(self, theme: Literal["clinical", "journal", "fda"] | Any = None) -> Self:
        """Give the figure a look as a whole. It never changes what is calculated.

        What the figure itself says lies on top, wherever ``.theme()`` stands. To give
        the same steps to several figures, write a function for ``.pipe()``. The theme
        of the study, ``safety.theme(ours)``, lies below: its texts, decimals and
        footnotes stay, also with ``"journal"``.

        Args:
            theme: ``"clinical"``, the default, or ``"journal"``: Times New Roman, and
                the title below the figure on one line,
                ``Figure 1. Survival by sex``. ``"fda"``: this line in bold above the
                figure, as in the safety guide of the FDA.
                Or your own: a ``tabreport.Theme``, or any object that has some of the
                attributes ``font``, ``fontsize``, ``color``, ``colors``,
                ``linestyles``, ``markers`` and ``hatches``. The last four are lists in
                the order of the groups, as in ``.groups()``.
        """
        says = on_top(self._study_theme, theme)
        if not any("colors" in say.words for say in says):
            says = (*(s for s in self._theme if s.part == "group"), *says)
        return self._with_theme(says)._with(_themed=True)

    def pipe(self, function: Callable[..., Self], /, *args: Any, **words: Any) -> Self:
        """Apply your own function to the figure, within the chain.

        ``plot.pipe(house_style, 9)`` is the same as ``house_style(plot, 9)``. Use it
        for steps that several figures share.

        Args:
            function: It gets the figure first, and returns a figure.
            *args: What else it gets.
            **words: The same, by name.
        """
        out: Any = called(function)(self, *args, **words)
        if not isinstance(out, Figure):
            raise InputError(
                f"pipe(): the function must return a figure, not a "
                f"{type(out).__name__}. Write return in front of its last line."
            )
        return cast(Self, out)

    @known_words
    def precision(self, *, p: str | None = None, estimate: str | None = None) -> Self:
        """Set the number of decimals, as in a table.

        Args:
            p: The format of the p-values, ``".4f"`` for four decimals. Smaller values
                print as ``<0.0001``. A figure without this step prints three.
            estimate: The format of the estimates and their limits in a forest plot of
                a data frame, ``".1f"`` for one decimal. Without this step it prints
                two.
        """
        given = {"p": p, "estimate": estimate}
        said = {k: checked_format(k, v) for k, v in given.items() if v is not None}
        if not said:
            raise InputError(
                'precision(): write which numbers, .precision(p=".4f") for p-values.'
            )
        if p is not None:
            self._check_prints_p(p)
        if estimate is not None and self._spec.name != "forest":
            raise InputError(
                "precision(): estimate= is for the numbers that a forest plot prints "
                "beside its rows. This figure has none."
            )
        if estimate is not None and self._make is None:
            measure = str(self._spec.statistics[0]["statistic"])
            # "difference at 6" has no name of its own in .precision().
            word = measure.replace(" ", "_") if is_statistic(measure) else "estimate"
            raise InputError(
                "precision(): this forest plot prints the texts of its table. Write "
                f'.precision({word}="{estimate}") after the table, before forest().'
            )
        return cast(Self, with_formats(self, said))

    def _check_prints_p(self, p: str) -> None:
        if not self._can_print_p() and self._prints_p():
            raise InputError(
                "precision(): this figure calculates no p-value. If it comes from a "
                f'table, write .precision(p="{p}") after the table.'
            )
        if not self._can_print_p():
            name = self._spec.name
            raise InputError(
                "precision(): " + (
                    "this figure calculates no p-value." if name == "figure"
                    else f"a {name} plot prints no p-value."
                    if name != "forest" else
                    "this forest plot has no p-value that is a number. A text is "
                    "printed as it is in the data."
                )
            )  # fmt: skip

    def _prints_p(self) -> bool:
        every = (self._spec, *self._spec.others, *self._beside)
        return any(row.get("statistic") == P for s in every for row in s.statistics)

    def _can_print_p(self) -> bool:
        if (can := self._comparable) is None:
            return self._make is not None and self._prints_p()
        return self._prints_p() or bool(can_add(can, P))

    @part
    def replace_text(self, changes: Mapping[str, str]) -> Self:
        """Print another text in place of one in the figure.

        Args:
            changes: The text as it stands in the figure, then the new one:
                ``{"Number at risk": "Patients at risk"}``. An empty text removes it. A
                text that is not there is an error when the figure is drawn.
        """
        if not isinstance(changes, Mapping) or not changes:
            raise InputError(
                "replace_text() takes a dictionary, the old text first: "
                '.replace_text({"Number at risk": "Patients at risk"}).'
            )
        return self._say("replace_text", {"changes": dict(changes)})

    @part
    def formats(self, *, decimal_mark: Literal[".", ","] | None = None) -> Self:
        """Print numbers with a decimal comma.

        Args:
            decimal_mark: ``","`` prints 1,5 instead of 1.5.
        """
        if decimal_mark not in (".", ","):
            raise InputError("formats(): write decimal_mark=',' or decimal_mark='.'.")
        return self._say("formats", {"decimal_mark": decimal_mark})

    @known_words
    def layout(
        self, *, width: float | str | None = None, height: float | str | None = None,
        columns: int | None = None,
    ) -> Self:  # fmt: skip
        """Set the size of the figure. The letters keep their size.

        Args:
            width: In inches, or a text with a unit, ``"89mm"``. Default: 7.2 inches.
            height: The same, or ``"auto"``: as high as its parts need. This is the
                default.
            columns: How many panels stand beside each other.
        """
        now = self._size
        size = (
            now[0] if width is None else length(width, "width"),
            now[1] if height is None else None if height == "auto"
            else length(height, "height"),
        )  # fmt: skip
        if columns is not None and (not isinstance(columns, int) or columns < 1):
            raise InputError(f"layout(): columns= is 1 or more, not {columns!r}.")
        spec = self._spec
        alone = spec.stacked or (spec.sheet is not None and len(spec.panels) < 2)
        if (columns or 1) > 1 and (alone or [p.name for p in spec.panels] == [""]):
            raise InputError(
                f"layout(): columns= puts panels beside each other. A {spec.name} plot "
                "has none that can stand so."
                if alone else
                "layout(): columns= puts panels beside each other. This figure has "
                "one plot only: panels= makes more."
            )  # fmt: skip
        return self._with(_size=size, _across=columns or self._across)

    def customize(self, function: Callable[..., Any]) -> Self:
        """Change the finished picture with matplotlib, for what no method can do.

        ``function(figure, axes)`` is called each time the figure is drawn. ``axes`` is
        a list, if there are several panels.

        Args:
            function: Takes the figure and the axes of matplotlib. What it returns is
                ignored.
        """
        if not callable(function):
            raise InputError("customize(): give a function, function(figure, axes).")
        return self._with(_change=(*self._change, function))

    # ---- to read

    @property
    def numbers(self) -> Any:
        """The numbers that are drawn, as a data frame, not rounded."""
        rows = [r for s in (self._spec, *self._spec.others) for r in s.numbers]
        return frame(rows, self._spec)

    @property
    def results(self) -> Any:
        """The statistics of this figure as a data frame, printed or not."""
        rows = [r for s in (self._spec, *self._spec.others) for r in s.statistics]
        return frame(rows, self._spec)

    @property
    def notes(self) -> tuple[str, ...]:
        """The notes below the figure, such as excluded subjects and methods."""
        found = [n for p in self._pages() for n in p._layout_of().notes]
        return tuple(dict.fromkeys(found))

    @property
    def alt(self) -> str:
        """What the figure shows, in words, for people who cannot see it."""
        looks, texts = self._looks(), []
        for page in self._pages():
            found = page._spec.results
            texts.append(page._shows() + (found.medians(looks) if found else ""))
        return "\n".join(texts)

    def _shows(self) -> str:
        """The first sentence of ``alt``."""
        spec, visible = self._spec, self._looks().visible
        text = spec.alt or f"{spec.name} plot"
        for axis in (p.y for p in spec.panels):
            text = text.replace(axis.label, spec.label_of(axis, visible))
        return text

    # ---- to draw

    def _looks(self) -> Looks:
        """A theme first, then the words of this figure."""
        theme = self._each_group(self._theme, theme=True)[0]
        says = (*self._study, *theme, *self._each_group(self._says)[0])
        return Looks(says, dict(self._spec.parts))

    def _layout_of(
        self, width: float | None = None, height: float | None = None,
        ticks_only: bool = False,
    ) -> Page:  # fmt: skip
        """``width``, ``height``: in inches, instead of the size of the figure."""
        looks = self._looks()
        w = (width or self._size[0] or self._wide(looks)) * 72
        h = height or self._size[1]
        size = (w, None if h is None else h * 72)
        if ticks_only:  # a wrong word is an error where it stands, a size is not
            try:
                return arrange(self._spec, looks, (max(w, 720.0), None), self._across)
            except TooSmall:
                return Page(0, 0)
        self._all_compared(looks)
        try:
            page = arrange(self._spec, looks, size, self._across)
        except TooSmall as error:
            if w < WIDE * 72 and not (width or self._size[0]):
                return self._layout_of(WIDE, height)
            raise self._needs(error, looks, size) from None
        self._all_there(page, looks, w)
        asked = any(s.part == "legend" and s.words.get("loc") for s in self._says)
        if asked and not (self._spec.entries or self._spec.results):
            page.warnings += (
                "legend(): this figure has nothing that a legend could explain."
                if len(self._spec.panels) < 2 else
                "legend(): each group has its own panel, and its name stands above it.",
            )  # fmt: skip
        for text in page.warnings:
            warn(text)
        return page

    def _wide(self, looks: Looks) -> float:
        """In inches, if nobody said how wide the figure is."""
        spec = self._spec
        if spec.wide_with is not None:
            return min(spec.wide_with(looks), WIDE)
        return spec.wide or WIDE

    def _all_compared(self, looks: Looks) -> None:
        """``.add_stats("hazard ratio")`` needs a comparison, before it or after it."""
        if "p" in (self._formats or {}) and not self._prints_p():
            raise InputError(
                'precision(): there is no p-value yet. Add .add_comparison("p-value").'
            )
        every = [s.results for s in (self._spec, *self._beside) if s.results]
        for word in looks.words("add_stats").get("statistics") or ():
            if any(word in one.heads for one in every):
                continue
            need = f"needs {every[0].missing.get(word)}."
            if self._compared:
                added = can_add(self._comparable, word)
                need = f'was not compared. Add .add_comparison("{added}").'
            raise InputError(f"add_stats(): {word!r} {need}")

    def _all_there(self, page: Page, looks: Looks, wide: float) -> None:
        """Every text to change must be there. Those of a study may be missing.

        One of several subjects may lack a text that another one has.
        """
        says = [s.words["changes"] for s in self._says if s.part == "replace_text"]
        lost = [old for one in says for old in one if old not in page.seen]
        if not lost:
            return
        seen = dict(page.seen)
        for spec in self._beside:
            with contextlib.suppress(TooSmall):  # its own picture says so
                seen |= arrange(spec, looks, (wide, None), self._across).seen
        for old in lost:
            if old not in seen:
                begins = [t for t in seen if old and t.startswith(f"{old} (")]
                words = [t for t in seen if re.search("[^\\W\\d_]{2}", t)]
                raise InputError(
                    f"replace_text(): the figure has no text {old!r}. "
                    + (f"Write the whole text, {begins[0]!r}." if begins else
                       nearest(old, sorted(words, key=len), "Its texts are"))
                )  # fmt: skip

    def _needs(
        self, error: TooSmall, looks: Looks, size: tuple[float, float | None]
    ) -> InputError:
        """Which size would do. It is tried, so that the answer is true."""
        wide, high = size
        for step in range(60):
            if high is None and not error.more[0]:
                high = 144.0  # it grows below
            # A plot gets only a part of what the page gets. Small steps give the
            # least size; go in longer ones if they do not arrive.
            faster = max(1, step - 20)
            wide += faster * error.more[0]
            high = None if high is None else high + faster * error.more[1]
            if not any(error.more) or max(wide, high or 0) > 60 * 72:
                break
            wide, high = _up(wide), None if high is None else _up(high)
            try:
                arrange(self._spec, looks, (wide, high), self._across)
            except TooSmall as again:
                error = again
                continue
            said = [f"width={wide / 72:.1f}"] if wide > size[0] else []
            if high is not None and high > (size[1] or 0):
                said.append(f"height={high / 72:.1f}")
            return InputError(
                f"{self._spec.name} plot: {error.what}. Write .layout("
                f"{', '.join(said)}), or smaller letters, .font(fontsize=...)."
            )
        return InputError(
            f"{self._spec.name} plot: {error.what}. Write smaller letters, "
            ".font(fontsize=...), or show less."
        )

    def _bytes(self, kind: str, dpi: float = 300, page: Page | None = None) -> bytes:
        from ._paint import as_bytes, as_one_pdf

        if kind == "pdf" and len(pages := self._pages()) > 1:
            sheets = [(p._layout_of(), p._looks()) for p in pages]
            return as_one_pdf(sheets, dpi, pages[0].alt, self._change)
        page = page or self._layout_of()
        return as_bytes(page, self._looks(), kind, dpi, self.alt, self._change)

    @known_words
    def save(self, *files: str | os.PathLike[str], dpi: float = 300) -> Self:
        """Save the figure as PDF, PNG, SVG, TIFF, EPS or HTML files.

        Args:
            *files: One or more paths, for example ``"os.pdf", "os.png"``. The extension
                sets the format. In an HTML file, the values appear when you point at
                them. If the figure has several pictures, one PDF holds all of them,
                each on a page. For a file each, write what they differ in in braces:
                the variable of the subject, group or page, ``"profile-{patient}.png"``,
                or the number of the page, ``"swimmer-{page}.png"``.
            dpi: Resolution of a PNG or TIFF file, in dots per inch.

        Returns:
            The figure itself.
        """
        pages, every = self._pages(), list[tuple[Figure, str]]()
        for path in _files(files, dpi):
            paths = [_filled(path, p._spec.file) for p in pages]
            if {*paths} == {path} and _kind(path) == "pdf":
                every.append((self, path))
                continue
            if len({one.casefold() for one in paths}) < len(pages):
                raise InputError(self._same_file(path, paths))
            every += zip(pages, paths, strict=True)
        _folders([path for _, path in every])
        for page, path in every:
            page._save(path, dpi)
        return self

    def _same_file(self, path: str, paths: Sequence[str]) -> str:
        """Why two pictures would be written into one file."""
        words = " and ".join(
            f"{{{word}}}" for word in self._pages()[0]._spec.file or ["id"]
        )
        if {*paths} == {path}:
            name, braces = Path(path), words.replace(" and ", "-")
            return (
                f"save(): this figure has {len(paths)} pictures. Write "
                f'save("{name.stem}-{braces}{name.suffix}"), and each gets its own '
                f'file, or save("{name.stem}.pdf"), and one file holds all of them.'
            )
        seen = [one.casefold() for one in paths]
        twice = next(p for i, p in enumerate(paths) if p.casefold() in seen[:i])
        return (
            f"save(): two pictures would have the same file name, {twice!r}. Write "
            f"all that they differ in: {words}."
        )

    def show(self, *, names: bool = False) -> Any:
        """Show the figure in a notebook. ``names=True`` writes the method at each part.

        Look there for the name of a part, then type it: ``plot.legend(...)``.

        Args:
            names: ``True`` writes the method at each part.
        """
        if not names:
            return self
        from ._names import with_names

        return with_names(self._pages()[0])

    def __tabreport__(self) -> dict[str, Any]:
        """The figure for `tabreport`: ``tr.Report(figure)``."""
        from ._report import told

        return told(self)

    def _repr_png_(self) -> bytes:
        return self._pages()[0]._bytes("png", 192)

    def _repr_html_(self) -> str:
        if len(pages := self._pages()) > 1:
            return "\n".join(p._repr_html_() for p in pages)
        page = self._layout_of()
        data = base64.b64encode(self._bytes("png", 192, page)).decode()
        return (
            f'<img alt="{html.escape(self.alt)}" width="{round(page.width * 96 / 72)}" '
            'style="max-width:100%;height:auto;background:#fff" '
            f'src="data:image/png;base64,{data}">'
        )

    def __repr__(self) -> str:  # noqa: D105
        if len(pages := self._pages()) > 1:
            return "\n".join(map(repr, pages))
        page = self._layout_of()
        first = (
            f"{self._shows()}, {page.width / 72:.3g} x {page.height / 72:.3g} inches"
        )
        return "\n".join([first, *page.notes])


def _each_value(word: str, said: Any) -> list[Any]:
    """One value, or those of a list or a column, each of them once."""
    if said is None or isinstance(said, str) or not isinstance(said, Iterable):
        return [said]
    if not (values := [*said]):
        raise InputError(f"add_refline(): {word}= is an empty list.")
    once = {float(v) if isinstance(v, Real) else repr(v): v for v in values}
    return [*once.values()]


def _texts(where: str, lines: Sequence[Any]) -> tuple[str, ...]:
    for one in lines:
        if not isinstance(one, str):
            raise InputError(f"{where}: a line is a text, not {one!r}.")
    return tuple(lines)


def _spread(given: Sequence[Any]) -> tuple[Any, ...]:
    """``title(["a", "b"])`` is ``title("a", "b")``."""
    alone = len(given) == 1 and isinstance(given[0], list | tuple)
    return (*given[0],) if alone else (*given,)


def _spelled(word: Any, known: Iterable[str]) -> Any:
    """``"Median"`` is ``"median"``, if only one word is meant."""
    if not isinstance(word, str) or word in (every := [*known]):
        return word
    same = [one for one in every if one.casefold() == word.strip().casefold()]
    return same[0] if len(same) == 1 else word


def called(function: Any) -> Callable[..., Any]:
    """What ``.pipe()`` gets."""
    if not callable(function):
        raise InputError(f"pipe(): give a function, not {function!r}.")
    return cast(Callable[..., Any], function)


def _folders(paths: Sequence[str]) -> None:
    for path in paths:
        folder = Path(path).expanduser().parent
        if not folder.is_dir():
            raise InputError(
                f"save(): the folder {str(folder)!r} does not exist. Make it first."
            )


def _files(files: Sequence[Any], dpi: Any) -> list[str]:
    """The names, all of them checked before the first file is written."""
    if (
        isinstance(dpi, bool)
        or not isinstance(dpi, Real)
        or not 0 < float(dpi) < math.inf
    ):
        raise InputError(f"save(): dpi= is a number above 0, not {dpi!r}.")
    if not files:
        raise InputError('save(): write the name of the file, save("figure.pdf").')
    names: list[str] = []
    for one in files:
        if not isinstance(one, str | os.PathLike):
            raise InputError(f"save(): a file has a name, not {one!r}.")
        name = os.fspath(one)
        _kind(name)
        if name.casefold() in map(str.casefold, names):
            raise InputError(f"save(): {name!r} is there twice.")
        names.append(name)
    return names


def _kind(name: str) -> str:
    """The format of a file, by the end of its name."""
    kind = Path(name).suffix.lower().lstrip(".")
    kind = "tiff" if kind == "tif" else kind
    if kind not in ("pdf", "png", "svg", "tiff", "eps", "html"):
        raise InputError(
            f"save(): {Path(name).name!r} must end in .pdf, .png, .svg, .tiff, .eps or "
            ".html."
        )
    return kind


def _filled(path: str, known: Mapping[str, str]) -> str:
    """The path with the subject in place of ``{id}``. No subject opens a folder."""

    def one(found: re.Match[str]) -> str:
        if found[1] not in known:
            raise InputError(
                f"save(): {{{found[1]}}} is not known. "
                + nearest(found[1], known, "Write")
            )
        return re.sub(r'[\\/:*?"<>|]', "-", known[found[1]])

    return re.sub(r"\{([^{}]*)\}", one, path) if known else path


def _up(points: float) -> float:
    """To the next tenth of an inch, which is what the message says."""
    import math

    return math.ceil(points / 7.2 - 1e-6) * 7.2


_LENGTH = re.compile(r"(\d+(?:\.\d+)?)\s*(mm|cm|in|inch|inches|pt)")
UNITS = {"mm": 1 / 25.4, "cm": 1 / 2.54, "pt": 1 / 72}


def length(said: Any, word: str) -> float:
    """Inches: ``3.5``, ``"89mm"``."""
    value = None
    if isinstance(said, str) and (found := _LENGTH.fullmatch(said.strip())):
        value = float(found[1]) * UNITS.get(found[2], 1.0)
    elif isinstance(said, int | float) and not isinstance(said, bool):
        value = float(said)
    if value is None:
        raise InputError(
            f'layout(): {word}= is a number of inches or a text such as "89mm", not '
            f"{said!r}."
        )
    if not 0.8 <= value <= 60:
        more = f' Did you mean "{said:g}mm"?' if isinstance(said, int | float) else ""
        raise InputError(f"layout(): {word}= must be from 0.8 to 60 inches.{more}")
    return value


def frame(rows: Sequence[Mapping[str, Any]], spec: Spec) -> Any:
    """Rows as a data frame of the library that the data came from."""
    import narwhals.stable.v2 as nw

    from ._base import _kind_of, _plain

    names = list(dict.fromkeys(k for r in rows for k in r))
    columns = {k: [_plain(r.get(k)) for r in rows] for k in names}
    for k in spec.dates & columns.keys():
        columns[k] = _dates.objects(columns[k])
    schema = {k: _kind_of(v) for k, v in columns.items()}
    for k in spec.dates & columns.keys():
        if not any(columns[k]):  # no value tells that it is a column of dates
            schema[k] = nw.Date()
    for k, kind in schema.items():
        if kind == nw.Float64():
            columns[k] = [None if v is None else float(v) for v in columns[k]]
    data = spec.data
    own: Any = nw.get_native_namespace(data.frame) if data is not None else "pandas"
    if data is None or hasattr(data.native, "loc"):  # pandas has no days
        for k, kind in schema.items():
            schema[k] = nw.Datetime() if kind == nw.Date() else kind
            if kind == nw.Int64() and None in columns[k]:  # nor missing integers
                schema[k] = nw.Float64()
            if kind == nw.String() and None in columns[k]:  # it would be "None"
                schema[k] = nw.Object()
    return nw.from_dict(columns, schema=schema, backend=own).to_native()
