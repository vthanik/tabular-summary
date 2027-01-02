"""A place for every text of a figure. Here nothing is drawn, only measured.

From left to right first, because the names and numbers beside a plot do not depend on
its height. Then the marks of the x axis, then what stands below, then the height of
the plots, and last the marks of the y axis, which take the room that was kept for
their widest texts. A note that is written on the way starts another round. A choice
only goes forward, from one line to several lines to turned, so the rounds end.
"""

from __future__ import annotations

import functools
import math
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from itertools import pairwise, product
from numbers import Real
from typing import Any, cast

import numpy as np
from tabreport._resolve import is_number

from .. import _abbreviations
from .._ask import listed
from .._data import Floats, Mask, text_of
from .._errors import InputError
from .._print import with_comma
from . import _axes, _dates, _labels, _measure, _parts
from ._base import spread
from ._colors import INK, SCALE, SOFT, brightness
from ._measure import DOWN, UP, Font, Line, plain, width
from ._pages import filled, heading, title_lines
from ._parts import LETTERS, PARTS, SHIFT, Looks
from ._read import in_text
from ._shades import Shade, letters_on, shade_of
from ._spec import Axis, Below, Entry, Mark, Panel, Ref, Spec, TextColumn

_SHORT = re.compile(r"(?:: |; )([^,;]+), ([^;]+?)(?=; |\.$)")
"""In a line of abbreviations: the short form and its meaning."""
_TEX = re.compile(r"\$[^$]*[\\^_][^$]*\$")
_NUMBERS = re.compile(r"(NE|NA|[\d\s.,;()/%<>\N{INFINITY}\N{MINUS SIGN}-])*")
_ONE_NUMBER = re.compile(r"-?[\d,]*\.?\d+")
_MINUS = re.compile(r"(?<![\w.)-])-(?=[\d\N{INFINITY}])")
"""The hyphen before a number. The one in "2024-01-31" or "3-8" stays."""
_LEVEL = re.compile(r"\d+\.\d+% CI")
PAD = 5.0
INSET = 5.0
"""From the border of a legend to its texts."""
"""Free edge around everything, in points."""
EDGE = 5.0
"""Between the edge of the plot and what stands in its corner."""
HEAD = 5.5
"""Length of the head of an arrow."""
SAME_PLACE = 3.0
"""Symbols that are nearer than this, in points, lie on each other."""
TICK = 3.5
SMALL_TICK = 2.0
AIR = 2.5
"""Between a tick and its text."""
APART = 5.0
"""The least between two texts of a line."""
MORE = 0.7
"""So much higher is a row beside the plot for each further line of its texts."""
LEAST = (54.0, 48.0)
AWAY = 5.0
"""So far from the end of its spoke stands a name."""
"""A plot is not smaller than this."""
KEY = {"line": 24.0, "point": 8.0, "fill": 12.0, "text": 0.0}
"""Width of the sample before a name in the legend."""
SIGNS = {
    "o": "Circles", "s": "Squares", "D": "Diamonds", "d": "Diamonds", "^": "Triangles",
    "v": "Triangles", "X": "Crosses", "x": "Crosses", "*": "Stars", "P": "Plus signs",
    "+": "Plus signs",
}  # fmt: skip
"""How a note calls the symbols."""
ARROW = 0.035
"""Length of the arrow at a bar that goes on, as a share of the x axis."""
EVERYBODY = "All"
"""The name of the only group, if nobody asked for groups."""
ROUNDS = 6
SIDES = ("left", "right", "top", "bottom")
"""The places of a legend in a space of its own."""
NARROW = ((False, 0.38, False, 12.0), (True, 0.38, False, 12.0),
          (True, 0.3, False, 10.0), (True, 0.22, False, 8.0),
          (True, 0.22, True, 7.0))  # fmt: skip
"""Columns of text give room to the plot, step by step: headings on more lines, names
of rows on more lines (a share of the page), an interval below its estimate, and less
space between them."""


TRIES = 6
"""So often the names of a cloud of points are placed anew, if one has no room."""


class TooSmall(InputError):  # noqa: N818
    """The figure has no room for a text."""

    def __init__(self, what: str, more_width: float = 0.0, more_height: float = 0.0):
        super().__init__(what)
        self.what, self.more = what, (more_width, more_height)


# ---- what the layout gives


@dataclass(frozen=True)
class Text:
    """One line of text. ``x``, ``y``: where its base line begins."""

    x: float
    y: float
    line: Line
    font: Font
    part: str
    rotation: float = 0.0
    panel: str = ""
    axis: str = ""

    @property
    def corners(self) -> Floats:
        """Of the letters, for the check that nothing covers another."""
        w, a = width(self.line, self.font), math.radians(self.rotation)
        low, high = -DOWN * self.font.size, UP * self.font.size
        box = np.array([(0, low), (w, low), (w, high), (0, high)])
        turn = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        out: Floats = box @ turn + [self.x, self.y]
        return out


@dataclass(frozen=True)
class Stroke:
    """A straight line of the frame: an axis, a tick, a line of the grid."""

    x: float
    y: float
    x2: float
    y2: float
    look: Mapping[str, Any]
    behind: bool = False
    part: str = ""
    axis: str = ""


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float
    look: Mapping[str, Any]
    behind: bool = True
    part: str = ""


@dataclass(frozen=True)
class Key:
    """The sample in the legend."""

    x: float
    y: float
    """The middle of its left end."""
    entry: Entry
    size: float
    """How wide, in points."""
    part: str = "legend"


@dataclass
class Scale:
    """From the data to a part of the plot, 0 to 1."""

    low: float
    high: float
    log: bool = False
    reverse: bool = False
    steps: tuple[float, ...] = ()
    """These places have equal distances. What lies between two stays between them."""
    on_log: Mapping[float, float] = field(default_factory=dict)
    """See ``Axis.on_log``. The ends are where these values stand."""

    def __call__(self, value: Any) -> Any:
        ends = np.array([self.low, self.high])
        v = self.moved(value)
        if self.log:
            with np.errstate(all="ignore"):
                v, ends = np.log(np.where(v > 0, v, np.nan)), np.log(ends)
        elif self.steps:
            v, ends = self.even(v), self.even(ends)
        out = (v - ends[0]) / (ends[1] - ends[0])
        return 1 - out if self.reverse else out

    def moved(self, value: Any) -> Floats:
        """The same values, but those of ``on_log`` where they stand."""
        v = np.asarray(value, float)
        if not self.on_log:
            return v
        return np.select([v == k for k in self.on_log], [*self.on_log.values()], v)

    def even(self, value: Any) -> Floats:
        return stretched(value, self.steps, range(len(self.steps)))

    def back(self, value: Any) -> Floats:
        return stretched(value, range(len(self.steps)), self.steps)


@dataclass
class Again(Scale):
    """Of a second axis: its own numbers, at the places of the first one."""

    first: Scale = field(default_factory=lambda: Scale(0.0, 1.0))
    multiply: float = 1.0
    add: float = 0.0

    def __call__(self, value: Any) -> Any:
        return self.first((np.asarray(value, float) - self.add) / self.multiply)


@dataclass
class Side:
    """One axis of a panel, resolved."""

    axis: Axis
    said: Mapping[str, Any]
    scale: Scale
    places: list[float] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    small: list[float] = field(default_factory=list)


@dataclass
class Plot:
    """The place of one panel. All in points from the lower left of the page."""

    panel: Panel
    row: int
    column: int
    x: Side
    y: Side
    left: float = 0.0
    bottom: float = 0.0
    wide: float = 0.0
    high: float = 0.0
    x_shown: bool = True
    y_shown: bool = True
    x2: Side | None = None
    """The second axis at the top, and ``y2`` at the right."""
    y2: Side | None = None
    marks: tuple[Mark, ...] = ()
    reach: tuple[float, float] = (0.0, 0.0)
    """From the left to the right end of what belongs to it, with its texts."""
    shrunk: float = 1.0
    """See ``Panel.widest``."""
    arrows: list[tuple[Mark, float, float, int]] = field(default_factory=list)
    """Intervals that go on beyond the axis: where, and to which side."""
    tops: list[tuple[float, float, float]] = field(default_factory=list)
    """What stands on bars: left and right end, and top."""
    lows: list[tuple[float, float, float]] = field(default_factory=list)
    """The same below bars that go down: left and right end, and bottom."""

    @property
    def on_top(self) -> bool:
        """Do the texts of the x axis stand above the plot?"""
        return self.x.axis.top and self.x_shown

    @property
    def label_room(self) -> float:
        """For the label under the axis: further than the plot, if it has room there."""
        half = self.left + self.wide / 2
        return max(self.wide, 2 * min(half - self.reach[0], self.reach[1] - half))

    def holds(self, x: Any, y: Any) -> Any:
        """Which of these places lie within the axes? Also those that are no number."""
        a, b = self.x.scale(x), self.y.scale(y)
        real = np.isfinite(np.asarray(x, float) + np.asarray(y, float))
        with np.errstate(invalid="ignore"):
            here = (abs(a - 0.5) < 0.5 + 1e-9) & (abs(b - 0.5) < 0.5 + 1e-9)
        return ~real | here

    def at(self, x: Any, y: Any) -> tuple[Any, Any]:
        """A place of the data on the page."""
        return (
            self.left + self.x.scale(x) * self.wide,
            self.bottom + self.y.scale(y) * self.high,
        )


@dataclass
class Page:
    """Everything with its place. ``_paint`` draws exactly this."""

    width: float
    height: float
    plots: list[Plot] = field(default_factory=list)
    texts: list[Text] = field(default_factory=list)
    strokes: list[Stroke] = field(default_factory=list)
    boxes: list[Box] = field(default_factory=list)
    keys: list[Key] = field(default_factory=list)
    marks: list[Mark] = field(default_factory=list)
    """In points of the page, for figures without axes."""
    notes: tuple[str, ...] = ()
    by_size: tuple[str, ...] = ()
    """Those of the notes that another size of the figure can change."""
    warnings: tuple[str, ...] = ()
    seen: dict[str, None] = field(default_factory=dict)
    """All texts, as they were before ``.replace_text()``."""
    shade: Shade | None = None
    """The colors of cells that show a number."""


# ---- the legend, measured before it has a place


@dataclass
class _Block:
    """A group of texts and samples, from its upper left corner."""

    texts: list[tuple[float, float, Line, Font, str]] = field(default_factory=list)
    keys: list[tuple[float, float, Entry, float]] = field(default_factory=list)
    boxes: list[tuple[float, float, float, float, Mapping[str, Any]]] = field(
        default_factory=list
    )
    """Of the color bar."""
    wide: float = 0.0
    high: float = 0.0
    border: bool = False

    def text(
        self, x: float, y: float, line: Line, font: Font, part: str = "legend",
        align: str = "left",
    ) -> None:  # fmt: skip
        """``y``: the middle of the line, from the top."""
        w = width(line, font)
        x -= {"left": 0.0, "center": w / 2, "right": w}[align]
        self.texts.append((x, y, line, font, part))
        self.wide = max(self.wide, x + w)


@dataclass
class _Column:
    """One column of text, measured."""

    column: TextColumn
    side: str
    head: list[Line]
    cells: list[tuple[Font, float, list[Line]]]
    size: float


def readable(font: Font, ground: str) -> Font:
    """White letters on a dark ground, unless the user chose a color."""
    from matplotlib.colors import to_hex

    dark = brightness(to_hex(ground)) < 0.18 and font.color == Font().color
    return replace(font, color="#FFFFFF") if dark else font


def another_unit(said: Mapping[str, Any]) -> bool:
    """Does a second axis show other numbers than the first?"""
    return bool(said.get("multiply", 1) != 1 or said.get("add", 0) != 0)


def middle(y: float, font: Font) -> float:
    """The base line of a text whose letters stand around this height."""
    return y - 0.36 * font.size


# ---- the layout


class Layout:
    def __init__(
        self, spec: Spec, looks: Looks, wide: float, high: float | None,
        across: int | None = None,
    ) -> None:  # fmt: skip
        self.spec = spec = _labels.relabeled(spec, looks)
        self.looks = looks
        self.wide, self.high, self.across = wide, high, across
        self.base = looks.base()
        self.notes: list[str] = []
        self.by_size: set[str] = set()
        """Those of them that another size can change, such as texts without room."""
        self.warnings: list[str] = []
        self.levels: dict[str, int] = {}
        """By panel: so many brackets stand above each other."""
        self.said_formats = looks.words("formats")
        self.new_texts = {
            old: new for say in looks.says if say.part == "replace_text"
            for old, new in say.words["changes"].items()
        }  # fmt: skip
        self.seen: dict[str, None] = {}
        self.turned: dict[Any, int] = {}
        self.most: dict[Any, int] = {}
        self.lines_named = False
        self.legend_side = ""
        self.inner: _Block | None = None
        self.corner = True
        """Does the key of the censored subjects stand in a corner of the plot?"""
        self.censored_key: Entry | None = None
        self.heights: dict[int, float] = {}
        """By row of panels: the least height that a round gave its plots."""
        self.above: dict[str, float] = {}
        """By panel: the room that brackets need above the plot."""
        self.beneath: dict[str, float] = {}
        """By panel: the room that numbers and symbols at bars need below the plot."""
        self.aside: dict[str, float] = {}
        """By panel: the room that brackets need at the right of a horizontal plot."""
        self.margin = 0.0
        """The free space at the ends of the x axes, as a share, for groups that stand
        beside each other. Only a drawn plot shows how much they need."""
        self.narrow = 0
        self.upright = False
        """Are the numbers below the axis turned, as the names of narrow columns?"""
        self.row_ends: dict[int, Floats] = {}
        """By row of panels: where its rows of text begin. One with two lines is
        higher."""
        self.outside: Counter[str] = Counter()
        """Symbols and bars that lie beyond an axis."""
        self.cut: set[str] = set()
        """Parts that an axis cuts."""
        self.lying: float | None = 0.0
        """The angle of the numbers on upright bars. ``None``: they have no room."""
        self.no_log = 0
        self.cut_bars = 0
        """Symbols at 0 or below on a log axis."""
        self.arrows: dict[str, dict[str, None]] = {}
        """What the arrows at the start and at the end of bars say."""
        self.shade = shade_of(spec, looks)

    # ---- texts of the user

    def own(self, text: str) -> str:
        """The words that the user wrote instead."""
        self.seen[text] = None
        new = self.new_texts.get(text, text)
        if new and _TEX.search(new):
            says = (
                f"{new!r} has $...$, which is printed as it stands. For a raised or "
                'lowered letter write tr.markdown("kg/m^2^") or tr.markdown("H~2~O").'
            )
            self.warnings.append(says)
        if text not in self.new_texts and "\N{MINUS SIGN}" in text:
            typed = text.replace("\N{MINUS SIGN}", "-")  # what a keyboard has
            if typed in self.new_texts:
                self.seen[typed] = None
                new = self.new_texts[typed]
        return filled(new or "", self.spec)

    def number(self, text: str) -> str:
        """A text that we made of numbers, with the decimal mark of the user.

        A single number stays: ``texts({"0": ...})`` is a new name for a group.
        """
        alone = bool(_ONE_NUMBER.fullmatch(text))
        if self.said_formats.get("decimal_mark") == ",":
            text = with_comma(text)
        if _NUMBERS.fullmatch(text):
            text = _MINUS.sub("\N{MINUS SIGN}", text)
        return text if alone else self.own(text)

    def label(self, count: int, of: int, group: str = "", panel: str = "") -> str:
        """The number at a bar or an area, in the words of ``.data_labels()``."""
        said = self.looks.words("data_labels", group, panel)
        return self.number(_labels.label((count, of), said, self.spec.labels))

    def cell(self, text: str) -> str:
        """The same for a text beside the plot. It may be of the data: "v1.2"."""
        return self.number(text) if _NUMBERS.fullmatch(text) else self.own(text)

    def lines(self, text: str, font: Font, room: float | None = None) -> list[Line]:
        return _measure.lines(self.own(text), font, room) if text else []

    # ---- all of it

    def page(self) -> Page:
        if self.spec.sheet is not None:
            return self._sheet()
        for _ in range(ROUNDS):
            before = ([*self.notes], {**self.heights}, {**self.above},
                      {**self.beneath}, {**self.aside}, self.margin)  # fmt: skip
            page = self._round()
            if before == (self.notes, self.heights, self.above, self.beneath,
                          self.aside, self.margin):  # fmt: skip
                break
        if (deep := max(self.levels.values(), default=0)) > MOST_LEVELS:
            self.warnings.append(self._fewer_brackets(deep))
        page.warnings = tuple(dict.fromkeys(self.warnings))
        return page

    def _sheet(self) -> Page:
        """A figure without axes. The legend and the notes are those of all figures."""
        assert self.spec.sheet is not None
        title = self._title()
        legend, side = self._legend([], self.wide - 2 * PAD)
        across = down = 0.0
        if legend and side in ("left", "right"):
            across = legend.wide + 12
        elif legend:
            down = legend.high + 8
        least = 0.0  # a note that is not needed any more leaves its room
        for _ in range(ROUNDS):
            foot = self._foot([*self._own_notes(), *self.notes])
            least = max(least, foot.high)
            used = title.high + down + least + 2 * PAD
            room = None if self.high is None else self.high - used
            inner: Page = self.spec.sheet(self, self.wide - 2 * PAD - across, room)
            if self.notes == [*inner.notes]:
                break
            self.notes = [*inner.notes]
            self.by_size = {*inner.notes}  # what has no room
        body = inner.height
        if legend and across and legend.high > body:
            if self.high is not None:
                raise TooSmall("the legend is higher than the figure",
                               more_height=legend.high - body)  # fmt: skip
            body = legend.high
        page = Page(self.wide, body + used)
        page.notes, page.by_size = self._all_notes(), self._sized_notes()
        page.warnings = tuple(dict.fromkeys(self.warnings))
        x = PAD + (across if side == "left" else 0.0)
        y = PAD + least + (down if side == "bottom" else 0.0) + body - inner.height
        page.texts = [replace(t, x=t.x + x, y=t.y + y) for t in inner.texts]
        page.boxes = [replace(b, x=b.x + x, y=b.y + y) for b in inner.boxes]
        page.strokes = [
            replace(s, x=s.x + x, y=s.y + y, x2=s.x2 + x, y2=s.y2 + y)
            for s in inner.strokes
        ]
        page.marks = [moved(m, x, y) for m in inner.marks]
        top = page.height - PAD
        self._put(page, title, PAD, top)
        self._put(page, foot, PAD, PAD + least)
        if legend:
            left = {"left": PAD, "right": self.wide - PAD - legend.wide}.get(
                side, self._legend_x([], legend, PAD)
            )
            up = PAD + least + legend.high if side == "bottom" else top - title.high
            self._put(page, legend, left, up)
        return page

    def _round(self) -> Page:
        spec = self.spec
        panels = spec.panels
        across, down = self._grid(len(panels))
        plots = [
            Plot(p, *divmod(i, across), self._side(p, "x"), self._side(p, "y"))
            for i, p in enumerate(panels)
        ]
        self._share(plots)
        below = {} if spec.horizontal else self._rows_wanted()
        for i, plot in enumerate(plots):
            alone = not spec.shared
            another = i + across < len(plots)
            if plot.x.axis.top:  # what another plot has at that end
                another = i >= across and (
                    plot.panel.x.texts == panels[i - across].x.texts
                )
            plot.x_shown = bool(below) or not another or self._own_axis("x")
            plot.y_shown = alone or plot.column == 0 or self._own_axis("y")
            if spec.matrix:
                plot.x_shown, plot.y_shown = not another, plot.column == 0
            if plot.panel.round:  # its texts stand in the plot
                plot.x_shown = plot.y_shown = False
            if plot.row == 0 or self._own_axis("x"):
                plot.x2 = self._second(plot, "x")
            last = plot.column == across - 1 or i == len(plots) - 1
            if last or self._own_axis("y"):
                plot.y2 = self._second(plot, "y")
        title = self._title()
        foot = self._foot([*self._own_notes(), *self.notes])

        # From left to right.
        legend, side = self._legend(plots, self.wide - 2 * PAD)
        beside = legend.wide + 12 if legend and side in ("left", "right") else 0.0
        self._across(plots, across, beside, below)
        self.outside, self.cut, self.arrows = Counter(), set(), {}
        self.no_log = 0
        self.cut_bars = 0
        for plot in plots:
            plot.marks = self._marks(plot)
            self.margin = max(self.margin, self._margin(plot))
        self._meanings(plots)
        self._tell_places(plots, below)
        self._tell_outside(plots)
        left = PAD + (beside if side == "left" else 0.0)

        # From top to bottom.
        over = [self._over(p) for p in plots]
        under = [self._under(p, below) for p in plots]
        rows = [[i for i, p in enumerate(plots) if p.row == r] for r in range(down)]
        tops = [max(over[i][1] for i in row) for row in rows]
        bottoms = [max(under[i][1] for i in row) for row in rows]
        used = title.high + foot.high + sum(tops) + sum(bottoms) + 2 * PAD
        used += 10.0 * (down - 1)
        if side in ("top", "bottom") and legend:
            used += legend.high + 8
        least = [max(self._least(plots[i]) for i in row) for row in rows]
        wants = [
            max(least[r], *(self._wants(plots[i]) for i in row))
            for r, row in enumerate(rows)
        ]
        if self.high is None:
            highs = wants
        else:
            free = self.high - used
            if free < sum(least):
                raise TooSmall(
                    "the plot has no room between its texts",
                    more_height=sum(least) - free,
                )
            highs = [free * w / sum(wants) for w in wants]
            if any(h < m for h, m in zip(highs, least, strict=True)):
                more = (free - sum(least)) / sum(wants)
                highs = [m + more * w for m, w in zip(least, wants, strict=True)]
        height = used + sum(highs) if self.high is None else self.high
        # A legend at the side begins where the first plot begins.
        space = height - title.high - foot.high - tops[0] - 2 * PAD
        if beside and legend and legend.high > space:
            if self.high is not None:
                raise TooSmall("the legend is higher than the figure",
                               more_height=legend.high - space)  # fmt: skip
            more = (legend.high - space) / len(highs)
            highs, height = [h + more for h in highs], height + legend.high - space

        page = Page(self.wide, height)
        y = height - PAD
        self._put(page, title, PAD, y)
        y -= title.high
        if legend and side == "top":
            self._put(page, legend, self._legend_x(plots, legend, left), y)
            y -= legend.high + 8
        first_top = y
        for r, row in enumerate(rows):
            y -= tops[r]
            for i in row:
                plots[i].high, plots[i].bottom = highs[r], y - highs[r]
            y -= highs[r] + bottoms[r] + (10.0 if r < down - 1 else 0.0)
        if legend and side == "bottom":
            y -= 8
            self._put(page, legend, self._legend_x(plots, legend, left), y)
            y -= legend.high
        self._put(page, foot, PAD, PAD + foot.high)
        if legend and beside:
            x = PAD if side == "left" else self.wide - PAD - legend.wide
            room = first_top - tops[0]
            self._put(page, legend, x, room)

        for r, h in enumerate(highs):
            self.heights[r] = round(min(h, self.heights.get(r, math.inf)), 1)
        page.plots, page.shade = plots, self.shade
        for plot in plots:
            self._shrink(plot)
        self._turn_numbers(plots)
        for plot in plots:
            plot.marks = tuple(self._in_its_row(plot, m) for m in plot.marks)
        self._in_lanes(plots)
        for i, plot in enumerate(plots):
            if plot.panel.round:
                self._heading(page, plot, over[i])
                self._go_round(page, plot)
                continue
            self._y_ticks(plot)
            self._frame(page, plot)
            self._refs(page, plot)
            self._heading(page, plot, over[i])
            self._x_texts(page, plot)
            self._rows(page, plot, below)
            self._columns(page, plot)
            self._arrows(page, plot)
            self._numbers_at_bars(page, plot)
            self._symbols_at_bars(plot)
            self._brackets(page, plot)
        self._numbers_in_cells(page)
        self._stats_in_plots(page)
        self._tell_small()
        for row in rows:  # the headings of one line of plots stand at one height
            line = [plots[i].panel.name for i in row]
            most = max(self.above.get(name, 0.0) for name in line)
            self.above |= dict.fromkeys(line, most)
        self._labels(page, plots)
        self._data_texts(page)
        self._inside(page, plots)
        if self.censored_key:
            self._key_in_corner(page, plots[0], self.censored_key)
        if self.lines_named:
            self._names_at_lines(page)
        self._explain(page)
        page.notes, page.by_size = self._all_notes(), self._sized_notes()
        return page

    def note(self, text: str, by_size: bool = False) -> None:
        """Something that only the layout knows. The figure needs room for it.

        ``by_size``: a larger or smaller figure would have another note.
        """
        if text and text not in (*self._own_notes(), *self.notes):
            self.notes.append(text)
            if by_size:
                self.by_size.add(text)

    def _all_notes(self) -> tuple[str, ...]:
        every = map(self.number, [*self._own_notes(), *self.notes])
        return tuple(filter(None, every))

    def _sized_notes(self) -> tuple[str, ...]:
        sized = (self.number(n) for n in self.notes if n in self.by_size)
        return tuple(filter(None, sized))

    def _own_notes(self) -> list[str]:
        """Without the method of a statistic that is not printed.

        The line of abbreviations is made anew, for the texts of the figure.
        """
        found, shown = self.spec.results, self._results()
        about = found.about.items() if found else ()
        hidden = {note for note, of in about if not {*of} & {*shown}}
        heads = [found.heads.get(k, "") for k in shown] if found else []
        interval = any("CI" in h for h in heads) or any(
            map(self.looks.visible, ("bands", "error_bars"))
        )
        other = {} if interval else self.spec.without_interval
        out = [
            other.get(n, n) for n in self.spec.notes
            if n not in hidden and not n.startswith(_abbreviations.HEADS)
        ]  # fmt: skip
        if self.spec.below:
            rows = [self.spec.below.notes.get(w, ()) for w in self._rows_wanted()]
            out += [n for own in rows for n in own if n not in out]
        away = {
            group: None for (_, group), texts in (found.texts.items() if found else ())
            if not self.looks.visible(self.spec.named, group)
            and any(texts.get(s) == "Reference" for s in shown)
        }  # fmt: skip
        if away:  # without its curve, nothing else names it
            out.append(f"Reference group: {', '.join(map(self.own, away))}.")
        if self.shade and self.spec.shades and self.spec.shades.says:
            if not (self.looks.visible("colorbar") and self.shade.label):
                out.insert(0, self.spec.shades.says)
        censored = any(e.part == "censored" for e in self.spec.entries)
        if censored and len(self._censor_signs()) > 1:
            out.append("Symbols on the curves = censored subjects.")
        own = [repr((e.part, e.own)) for e in self.spec.entries
               if e.group and self.looks.visible(e.part, e.group)]  # fmt: skip
        if len({*own}) < len(own) and self.looks.visible("legend"):
            out.append(
                f"{len(own)} groups are too many to tell all of them apart: some have "
                "the same look."
            )
        return out

    def _explain(self, page: Page) -> None:
        """The abbreviations that are printed, as the last note."""
        texts = [plain(t.line) for t in page.texts if t.part != "add_footnote"]
        heads = _abbreviations.HEADS
        meanings = [n for n in self.spec.notes if n.startswith(heads)]
        notes = [*meanings, *self._own_notes(), *self.notes]
        last = _abbreviations.of_figure(texts, notes)
        if short := self.looks.short():
            last = _abbreviations.line(dict(_SHORT.findall(last)) | short)
        self.notes = [n for n in self.notes if n == last or not n.startswith(heads)]
        self.note(last)

    # ---- title and notes

    def _title(self) -> _Block:
        out = _Block()
        words = self.looks.words("title")
        said = words.get("lines", ())
        if not words.get("below") and self._titles(out):
            out.high += 6
        above = heading(said, self.spec)
        hidden = self.looks.words("panel_labels").get("visible") is False
        shown = self.looks.visible("panel_labels") or self.spec.page
        if above and shown and not hidden:
            font = self.looks.font("panel_labels")
            for line in self.lines(above, font, self.wide - 2 * PAD):
                x = self._shift(self.wide - width(line, font), "left")
                out.text(x, out.high + font.line / 2, line, font, "panel_labels")
                out.high += font.line
            out.high += 4
        return out

    def _titles(self, out: _Block) -> bool:
        """Writes the lines of the title. In an article and for the FDA two are one."""
        words = self.looks.words("title")
        title = title_lines(words.get("lines", ()), self.spec)
        if not title or not self.looks.visible("title"):
            return False
        font, room = self.looks.font("title"), self.wide - 2 * PAD
        lines: list[Line] = []
        if words.get("below"):
            out.high = 7
        joined = len(title) > 1 and words.get("in_line") and is_number(title[0])
        if joined or (len(title) > 1 and words.get("below")):
            number, text, *title = title
            number = self.own(number).rstrip(" .:")
            number += "" if number.endswith(("?", "!", "…")) else "."
            lines = _measure.numbered(number, self.own(text), font, room)
        lines += [line for text in title for line in self.lines(text, font, room)]
        for line in lines:
            out.text(0, out.high + font.line / 2, line, font, "title")
            out.high += font.line
        return True

    def _foot(self, notes: Sequence[str]) -> _Block:
        out = _Block()
        if self.looks.words("title").get("below"):
            self._titles(out)
        if not self.looks.visible("add_footnote"):
            return out
        font = self.looks.font("add_footnote")
        mine = (*self.looks.notes(), *self.looks.last_notes())
        every = (*map(self.number, notes), *mine)
        if self.looks.words("add_footnote").get("by_size"):  # a page has the others
            every = self._sized_notes()
        for text in filter(None, every):
            for line in self.lines(text, font, self.wide - 2 * PAD):
                if not out.high:
                    out.high = 7
                out.text(0, out.high + font.line / 2, line, font, "add_footnote")
                out.high += font.line
        return out

    def _put(
        self, page: Page, block: _Block, x: float, top: float, inset: float = INSET
    ) -> None:
        if block.border:
            edge = {"color": "none", "edgecolor": Font().color, "linewidth": 0.6}
            page.boxes.append(
                Box(x, top - block.high, block.wide, block.high, edge, behind=False)
            )
            x, top = x + inset, top - inset
        for dx, dy, line, font, part in block.texts:
            page.texts.append(Text(x + dx, middle(top - dy, font), line, font, part))
        for dx, dy, entry, size in block.keys:
            page.keys.append(Key(x + dx, top - dy, entry, size))
        for dx, dy, w, h, look in block.boxes:
            page.boxes.append(Box(x + dx, top - dy - h, w, h, look, False, "colorbar"))

    # ---- the panels

    def _grid(self, count: int) -> tuple[int, int]:
        """How many panels stand beside each other, and how many rows they take."""
        if self.spec.paired:
            return 2, 1
        if self.spec.stacked:
            return 1, max(count, 1)
        if self.spec.matrix:
            return (side := math.isqrt(count)), side
        # The plots of the last page are as wide as the others.
        full = self.spec.per_page if self.spec.apart else count
        usual = self.spec.across or (2 if full == 4 else 3)
        most = int(self.wide // self.spec.panel_wide)
        across = self.across or max(1, min(usual, most))
        across = max(1, min(across, full))
        return across, max(-(-count // across), 1)

    def _own_axis(self, which: str) -> bool:
        """Has this panel another axis than its neighbors?"""
        spec = self.spec
        if which in spec.own or not spec.shared or (which == "y" and spec.stacked):
            return True
        return bool(self.looks.words(f"{which}_axis").get("shared", True) is False)

    def _by_x(self, plot: Plot) -> str:
        """Plots with the same x axis have the same marks there. Else its name."""
        same = self.spec.shared and "x" not in self.spec.own
        return "" if same else plot.panel.name

    def _side(self, panel: Panel, which: str) -> Side:
        axis: Axis = getattr(panel, which)
        said = self.looks.words(f"{which}_axis", panel=panel.of(which))
        if which == "y" and panel.counts:
            said = {k: v for k, v in said.items() if k in ("label", "visible")}
        if panel.square and not self.spec.matrix:
            # Both axes measure the same, so what is said holds for both.
            other = self.looks.words(f"{'yx'['xy'.index(which)]}_axis",
                                     panel=panel.name)  # fmt: skip
            both = {k: other[k] for k in ("scale", "limits", "ticks") if k in other}
            if isinstance(both.get("ticks"), Mapping):  # words belong to one axis
                del both["ticks"]
            said = both | said
        refs = [
            self.place(which, axis, v)
            for r in self.spec.refs
            if r.axis == which
            and _ref_in(r, panel)
            and not r.quiet
            and (_is_log(axis, said) or not r.log)
            for v in r.at
        ]
        if axis.kind != "names" and said.get("limits") is None:
            refs += self._asked_ticks(which, axis, said)
        shown = self.looks.visible
        reach = [
            v for part, v in axis.reach.items()
            if any(shown(part, g, panel.name) for g in ("", *self.spec.groups))
        ]  # fmt: skip
        low, high = [axis.low], [axis.high]
        for v in reach:
            if isinstance(v, tuple):
                low.append(v[0])
            high.append(v[1] if isinstance(v, tuple) else v)
        axis = replace(axis, low=min(low), high=max(high))
        nothing = all(m.shape == "text" for m in panel.marks)
        if nothing and axis.low <= 0 < axis.high and _is_log(axis, said):
            axis = replace(axis, low=axis.high / 4)  # around the text "No values"
        some = self._subjects_first(panel.marks)
        aside = max((abs(m.aside) for m in some), default=0.0) / 150
        if places := sorted({*axis.places.values()}):
            near = min(np.diff(places), default=np.inf) / (axis.high - axis.low or 1.0)
            aside = min(aside, 0.31 / len(places) if self._equal(axis, said)
                        else self._share_of(axis, said) * near / 2)  # fmt: skip
        more = max(0.04 + aside, self.margin) if which == "x" else 0.04
        scale = self._scale(which, axis, said, refs, more)
        framed = self.looks.visible("borders", panel=panel.name) and not panel.rows
        framed = framed or bool(self.looks.words("x2_axis").get("visible"))
        free = (said.get("limits") or (None, None))[1] is None
        if framed and which == "y" and axis.exact and free:
            # A curve at 100% does not lie on the border.
            scale.high += 0.04 * (scale.high - scale.low)
        return Side(axis, said, scale)

    def _asked_ticks(
        self, which: str, axis: Axis, said: Mapping[str, Any]
    ) -> list[float]:
        """The ticks that the user lists. The axis is as long as they need."""
        ticks = said.get("ticks")
        if isinstance(ticks, Mapping):
            if _named(axis):  # its places are on the axis already
                return []
            ticks = [*ticks.values()]
        if not isinstance(ticks, list | tuple):
            return []
        try:
            found = [self.place(which, axis, v) for v in ticks]
        except InputError:  # `_ticks` says what to write
            return []
        return [v for v in found if v > 0 or not _is_log(axis, said)]

    def _second(self, plot: Plot, which: str) -> Side | None:
        """The same axis once more, or its values in another unit."""
        said = self.looks.words(f"{which}2_axis")
        if not said.get("visible"):
            return None
        first: Side = getattr(plot, which)
        multiply, add = said.get("multiply", 1), said.get("add", 0)
        low, high = (v * multiply + add for v in (first.scale.low, first.scale.high))
        log = first.scale.log and low > 0
        scale = Again(
            low,
            high,
            log,
            first.scale.reverse,
            first=first.scale,
            multiply=multiply,
            add=add,
        )
        if another_unit(said):
            axis = Axis(kind="number", most=first.axis.most)
        else:
            axis = replace(first.axis, label="")
            keep = ("ticks", "minor_ticks", "format")
            said = {k: v for k, v in first.said.items() if k in keep} | said
        return Side(axis, {**said, "scale": "log" if log else "linear"}, scale)

    @staticmethod
    def _equal(axis: Axis, said: Mapping[str, Any]) -> bool:
        return bool(said.get("scale", "equal" if axis.equal else "") == "equal")

    def _share_of(self, axis: Axis, said: Mapping[str, Any]) -> float:
        """So much of the smallest distance of two places can all groups take.

        On a true scale, a point far from its time would tell a wrong time.
        """
        return 0.62 if axis.kind == "names" or self._equal(axis, said) else 0.3

    def place(self, which: str, axis: Axis, value: Any) -> float:
        """A number, a date or ``"Week 12"`` as a place of this axis."""
        if isinstance(value, str) and value in axis.places:
            return axis.places[value]
        if axis.names and text_of(value) in axis.names:
            return float(axis.names.index(text_of(value)))
        if (date := _dates.written(value)) is not None and axis.kind == "date":
            return date
        if axis.kind == "date" and not axis.places:
            raise InputError(
                f"{value!r} is no place on the {which} axis, which shows dates. Write "
                'a date, "2024-01-31".'
            )
        number = isinstance(value, Real) and not isinstance(value, bool)
        if number and math.isfinite(value):
            return float(value)
        known = " It holds numbers." if axis.kind == "number" else ""
        names = ", ".join(map(repr, axis.names or axis.places))
        known = f" There are: {names}." if names else known
        raise InputError(f"{value!r} is no place on the {which} axis.{known}")

    def _line_at(self, which: str, value: float) -> str:
        """The word that put a line at this value, ``"lln="``."""
        known = {"reflines-lln": "lln=", "reflines-uln": "uln="}
        for ref in self.spec.refs:
            if ref.axis == which and value in ref.at:
                own = "add_refline()" if len(ref.at) == 1 else "add_shading()"
                return known.get(ref.key, own)
        return ""

    def _scale(
        self, which: str, axis: Axis, said: Mapping[str, Any], refs: Sequence[float],
        more: float,
    ) -> Scale:  # fmt: skip
        """``more``: free space at an end, as a share of the axis."""
        log = _is_log(axis, said)
        if log and axis.no_log:
            raise InputError(f'{which}_axis(scale="log"): {axis.no_log}')
        if log and axis.kind == "date":
            raise InputError(f'{which}_axis(scale="log"): dates have no log scale.')
        reverse = bool(said.get("reverse", axis.reverse))
        if axis.kind == "names":
            return Scale(-0.5, max(len(axis.names), 1) - 0.5, False, reverse)
        start = axis.least if log and axis.least and axis.low <= 0 else axis.low
        moved = axis.on_log if log else {}
        start, *refs = (moved.get(v, v) for v in (start, *refs))
        low, high = min([start, *refs]), max([moved.get(axis.high, axis.high), *refs])
        if axis.zero and not log:
            low = min(low, 0.0)
        if low > high:  # nothing was put in yet
            low, high = 0.0, 1.0
        first, last = said.get("limits") or (None, None)
        if first is not None:
            low = self.place(which, axis, first) - axis.around
            low = moved.get(low, low)
        if last is not None:
            high = self.place(which, axis, last) + axis.around
            high = moved.get(high, high)
        if low > high or (low == high and None not in (first, last)):
            raise InputError(
                f"{which}_axis(): limits={said['limits']!r} leave nothing of the axis. "
                "The first one is the smaller one. reverse=True turns the axis."
            )
        if axis.flat and log:
            raise InputError(
                f'{which}_axis(scale="log"): bars start at 0, which has no place on a '
                "log axis. Draw points or lines."
            )
        if axis.flat and not low <= 0 <= high:
            raise InputError(
                f"{which}_axis(): bars start at 0, so limits= must hold 0. For a "
                "closer look at the values, draw points."
            )
        if log and low <= 0:
            word = self._line_at(which, low) if first is None and start > 0 else ""
            what = f"{word} is at" if word else "the data hold"
            what = what if first is None else "limits= starts at"
            do = f"Leave {word} out" if word else "Write limits=(0.1, None)"
            raise InputError(
                f'{which}_axis(scale="log"): {what} {low:g}, which has no place on a '
                f"log axis. {do}."
            )
        if not high > low:
            low, high = (low / 2, high * 2) if log else (low - 0.5, high + 0.5)
        steps = (
            tuple(sorted({*axis.places.values()})) if self._equal(axis, said) else ()
        )
        if len(steps) > 1:
            out = Scale(low, high, False, reverse, steps)
            a, b = out.even([low, high])
            room = more * (b - a)
            out.low, out.high = map(float, out.back(
                [a - room * (first is None), b + room * (last is None)]
            ))  # fmt: skip
            return out
        if first is None and not (axis.exact or (low == 0 and axis.flat)):
            low = low / (high / low) ** more if log else low - more * (high - low)
        if last is None and not (axis.exact and high <= axis.high):
            high = high * (high / low) ** more if log else high + more * (high - low)
        return Scale(low, high, log, reverse, on_log=moved)

    def _share(self, plots: Sequence[Plot]) -> None:
        """All panels get the same ends, if their axes are shared."""
        for which in "xy":
            sides: list[Side] = [getattr(p, which) for p in plots]
            sides += [self._side(p, which) for p in self.spec.apart]
            if len(sides) < 2 or self._own_axis(which):
                continue
            low = min(s.scale.low for s in sides)
            high = max(s.scale.high for s in sides)
            for s in sides:
                s.scale.low, s.scale.high = low, high

    def _marks(self, plot: Plot) -> tuple[Mark, ...]:
        """Those that are shown. What lies beyond an axis is said in a note."""
        name, moved = plot.panel.name, plot.x.scale.moved
        marks = [
            replace(m, x=moved(m.x), x2=None if m.x2 is None else moved(m.x2))
            if plot.x.scale.on_log else m for m in plot.panel.marks
        ]  # fmt: skip
        joined = self.looks.words("lines", panel=name).get("missing") == "join"
        if joined:
            marks = [_joined(m) if m.part == "bands" else m for m in marks]
        if self.spec.intervals_at and self.looks.visible("error_bars", panel=name):
            said = self.looks.words("error_bars", panel=name).get("times", ())
            found = self.spec.intervals_at(name, said or plot.x.places)
            self._tell_intervals(plot, found, said)
            marks += found
        out = [
            part for m in marks
            if self.looks.visible(m.part, m.group, name, key=m.key)
            and m.only != ("linear" if plot.x.scale.log else "log")
            and not (m.unless and m.shape != "segments"
                     and self.looks.visible(m.unless, m.group, name))
            and (not m.of or self.looks.visible(m.of, m.group, name))
            for part in self._beside_band(m, marks, name)
        ]  # fmt: skip
        out += [
            self._of_cut_bars(plot, m) for m in marks
            if m.shape == "text" and m.at_bar == "end"
            and not self.looks.visible(m.part, m.group, name, key=m.key)
            and self.looks.words(m.part, m.group, name).get("visible") is not False
        ]  # fmt: skip
        out = [
            self._above_zero(plot, part) for m in _once(self._nearer(plot, out))
            for part in self._right_of_zero(plot, m)
        ]  # fmt: skip
        out = [
            self._ends(plot, m) if m.part == "error_bars" and m.shape == "segments"
            else _joined(m) if m.part == "lines" and joined
            else m for m in out
        ]  # fmt: skip
        out = [part for m in out for part in self._to_edges(plot, m)]
        for m in out:
            if m.shape == "text" and m.key:  # what add_text() wrote
                here = plot.holds(m.x, m.y)
                self.outside["text"] += int((~here).sum())
                if m.arrow_to and here.all() and self._has_arrow(plot, m):
                    self.outside["arrow"] += int(not plot.holds(*m.arrow_to))
            free = m.shape in ("text", "polygon") or m.part in ("shading", "reflines")
            if free or not len(m.x):
                continue
            seen = [
                plot.holds(m.x if a is None else a, m.y if b is None else b)
                for a, b in ((m.x, m.y), (m.x2, m.y2))
            ]
            if m.shape == "points":
                self.outside["symbol"] += int((~seen[0]).sum())
            elif m.open and m.x2 is not None:  # arrows show those that are cut
                low, high = plot.x.scale.low, plot.x.scale.high
                self.outside["bar"] += int(((m.x2 < low) | (m.x > high)).sum())
            elif not all(v.all() for v in seen):
                self.cut.add(m.part)
        return tuple(out)

    def _beside_band(self, m: Mark, marks: Sequence[Mark], name: str) -> list[Mark]:
        """The error bars where no shaded area shows the same, or all, if asked for.

        An area at single places, without two that follow each other, is none.
        """
        if m.part == "bands" and m.y2 is not None:
            there = ~(np.isnan(m.y) | np.isnan(m.y2))
            return [m] if (there[:-1] & there[1:]).any() or not len(m.x) else []
        if m.shape != "segments" or self.looks.named(m.part, m.group, name):
            return [m]
        if not m.unless or not self.looks.visible(m.unless, m.group, name):
            return [m]
        for band in marks:
            if band.part == m.unless and band.group == m.group:
                assert band.y2 is not None
                a, b = band.x[:-1], band.x[1:]
                there = ~(np.isnan(band.y) | np.isnan(band.y2))
                there = there[:-1] & there[1:] & (b > a)
                at = m.x[:, None]
                m = some(m, ~((a <= at) & (at <= b) & there).any(axis=1))
        return [m] if len(m.x) else []

    @staticmethod
    def _of_cut_bars(plot: Plot, m: Mark) -> Mark:
        """The numbers of the bars that an axis cuts. Nobody can read them from it."""
        assert m.x2 is not None and m.y2 is not None
        level = _lying(plot)
        scale, end = (plot.x.scale, m.x2) if level else (plot.y.scale, m.y2)
        cut = (end < scale.low - 1e-9) | (end > scale.high + 1e-9)
        texts = [t for t, k in zip(m.texts, cut, strict=True) if k]
        return replace(
            m, x=m.x[cut], y=m.y[cut], x2=m.x2[cut], y2=m.y2[cut], texts=texts
        )

    def _nearer(self, plot: Plot, marks: Sequence[Mark]) -> tuple[Mark, ...]:
        """Groups stand beside each other for their intervals, and as near as needed."""
        axis = plot.x.axis
        if not axis.places:
            return tuple(marks)
        marks = self._subjects_first(marks)
        asides = [m.aside for m in marks]
        wide = max(asides, default=0.0) - min(asides, default=0.0)
        f = float(any(m.part == "error_bars" for m in marks))
        gaps = np.diff(plot.x.scale(sorted({*axis.places.values()}))) * plot.wide
        gaps = abs(gaps[np.isfinite(gaps)])
        if wide and len(gaps):
            f *= min(1.0, self._share_of(axis, plot.x.said) * float(gaps.min()) / wide)
        return tuple(replace(m, aside=f * m.aside) for m in marks)

    def _subjects_first(self, marks: Sequence[Mark]) -> Sequence[Mark]:
        """Added values of the subjects stand at the left of the interval, not on it."""
        bars = {m.key for m in marks if m.part == "error_bars"}
        added = {
            id(m) for m in marks
            if m.part == "points" and m.key and m.key not in bars
            and m.group in self.spec.aside
        }  # fmt: skip
        if not added or "" not in bars:
            return marks
        return [
            replace(m, aside=2 * m.aside + (-3.5 if id(m) in added else 3.5))
            for m in marks
        ]

    def _margin(self, plot: Plot) -> float:
        """The share that the ends of the x axis need, if a symbol touches them.

        An end that the user wrote stays.
        """
        side, need = plot.x, 0.0
        if side.axis.kind == "names":
            return 0.0
        own = [v is not None for v in side.said.get("limits") or (None, None)]
        if side.scale.reverse:
            own.reverse()
        for m in plot.marks:
            if not m.aside or m.part not in ("points", "error_bars"):
                continue
            look = self.looks.look(
                m.part, m.group, plot.panel.name, key=m.key, own=m.own
            )
            half = (m.caps if m.shape == "segments" else look["markersize"]) / 2
            at = side.scale(m.x) * plot.wide
            at = at[(at >= 0) & (at <= plot.wide)] + m.aside
            ends = (at, plot.wide - at)
            if any(
                not o and (e < half + 1).any() for o, e in zip(own, ends, strict=True)
            ):
                need = max(need, abs(m.aside) + half + 1)
        return need / (plot.wide - 2 * need) if plot.wide > 3 * need else 0.0

    def _tell_places(self, plots: Sequence[Plot], below: Mapping[str, str]) -> None:
        """What the reader could not see from the axis or from a line."""
        lost: dict[str, None] = {}
        broken: dict[str, None] = {}
        for p in plots:
            axis, scale = p.x.axis, p.x.scale
            if scale.steps and np.ptp(np.diff(scale.steps)) > 1e-9:
                what = f"of {in_text(axis.label)} " if axis.label else ""
                axis_ = f"The axis {what}" if what else "The x axis "
                self.note(f"{axis_}is not drawn to scale.")
            if scale.log and 0 in scale.on_log and scale(0) >= -1e-9:
                end = "right" if scale.reverse else "left"
                self.note(f"The value 0 is placed at the {end} end of the log axis.")
            names = {v: k for k, v in axis.places.items()}
            names |= {float(i): k for i, k in enumerate(axis.names)}
            if below:
                marked = scale(self._times(p))
                lost |= {
                    k: None for v, k in names.items()
                    if abs((at := scale(v)) - 0.5) <= 0.5
                    and not (abs(marked - at) <= 1e-9).any()
                }  # fmt: skip
            for m in p.marks:
                if m.part == "lines" and m.shape == "line":
                    where = f" ({p.panel.name})" if p.panel.name else ""
                    for v in m.x[np.isnan(m.y) & ~np.isnan(m.x)]:
                        at = names.get(float(v)) or self._name_of(p, float(v))
                        broken[f"{m.tip or m.group} at {at}{where}".strip()] = None
        values = "x" if self.spec.horizontal else "y"
        told = self.spec.own or not self.spec.shared or self.spec.stacked
        if self._own_axis(values) and not told:
            scales = [getattr(p, values).scale for p in plots]
            scales += [self._side(p, values).scale for p in self.spec.apart]
            if len({(s.low, s.high) for s in scales}) > 1:
                what = "panels" if len(plots) > 1 else "pictures"
                self.note(f"The scale of the value axis differs between the {what}.")
        if lost and self.spec.below:
            head = f"Number of {self.spec.below.what}"
            head = head if [*below] == ["n"] else "Numbers below the axis"
            many = f"{len(lost)} places"
            where = listed(lost) if len(lost) < 9 else many
            thin = [p.x.axis.thin and p.x.said.get("ticks") is None for p in plots]
            self.note(f"{head} not shown at {where}.", by_size=any(thin))
        if broken:
            many = f"{len(broken)} places"
            where = listed(broken) if len(broken) < 9 else many
            self.note(f"The line is interrupted where a value is missing: {where}.")

    def _name_of(self, plot: Plot, value: float) -> str:
        return self._tick_texts("x", plot.x.axis, plot.x.said, [value])[0]

    def _tell_intervals(
        self, plot: Plot, found: Sequence[Mark], at: Sequence[float]
    ) -> None:
        """What the bars are, and which of the times of the user have none."""
        level, unit = self.spec.level, plot.x.axis.unit
        unit = f" {unit}" if unit else ""
        times = [f"{t:g}" for t in at]
        both = " and ".join([*filter(None, [", ".join(times[:-1])]), *times[-1:]])
        self.note(f"Vertical bars = {level}{f' at {both}{unit}' if times else ''}.")
        have = {m.group: {*map(float, m.x)} for m in found}
        where = f" in {plot.panel.name}" if plot.panel.name else ""
        for t in at:
            none = dict.fromkeys(
                f"{m.group}{where}" if m.group else ""
                for m in plot.panel.marks
                if m.part == "lines" and float(t) not in have.get(m.group, ())
                and self.looks.visible("error_bars", m.group, plot.panel.name)
            )  # fmt: skip
            if none:
                who = f" for {', '.join(none)}" if any(none) else ""
                self.note(f"Not estimable: {level} at {t:g}{unit}{who}.")

    def _right_of_zero(self, plot: Plot, m: Mark) -> list[Mark]:
        """The same at a log x axis: a symbol there points to the left."""
        if m.shape != "points" or not (plot.x.scale.log and plot.x.axis.least):
            return [m]
        low = m.x <= 0
        if not low.any():
            return [m]
        out = some(m, low)
        out = replace(out, x=np.full(len(out.x), plot.x.scale.low))
        zero = plot.y.scale.log & (out.y <= 0)  # these get their arrow downwards
        self.no_log += int((~zero).sum())
        sign = {"marker": ">" if plot.x.scale.reverse else "<"}
        left = replace(some(out, ~zero), own={**m.own, **sign})
        return [v for v in (some(m, ~low), left, some(out, zero)) if len(v.x)]

    def _above_zero(self, plot: Plot, m: Mark) -> Mark:
        """On a log axis, a symbol at 0 or below is an arrow at the edge.

        The lines have a gap there, and what lies there with both ends is not drawn.
        A curve in steps goes down to the edge, and so does an area.
        """
        log = plot.y.scale.log and plot.y.axis.least
        if log and m.part == "bands" and (m.y <= 0).any():
            self.note(
                "Shaded area at the edge = its lower limit is 0 or below, which has no "
                "place on a log axis."
            )
            m = replace(m, y=np.where(m.y <= 0, -np.inf, m.y))
        if not log or m.shape == "text" or m.steps:
            return m
        low = m.y <= 0 if m.y2 is None else np.maximum(m.y, m.y2) <= 0
        if m.shape != "points":
            if not low.any():
                return m
            if m.shape == "segments":
                return some(m, ~low)
            gap = np.where(low, np.nan, 0.0)
            return replace(m, x=m.x + gap, y=m.y + gap)
        low &= abs(plot.x.scale(m.x) - 0.5) < 0.5 + 1e-9
        if not low.any():
            return m
        look = self.looks.look(m.part, m.group, plot.panel.name, key=m.key, own=m.own)
        edge = np.full(len(m.y), plot.y.scale.low)
        arrow = replace(m, part="arrows", y=edge, y2=edge + 1, texts=(),
                        own={"color": look["color"], "linewidth": 1.1})  # fmt: skip
        way = 1 if plot.y.scale.reverse else -1
        plot.arrows += [(arrow, float(x), float(edge[0]), way) for x in m.x[low]]
        self.no_log += int(low.sum())
        return some(m, ~low)

    def _ends(self, plot: Plot, m: Mark) -> Mark:
        """An interval that goes on beyond the axis stops there, with an arrow."""
        assert m.x2 is not None and m.y2 is not None
        level = bool(np.all(m.y == m.y2))
        scale = (plot.x if level else plot.y).scale
        a, b = (m.x, m.x2) if level else (m.y, m.y2)
        for i, (low, high) in enumerate(zip(a, b, strict=True)):
            for beyond, end, way in (
                (low < scale.low * (1 - 1e-9 * np.sign(scale.low)), scale.low, -1),
                (high > scale.high * (1 + 1e-9 * np.sign(scale.high)), scale.high, 1),
            ):
                if beyond:
                    x, y = (end, m.y[i]) if level else (m.x[i], end)
                    way = -way if scale.reverse else way
                    plot.arrows.append((m, float(x), float(y), way))
                    self.note("Arrow = the interval goes on beyond the axis.")
        a, b = np.clip(a, scale.low, scale.high), np.clip(b, scale.low, scale.high)
        return replace(m, x=a, x2=b) if level else replace(m, y=a, y2=b)

    def _meanings(self, plots: Sequence[Plot]) -> None:
        """What a box or a symbol means, for those that are drawn."""
        drawn = {m.part for p in plots for m in p.marks if len(m.x) and not m.key}
        if any(len(r.at) > 1 and not r.key and self._ref_shown(r, p)
               for r in self.spec.refs for p in plots):  # fmt: skip
            drawn.add("shading")
        drawn |= {r.part for r in self.spec.refs for p in plots
                  if r.own and len(r.at) == 1 and self._ref_shown(r, p)}  # fmt: skip
        named = (("bands", "shaded area"), ("error_bars", "error bars"))
        bars = [what for part, what in named if part in drawn]
        self.note(
            " ".join(
                n.text.replace("{Symbols}", name := self._symbols(n.part, plots))
                .replace("{symbols}", name.lower())
                .replace("{Bars}", " and ".join(bars).capitalize())
                for n in self.spec.part_notes
                if (bars if "{Bars}" in n.text else n.part in drawn)
                and n.word not in self.looks.words(n.part)
                and not (n.unless and self.looks.visible(n.unless))
            )
        )  # fmt: skip

        shown = self.looks.visible
        hidden = sum(
            len(m.x) for p in plots for m in p.panel.marks
            if m.part == "outliers" and shown("boxes", m.group, p.panel.name)
            and not shown("outliers", m.group, p.panel.name)
            and not shown("points", m.group, p.panel.name)
        )  # fmt: skip
        if hidden:
            values = "value" if hidden == 1 else "values"
            self.note(f"Not shown: {hidden} {values} beyond the whiskers.")

    def _symbols(self, part: str, plots: Sequence[Plot]) -> str:
        """The name of the symbols, or "Symbols" if the groups have different ones."""
        signs = {
            self.looks.look(m.part, m.group, p.panel.name, key=m.key, own=m.own)
            .get("marker", "o").removeprefix("open ")
            for p in plots for m in p.marks
            if m.part == part and len(m.x) and not m.key
        }  # fmt: skip
        names = {SIGNS.get(s, "Symbols") for s in signs}
        return names.pop() if len(names) == 1 else "Symbols"

    def _shrunk(self, plot: Plot) -> float:
        units, most = plot.panel.widest
        scale, size = (plot.y.scale, plot.high) if self.spec.horizontal else (
            plot.x.scale, plot.wide)  # fmt: skip
        if not units or scale.log:
            return 1.0
        wide = units / (scale.high - scale.low) * size
        return min(1.0, most / wide) if wide > 0 else 1.0

    def _shrink(self, plot: Plot) -> None:
        """A wide figure does not make wide boxes. They stay around their place."""
        plot.shrunk = f = self._shrunk(plot)
        ends = ("y", "y2") if self.spec.horizontal else ("x", "x2")
        plot.marks = tuple(
            m if f == 1 or m.about is None else replace(m, **{
                k: m.about + f * (v - m.about)
                for k in ends if (v := getattr(m, k)) is not None
            })
            for m in plot.marks
        )  # fmt: skip

    def _tell_outside(self, plots: Sequence[Plot]) -> None:
        """One note for all panels."""
        self.outside["value"] = sum(
            int(((v < s.low) | (v > s.high)).sum()) for p in plots
            for v, s in ((p.panel.values, p.x.scale),) if v is not None
        )  # fmt: skip
        self.outside["line"] = sum(
            len(r.at) == 1 and not r.quiet and any(
                self._ref_beyond(r, p) for p in plots
                if _ref_in(r, p.panel)
                and self.looks.visible(r.part, panel=p.panel.name, key=r.key)
            )
            for r in self.spec.refs
        )  # fmt: skip
        if self.no_log:
            self.note(
                "Arrow at the edge = a value of 0 or below, which has no place on a "
                f"log axis ({self.no_log})."
            )
        if self.cut_bars:
            self.note(
                "A bar that touches the edge of the plot goes on beyond the axis range."
            )
        for end, why in self.arrows.items():
            said = ", or ".join(sorted(why, reverse=True))
            self.note(f"Arrow at the {end} of a bar = {said}.")
        what = [f"{n} {k}{'s' * (n != 1)}" for k, n in self.outside.items() if n]
        what += [f"a part of the {k.removeprefix('fit_')}"
                 for k in PARTS if k in self.cut][: 2 - len(what)]  # fmt: skip
        if what:
            # With more or less room, an axis ends farther from or nearer to the data.
            near = bool(self.outside["text"] or self.outside["arrow"])
            self.note(f"Outside the range of the axes: {' and '.join(what)}.", near)
        if self.shade:
            ends = self.shade.low - 1e-9, self.shade.high + 1e-9
            many = sum(int(((m.values < ends[0]) | (m.values > ends[1])).sum())
                       for p in plots for m in p.marks
                       if m.shape == "bars" and m.values is not None)  # fmt: skip
            if many:
                cells = "1 cell has" if many == 1 else f"{many} cells have"
                self.note(f"{cells} a value beyond the ends of the color bar.")

    def _to_edges(self, plot: Plot, m: Mark) -> list[Mark]:
        """What has no end goes to the edge of the plot. Arrows say so for open bars."""
        if m.shape == "line" and m.steps and np.isinf(m.x).any():
            return [_edge_to_edge(m, plot.x.scale)]
        if m.shape == "points" and np.isinf(m.x).any():
            ends = plot.x.scale.low, plot.x.scale.high
            return [replace(m, x=np.where(np.isinf(m.x), np.clip(m.x, *ends), m.x))]
        (x0, x1), (y0, y1) = (
            (s.scale.low, s.scale.high) for s in (plot.x, plot.y)
        )  # fmt: skip
        if m.shape == "arrows" and m.x2 is None:
            here = m.x >= x0
            x, y = np.minimum(m.x[here], x1 - ARROW * (x1 - x0)), m.y[here]
            return [replace(m, x=x, y=y, x2=x + ARROW * (x1 - x0), y2=y)]
        if m.shape not in ("area", "bars") or m.y2 is None:
            return [m]

        def within(v: Any, low: float, high: float) -> Floats:
            v = np.asarray(v, float)
            out: Floats = np.where(np.isinf(v), np.clip(v, low, high), v)
            return out

        x2 = m.x if m.x2 is None else m.x2
        edged = replace(
            m, x=within(m.x, x0, x1), y=within(m.y, y0, y1), y2=within(m.y2, y0, y1),
            x2=None if m.x2 is None else within(m.x2, x0, x1),
        )  # fmt: skip
        if not m.open or plot.x.scale.log:
            return [edged]
        size = ARROW * (x1 - x0)
        here = (x2 > x0) & (m.x < x1)
        before, after = here & (m.x < x0), here & (x2 > x1)
        assert edged.x2 is not None and edged.y2 is not None
        left = np.where(before, np.minimum(x0 + size, x2), edged.x)
        right = np.where(after, np.maximum(x1 - size, m.x), edged.x2)
        middle_ = (edged.y + edged.y2) / 2
        ongoing = [a for a in plot.panel.marks if a.shape == "arrows" and a.x2 is None]
        if ongoing:  # here an arrow means something else, so a bar that is cut has none
            self.cut_bars += int((before | after).sum())
            going = np.isin(middle_, np.concatenate([a.y for a in ongoing]))
            return [replace(edged, x2=np.where(after & going, right, edged.x2))]
        arrows = []
        for name, k, own, start, end, beyond in (
            ("start", before, m.x, left, x0, "it began before the axis range"),
            ("end", after, x2, right, x1, "it continues beyond the axis range"),
        ):
            if not (k.any() and self.looks.visible("arrows", m.group, plot.panel.name)):
                continue
            arrows.append(
                Mark("arrows", "arrows", start[k], middle_[k], np.full(k.sum(), end),
                     middle_[k], group=m.group, caps=4.5)
            )  # fmt: skip
            why = self.arrows.setdefault(name, {})
            known = np.isfinite(own[k])
            why |= {} if known.all() else {f"no {name} recorded": None}
            why |= {beyond: None} if known.any() else {}
        return [replace(edged, x=left, x2=np.maximum(left, right)), *arrows]

    def _in_lanes(self, plots: Sequence[Plot]) -> None:
        """Symbols that would cover each other stand above each other in their row.

        They are smaller if the row needs it, and then all of them, so that the size
        has no meaning.
        """
        share = 1.0
        for plot in plots:
            marks = [m for m in plot.marks if m.lane and m.shape == "points"]
            if not marks:
                continue
            row = plot.high / abs(plot.y.scale.high - plot.y.scale.low)
            rows: dict[float, list[tuple[float, float, int, int]]] = {}
            for k, m in enumerate(marks):
                look = self.looks.look(m.part, m.group, plot.panel.name, own=m.own)
                sign = look.get("marker", "o").removeprefix("open ")
                size = look["markersize"] * SCALE.get(sign, 1.0) + 0.5
                for i, (x, y) in enumerate(zip(*plot.at(m.x, m.y), strict=True)):
                    rows.setdefault(round(float(y), 3), []).append((x, size, k, i))
            up = [np.zeros(len(m.x)) for m in marks]
            for own in rows.values():
                for group in _touching(own):
                    levels, many = _levels_of(group)
                    size = max(s for _, s, _, _ in group)
                    share = min(share, 0.92 * row / (many * size))
                    for (_, _, k, i), level in zip(group, levels, strict=True):
                        up[k][i] = ((many - 1) / 2 - level) * 0.92 / many
            way = 1 if plot.y.scale.reverse else -1
            moved_ = {id(m): m.y - way * u for m, u in zip(marks, up, strict=True)}
            at = {
                (m.group, x, y): new for m in marks
                for x, y, new in zip(m.x, m.y, moved_[id(m)], strict=True)
            }  # fmt: skip
            plot.marks = tuple(
                replace(m, y=moved_[id(m)]) if id(m) in moved_ else
                replace(m, y=np.array([at.get((m.group, x, y), y)
                                       for x, y in zip(m.x, m.y, strict=True)]))
                if m.lane else m for m in plot.marks
            )  # fmt: skip
        if share < 1:
            for plot in plots:
                plot.marks = tuple(
                    replace(m, sizes=np.full(len(m.x), max(share, 0.45)))
                    if m.lane and m.shape == "points" else m for m in plot.marks
                )  # fmt: skip

    # ---- the marks of an axis

    def _ticks(
        self, which: str, side: Side, most: int
    ) -> tuple[list[float], list[str]]:
        axis, said, scale = side.axis, side.said, side.scale
        dates = axis.kind == "date"
        wanted = said.get("ticks", axis.ticks)
        if _named(axis) and isinstance(wanted, Mapping) and "ticks" in said:
            known = [*axis.places, *axis.places.values()]
            if any(v not in known for v in wanted.values()):
                old = next(iter(axis.places))
                raise InputError(
                    f"{which}_axis(): ticks=: this axis shows names. Write the new "
                    f'text, then the name: {{"New text": {old!r}}}.'
                )
            wanted = {k: axis.places.get(v, v) for k, v in wanted.items()}
        if isinstance(wanted, list | tuple) and any(
            isinstance(v, str) and v in axis.places for v in wanted
        ):
            wanted = {
                t: self.place(which, axis, v) for v in wanted
                for t in ([v] if isinstance(v, str)
                          else self._tick_texts(which, axis, said, [v]))
            }  # fmt: skip
        if axis.kind == "names":
            shown = [*(axis.texts or axis.names)]
            return [float(i) for i in range(len(shown))], shown
        if axis.kind == "none" and wanted is None:
            return [], []
        texts = None
        where = f"{which}_axis(): ticks="
        if wanted is not None:
            places, texts = _axes.ticks_of(wanted, scale.low, scale.high, where, dates)
            keep = [bool(abs(scale(v) - 0.5) <= 0.5 + 1e-9) for v in places]
            if dates and said.get("ticks") is wanted and _axes.are_numbers(wanted):
                raise InputError(f"{where}: this axis shows dates. {_axes.DATE_HELP}")
            if said.get("ticks") is not None and not any(keep):
                raise InputError(f"{where}: none of these lies on the axis.")
            if texts is not None:
                texts = [t for t, k in zip(texts, keep, strict=True) if k]
            places = [v for v, k in zip(places, keep, strict=True) if k]
        elif dates:
            hours = any(v % 1 for v in (axis.low, axis.high, *axis.places.values()))
            places = _dates.good_ticks(scale.low, scale.high, most, hours)
        elif scale.log:
            places = doubled(scale.low, scale.high, most) if axis.doubling else []
            places = places or fewer(_axes.log_ticks(scale.low, scale.high), most)
        else:
            places = _axes.good_ticks(scale.low, scale.high, most, axis.unit)
        if texts is None:
            texts = self._tick_texts(which, axis, said, places)
        return places, texts

    def _tick_texts(
        self, which: str, axis: Axis, said: Mapping[str, Any], places: Sequence[float]
    ) -> list[str]:
        form = said.get("format")
        side_log = _is_log(axis, said)
        if axis.kind == "date":
            if form and "%" not in form:
                raise InputError(
                    f"{which}_axis(): format= says how a date is written, "
                    f'"%d %b %Y". {form!r} is for numbers.'
                )
            return _dates.tick_texts(places, form, "\n" if which[0] == "x" else " ")
        if form == "percent":
            show = [v / 100 for v in places] if axis.percent else [*places]
            return [self.number(t) for t in _axes.tick_texts(show, percent=True)]
        if form is None and side_log and any(0 < v < 1e-5 for v in places):
            form = "power"  # 0.0000001 is not read, it is counted
        if form == "power":
            return [f"10^{math.log10(v):.6g}^" if v > 0 else "0" for v in places]
        if form == "," and all(float(v).is_integer() for v in places):
            form = ",.0f"
        if form:
            try:
                return [self.number(_axes.signed(format(v, form))) for v in places]
            except ValueError:
                raise InputError(
                    f"{which}_axis(): format= is 'percent', 'power' or a format of "
                    f"Python for numbers, such as ',.1f', not {form!r}. '%d %b %Y' is "
                    "for dates."
                ) from None
        if side_log:
            return [self.number(_axes.signed(f"{v:,.6g}")) for v in places]
        texts = _axes.tick_texts(places)
        uneven = len(places) > 2 and np.ptp(np.diff(places)) > 1e-9
        uneven = uneven and all(v == round(v, 2) for v in places)
        if uneven and {*places} <= {*axis.places.values()}:
            texts = [_axes.signed(f"{v:.10g}") for v in places]  # 0.5, 1, 2, 4
        if max(map(abs, places), default=0) >= 10_000:
            texts = [_axes.signed(f"{v:,.{_axes.enough_decimals(places)}f}")
                     for v in places]  # fmt: skip
        return [self.number(t) for t in texts]

    def _small_ticks(self, which: str, side: Side) -> list[float]:
        said = side.said.get("minor_ticks")
        grid = self.looks.visible("minor_grid", axis=which)
        if side.axis.kind in ("names", "none") or not side.places:
            return []
        if said is None and not (grid or (side.scale.log and not side.axis.doubling)):
            return []
        low, high = side.scale.low, side.scale.high
        places = [v for v in side.places if v not in side.scale.on_log]
        if len(places) < len(side.places):  # no marks around those that were moved
            low, high = min(places, default=low), max(places, default=high)
        if isinstance(said, int) and not isinstance(said, bool):
            out: list[float] = []
            for a, b in pairwise(self._beyond(places, side.scale.log)):
                step = np.linspace(a, b, said + 2)[1:-1]
                out += [float(v) for v in step if low <= v <= high]
            return out
        log = side.scale.log
        # A short log axis with equal steps, 0.8, 1, 1.2, is divided as a linear one.
        steps = np.diff(places)
        equal = len(steps) > 0 and np.allclose(steps, steps[0])
        try:
            return _axes.minor_ticks(
                said, places, low, high, f"{which}_axis(): minor_ticks=", log=log,
                powers=said is True and not equal, unit=side.axis.unit,
                dates=side.axis.kind == "date",
            )  # fmt: skip
        except _axes.UnevenError:
            if said is None:
                return []
            raise

    @staticmethod
    def _beyond(places: Sequence[float], log: bool) -> list[float]:
        """The marks, and one more at each end."""
        if len(places) < 2 or log:
            return [*places]
        return [2 * places[0] - places[1], *places, 2 * places[-1] - places[-2]]

    # ---- from left to right

    def _y_room(self, plot: Plot) -> float:
        """For the texts of the y axis, whatever their number will be."""
        return self._tick_room("y", plot.y) if plot.y_shown else 0.0

    def _tick_room(self, which: str, side: Side) -> float:
        if not self.looks.visible("tick_labels", axis="y"):
            return 0.0
        if side.said.get("visible") is False or side.axis.kind == "none":
            return 0.0
        font = self.looks.font("tick_labels", axis="y")
        widest = 0.0
        for most in range(2, 9) if side.axis.kind != "names" else (1,):
            for text in self._ticks(which, side, most)[1]:
                room = 0.35 * self.wide if side.axis.kind == "names" else None
                for line in self._tick_lines(text, font, room):
                    widest = max(widest, width(line, font))
        return widest + TICK + AIR if widest else 0.0

    def _y_used(self, plot: Plot) -> float:
        """By the texts of the y axis that are drawn in the end."""
        side = plot.y
        if not self._y_room(plot):
            return 0.0
        font = self.looks.font("tick_labels", axis="y")
        room = 0.35 * self.wide if side.axis.kind == "names" else None
        lines = [v for t in side.texts for v in self._tick_lines(t, font, room)]
        return max((width(v, font) for v in lines), default=0.0) + TICK + AIR

    def _right(self, plot: Plot) -> float:
        """The room of a second axis at the right, with its label."""
        if plot.y2 is None:
            return 0.0
        font = self.looks.font("axis_labels", axis="y")
        out = max(self._tick_room("y2", plot.y2), TICK)
        if lines := self._label_of("y", plot.y2, font, self._label_height(plot)):
            out += 5 + font.line * len(lines)
        return out

    def _top(self, plot: Plot) -> float:
        """The room of a second axis above the plot, with its label."""
        if plot.on_top:
            text = self._x_label(plot)
            font = self.looks.font("axis_labels", axis="x")
            lines = self.lines(text, font, plot.label_room)
            return self._text_depth(plot) + (2 + font.line * len(lines)) * bool(lines)
        if plot.x2 is None:
            return 0.0
        font = self.looks.font("axis_labels", axis="x")
        out = self._top_ticks(plot)
        if lines := self._label_of("x", plot.x2, font, plot.label_room):
            out += 2 + font.line * len(lines)
        return out

    def _top_ticks(self, plot: Plot) -> float:
        assert plot.x2 is not None
        font = self.looks.font("tick_labels", axis="x")
        if not self.looks.visible("tick_labels", axis="x"):
            return TICK
        rows = [len(self._tick_lines(t, font)) for t in plot.x2.texts]
        return TICK + AIR + font.line * max(rows, default=0)

    def _label_of(self, which: str, side: Side, font: Font, room: float) -> list[Line]:
        shown = self.looks.visible("axis_labels", axis=which)
        return self.lines(side.said.get("label", ""), font, room) if shown else []

    def _tick_lines(
        self, text: str, font: Font, room: float | None = None
    ) -> list[Line]:
        text = self.own(text)
        if text.startswith("10^") and text.endswith("^"):
            return [(_measure.Run("10"), _measure.Run(text[3:-1], "super"))]
        return _measure.lines(text, font, room)

    def _y_label(self, plot: Plot) -> str:
        said = plot.y.said.get("label")
        if said is None:
            return self.spec.label_of(plot.y.axis, self.looks.visible)
        return cast(str, said)

    def _across(
        self, plots: Sequence[Plot], across: int, beside: float,
        below: Mapping[str, str],
    ) -> None:  # fmt: skip
        """The width of the plots, and the marks of their x axes."""
        gap = 10.0 * (across - 1)
        lefts, rights = self._beside(plots, across)
        while self.narrow + 1 < len(NARROW) and any(map(self._texts_beside, plots)):
            size = self.wide - 2 * PAD - beside - sum(lefts) - sum(rights) - gap
            if size >= max(across * LEAST[0], 0.3 * self.wide):
                break
            self.narrow += 1
            lefts, rights = self._beside(plots, across)
        self._row_heights(plots)
        for _ in range(ROUNDS):
            free = self.wide - 2 * PAD - beside - sum(lefts) - sum(rights) - gap
            size = free / across
            least = LEAST[0] * (0.7 if self.spec.matrix else 1.0)
            if size < least:
                raise TooSmall(
                    "the plot has no room between its texts",
                    more_width=across * (least - size),
                )
            grown = False
            for p in plots:
                p.wide = size
                self._x_ticks(p, below)
                a, b = self._overhang(p, below)
                for rooms, need in ((lefts, a), (rights, b)):
                    if need > rooms[p.column] + 0.5:
                        rooms[p.column], grown = need, True
            if not grown:
                break
        side = self.legend_side
        x = PAD + (beside if side == "left" else 0.0)
        for c in range(across):
            start = x
            x += lefts[c]
            for p in plots:
                if p.column == c:
                    p.left = x
                    p.reach = start, x + size + rights[c]
            x += size + rights[c] + 10.0

    def _beside(
        self, plots: Sequence[Plot], across: int
    ) -> tuple[list[float], list[float]]:
        """The room at the left and at the right of each column of plots."""
        font = self.looks.font("axis_labels", axis="y")
        lefts, rights = [0.0 if self.spec.matrix else 8.0] * across, [1.0] * across
        lefts[0] = 0.0
        for p in plots:
            left, right = self._y_room(p), 0.0
            label_shown = self.looks.visible("axis_labels", axis="y")
            if p.y_shown and self._y_label(p) and label_shown:
                # The labels of a column stand beside its longest texts.
                left = max(self._y_room(q) for q in plots if q.column == p.column)
                left += 5 + font.line * self._label_lines(p)
            a, b = self._column_rooms(p)
            left, right = (
                max(left, a),
                max(right, self._reach(p) + b + self._ref_room(p)),
            )
            lefts[p.column] = max(lefts[p.column], left)
            rights[p.column] = max(rights[p.column], right)
        return lefts, rights

    def _label_lines(self, plot: Plot) -> int:
        """A turned label can have two lines. How high the plot is, is not known yet."""
        font = self.looks.font("axis_labels", axis="y")
        text = self._y_label(plot)
        room = self._label_height(plot)
        return max(1, len(self.lines(text, font, room)))

    def _label_height(self, plot: Plot) -> float:
        """So long can a turned label be. The first round can only guess."""
        return self.heights.get(plot.row, math.inf) + 10

    def _x_ticks(self, plot: Plot, below: Mapping[str, str]) -> None:
        """Choose the marks and how their texts stand: beside each other, or turned."""
        side = plot.x
        name = self._by_x(plot)
        most = self.most.get(name, side.axis.most)
        font = self.looks.font("tick_labels", axis="x")
        free = side.said.get("ticks") is None and side.axis.ticks is None and not below
        while True:
            side.places, side.texts = self._ticks("x", side, most)
            if side.axis.thin and side.said.get("ticks") is None:
                self._thin(plot, font, below)
            if not free or most <= 2 or self._fits(plot, font, 0):
                break
            if side.axis.kind == "names":
                break
            most -= 1
        self.most[name] = most
        side.small = self._small_ticks("x", side)
        self._x2_ticks(plot, font)
        if not plot.x_shown:
            return
        if (said := side.said.get("rotation")) is not None:
            self._room_at(plot, font, float(said))
            return
        turned = self.turned.get(name, 0)
        while turned < 3 and not self._fits(plot, font, turned):
            turned += 1
        self.turned[name] = turned
        if turned == 3 and not self._fits(plot, font, 3):
            at = side.scale(side.places) * plot.wide
            gap = max(float(np.abs(np.diff(at)).min()), 0.1)
            raise TooSmall(
                f"{len(side.texts)} names have no room along the x axis",
                more_width=max((1.12 * font.size / gap - 1) * plot.wide, 1.0),
            )

    def _thin(self, plot: Plot, font: Font, below: Mapping[str, str]) -> None:
        """Keep the marks whose texts and numbers below have room beside each other."""
        side = plot.x
        sizes = [
            max((width(line, font) for line in self._tick_lines(t, font)), default=0.0)
            for t in side.texts
        ]
        if below:
            table = self.looks.font("axis_table")
            for _, _, cells in self._cells(plot, below):
                for i, cell in enumerate(cells):
                    sizes[i] = max(sizes[i], width(cell, table))
        at = side.scale(side.places) * plot.wide
        first, *between, last = np.argsort(at).tolist()

        def room(i: int, j: int) -> bool:
            return bool(at[j] - at[i] >= (sizes[i] + sizes[j]) / 2 + APART)

        keep = [first]
        for i in between:
            if room(keep[-1], i) and room(i, last):
                keep.append(i)
        keep = sorted([*keep, last])
        side.places = [side.places[i] for i in keep]
        side.texts = [side.texts[i] for i in keep]

    def _x2_ticks(self, plot: Plot, font: Font) -> None:
        """As many as have room beside each other."""
        if (side := plot.x2) is None:
            return
        for most in range(side.axis.most, 1, -1):
            if not self._again("x", side, plot.x):
                side.places, side.texts = self._ticks("x2", side, most)
            if self._fits(plot, font, 0, side):
                break
        else:
            raise TooSmall("the numbers at the top have no room", more_width=20.0)
        side.small = side.small or self._small_ticks("x2", side)

    def _again(self, which: str, side: Side, first: Side) -> bool:
        """The same marks as the first axis, unless the user wants others."""
        own = self.looks.words(f"{which}2_axis")
        if another_unit(own) or "ticks" in own:
            return False
        side.places, side.texts = [*first.places], [*first.texts]
        if "format" in own:
            side.texts = self._tick_texts(which, side.axis, side.said, side.places)
        return True

    def _room_at(self, plot: Plot, font: Font, angle: float) -> None:
        """Do the texts have room at the angle that the user chose?"""
        side = plot.x
        at = [float(v) for v in side.scale(side.places) * plot.wide]
        gap = min((abs(b - a) for a, b in pairwise(at)), default=math.inf)
        beside = gap * abs(math.sin(math.radians(angle))) >= 1.12 * font.size
        flat = self._fits(plot, font, 0) or (not angle and self._fits(plot, font, 1))
        if not (beside or flat):
            widest = max(
                width(v, font) for t in side.texts for v in self._tick_lines(t, font)
            )
            raise TooSmall(
                "the labels of the x axis have no room at this rotation",
                more_width=max(widest + APART - gap, 1.0) * (len(at) - 1),
            )

    def _angle(self, plot: Plot) -> float:
        said = plot.x.said.get("rotation")
        if said is not None:
            return float(said)
        name = self._by_x(plot)
        return {2: 45.0, 3: 90.0}.get(self.turned.get(name, 0), 0.0)

    def _slot(self, plot: Plot) -> float | None:
        """How wide a name can be before it needs another line."""
        name = self._by_x(plot)
        at = plot.x.scale(plot.x.places) * plot.wide
        said = plot.x.said.get("rotation")
        if said or (said is None and self.turned.get(name, 0) != 1):
            return None  # a turned name stays on one line
        gaps = [abs(b - a) for a, b in pairwise(at)]
        return (min(gaps) if gaps else plot.wide) - 4

    def _x_lines(self, plot: Plot, text: str, font: Font) -> list[Line]:
        """A name under the axis. A turned one stands on one line: "Jan 2024"."""
        lines = self._tick_lines(text, font, self._slot(plot))
        if not self._angle(plot):
            return lines
        return [tuple(run for one in lines for run in (*one, _measure.Run(" ")))[:-1]]

    def _fits(
        self, plot: Plot, font: Font, turned: int, side: Side | None = None
    ) -> bool:
        side = side or plot.x
        at = [float(v) for v in side.scale(side.places) * plot.wide]
        gaps = [abs(b - a) for a, b in pairwise(at)]
        gap = min(gaps) if gaps else math.inf
        if turned >= 2:
            return gap * math.sin(math.radians(45 if turned == 2 else 90)) >= (
                1.12 * font.size
            )
        room = None if turned == 0 else (gap if gaps else plot.wide) - 4
        if turned == 1 and side.axis.kind != "names" and not side.axis.places:
            return False
        rows = [self._tick_lines(t, font, room) for t in side.texts]
        if turned == 1 and max(map(len, rows), default=1) > 3:
            return False
        sizes = [max((width(line, font) for line in r), default=0.0) for r in rows]
        if side.axis.kind == "names" and room is None and not gaps:
            return max(sizes, default=0) <= plot.wide + 40
        shown = [(p, s) for p, s in zip(at, sizes, strict=True) if s]
        return all(
            abs(b - a) >= (s + t) / 2 + APART - 1 for (a, s), (b, t) in pairwise(shown)
        )

    def _overhang(self, plot: Plot, below: Mapping[str, str]) -> tuple[float, float]:
        """How far the texts under a plot reach beyond its ends."""
        side = plot.x
        at = [float(v) for v in side.scale(side.places) * plot.wide]
        left = right = 0.0
        font = self.looks.font("tick_labels", axis="x")
        if plot.x_shown and self.looks.visible("tick_labels", axis="x"):
            a = math.radians(self._angle(plot))
            for p, text in zip(at, side.texts, strict=True):
                size = max(
                    (width(v, font) for v in self._x_lines(plot, text, font)),
                    default=0.0,
                )
                if not a:
                    left, right = (
                        max(left, size / 2 - p),
                        max(right, p + size / 2 - plot.wide),
                    )
                    continue
                aside = abs(math.sin(a)) * font.size / 2
                far = size * math.cos(a) + aside
                go = (far, aside) if (a > 0) != plot.on_top else (aside, far)
                left, right = max(left, go[0] - p), max(right, p + go[1] - plot.wide)
        if plot.x2 and self.looks.visible("tick_labels", axis="x"):
            ends = plot.x2.scale(plot.x2.places) * plot.wide
            for p, text in zip(map(float, ends), plot.x2.texts, strict=True):
                half = max(width(v, font) for v in self._tick_lines(text, font)) / 2
                left, right = max(left, half - p), max(right, p + half - plot.wide)
        beyond = self._beyond_bars(plot) - plot.wide
        if side.scale.reverse:
            left = max(left, beyond)
        else:
            right = max(right, beyond)
        if self.spec.horizontal:  # the columns begin beyond the numbers at the bars
            columns = self._column_rooms(plot)[1] + self._ref_room(plot)
            right = max(right, self._reach(plot) + columns)
        if below and self.spec.below is not None:
            rows = self._cells(plot, below)
            at = self._cell_places(plot)
            font = self.looks.font("axis_table")
            sizes = [
                max((width(c[i], font) for _, _, c in rows if c), default=0.0)
                for i in range(len(at))
            ]
            near = min((abs(q - p) for p, q in pairwise(at)), default=math.inf)
            touch = any(abs(q - p) < (s + t) / 2 + 3 for (p, s), (q, t)
                        in pairwise(zip(at, sizes, strict=True)))  # fmt: skip
            if plot.on_top and touch and near > font.size + 1:
                self.upright = True
            if self.upright:
                sizes = [min(s, font.size - 2) for s in sizes]
            for (p, s), (q, t) in pairwise(zip(at, sizes, strict=True)):
                if abs(q - p) < (s + t) / 2 + 3:
                    raise TooSmall(
                        "the numbers below the axis would touch each other",
                        more_width=((s + t) / 2 + 3.5 - abs(q - p)) * (len(at) - 1),
                    )
            if at:
                first = int(np.argmin(at))
                last = int(np.argmax(at))
                # A heading goes on above the numbers, so it needs no room beside them.
                names = [n for h, n, _ in rows if n and not h and not plot.column]
                wide = max((width(n, font) for n in names), default=0.0)
                wide += 8 if wide else 0
                left = max(left, wide - 8 + max(8 + sizes[first] / 2 - at[first], TICK)
                           if wide else sizes[first] / 2 - at[first])  # fmt: skip
                right = max(right, at[last] + sizes[last] / 2 - plot.wide)
        return left, right

    # ---- numbers below the axis

    def _rows_wanted(self) -> dict[str, str]:
        """The kinds of rows, each with its heading."""
        below = self.spec.below
        if below is None or not self.looks.visible("axis_table"):
            return {}
        said = self.looks.words("axis_table").get("rows")
        return dict(said) if said else {k: below.heads[k] for k in below.shown}

    def _times(self, plot: Plot) -> list[float]:
        if self.spec.horizontal:  # each box has its numbers, whatever the ticks
            asked = self.looks.words("axis_table").get("at")
            side = plot.y if asked else replace(plot.y, said={})
            return self._ticks("y", side, side.axis.most)[0]
        below = self.spec.below
        if below and below.at and not self.looks.words("axis_table").get("at"):
            scale = plot.x.scale
            return [v for v in below.at if abs(scale(v) - 0.5) <= 0.5 + 1e-9]
        return plot.x.places

    def _by_box(self) -> bool:
        """Does each number stand right below its box, and not in a row of its group?"""
        return bool(self.looks.words("axis_table").get("beside"))

    def _cell_places(self, plot: Plot) -> list[float]:
        """The middle of each number below the axis, in points from the plot."""
        at = np.array(self._times(plot))
        if self._by_box() and self.spec.below:
            f, groups = self._shrunk(plot), self._groups(self.spec.below)
            side = [f * self.spec.beside[g] for g in groups]
            at = (at[:, None] + np.array(side)[None, :]).ravel()
        return [float(v) for v in plot.x.scale(at) * plot.wide]

    def _groups(self, below: Below) -> list[str]:
        return [g for g in below.groups if self.looks.visible("axis_table", g)]

    def _cells(
        self, plot: Plot, wanted: Mapping[str, str]
    ) -> list[tuple[bool, Line, list[Line]]]:
        """The rows: is it a heading, its name, and its numbers."""
        below = self.spec.below
        assert below is not None
        font = self.looks.font("axis_table")
        every = self._groups(below)
        out: list[tuple[bool, Line, list[Line]]] = []

        def one(text: str) -> Line:
            return (_measure.Run(text),)

        for word, head in wanted.items():
            groups = (
                ("",)
                if word in below.single
                else [
                    g
                    for g in below.only.get(word, every)
                    if self.looks.visible("axis_table", g)
                ]
            )
            alone = len(groups) < 2
            if self._by_box():
                if word in below.single:
                    raise InputError(
                        f"axis_table(beside=True): {head!r} has one number for all "
                        "groups, and here each box has its own. Leave out beside=True."
                    )
                each = [
                    below.count(word, plot.panel.name, g, [t])[0]
                    for t in self._times(plot) for g in every
                ]  # fmt: skip
                cells = [one(self.number(t)) for t in each]
                for i, line in enumerate(self.lines(head, font, 0.3 * self.wide)):
                    out.append((False, line, [] if i else cells))
                continue
            if not alone:
                out += [
                    (True, line, [])
                    for line in self.lines(
                        head, replace(font, bold=True), self.wide - 2 * PAD
                    )
                ]
            for g in groups:
                texts = below.count(word, plot.panel.name, g, self._times(plot))
                name = self.lines(head if alone else g, font, 0.3 * self.wide)
                cells = [one(self.number(t)) for t in texts]
                for i, line in enumerate(name):
                    out.append((False, line, cells if i == 0 else []))
        return out

    # ---- above and below a plot

    def _over(self, plot: Plot) -> tuple[list[Line], float]:
        """The heading of a panel, and room for the texts of upright lines."""
        lines: list[Line] = []
        high = 2.0 + self._top(plot)
        if plot.panel.name and self.looks.visible("panel_labels"):
            font = self.looks.font("panel_labels")
            room = self._heading_room(plot)
            lines = _measure.lines(self._heading_of(plot.panel), font, room)
            if (more := max(width(v, font) for v in lines) - room) > 5:
                raise TooSmall("the label of a panel has no room", more)
            lines += self.lines(plot.panel.more, replace(font, bold=False), room)
            high += font.line * len(lines) + 3
        if refs := self._ref_texts(plot, "x"):
            font = self.looks.font("data_labels")
            high += font.line * max(len(v) for _, v in refs) + 2
        if heads := [c.head for c in self._column_sizes(plot) if c.head]:
            # Beside the plot, but a heading of the panel can reach that far.
            font = self._column_font()
            beside = self.spec.paired  # the names stand between the two headings
            own = high - 2 if lines and plot.panel.name and not beside else 0.0
            high = max(high, own + font.line * max(map(len, heads)) + 5)
        return lines, high + self.above.get(plot.panel.name, 0.0)

    def _heading_room(self, plot: Plot) -> float:
        if self.spec.paired:
            return plot.wide
        return max(plot.wide, plot.reach[1] - plot.left)

    def _heading_of(self, panel: Panel) -> str:
        """The name can be changed with ``replace_text()``. The number stays."""
        name = self.own(panel.name)
        return f"{name} {self.number(panel.size)}".strip() if panel.size else name

    def _tick_depth(self, plot: Plot) -> float:
        """The room of the ticks and their texts below a plot."""
        return 1.0 if plot.on_top else self._text_depth(plot)

    def _text_depth(self, plot: Plot) -> float:
        if not plot.x_shown or plot.x.said.get("visible") is False:
            return 1.0
        if plot.x.axis.kind == "none":
            return 1.0 + self.beneath.get(plot.panel.name, 0.0)
        out = TICK
        if self.looks.visible("tick_labels", axis="x") and any(plot.x.texts):
            font = self.looks.font("tick_labels", axis="x")
            rows = [self._x_lines(plot, t, font) for t in plot.x.texts]
            if a := math.radians(self._angle(plot)):
                size = max(width(line, font) for r in rows for line in r)
                out += AIR + size * abs(math.sin(a)) + math.cos(a) * font.size
            else:
                out += AIR + font.line * max(map(len, rows))
        return out

    def _x_label(self, plot: Plot) -> str:
        if not self.looks.visible("axis_labels", axis="x"):
            return ""
        said = plot.x.said.get("label")
        return plot.x.axis.label if said is None else cast(str, said)

    def _under(self, plot: Plot, below: Mapping[str, str]) -> tuple[float, float]:
        """Where the rows of numbers begin, and the room of all that is below."""
        deep = self._tick_depth(plot)
        text = self._x_label(plot) if plot.x_shown and not plot.on_top else ""
        if text:
            font = self.looks.font("axis_labels", axis="x")
            deep += 2 + font.line * len(self.lines(text, font, plot.label_room))
        if plot.panel.corners and plot.x_shown:
            font = self.looks.font("axis_labels", axis="x")
            deep += 2 + font.line * max(len(v) for _, v in self._corners(plot))
        start = deep
        if below:
            font = self.looks.font("axis_table")
            deep += 6
            deep += sum(self._row_deep(row, font) for row in self._cells(plot, below))
        return start, deep

    def _row_deep(self, row: tuple[bool, Line, list[Line]], font: Font) -> float:
        """The height of a row of numbers below the axis, or of their heading."""
        head, _, cells = row
        if self.upright and cells:
            return max(max(width(c, font) for c in cells) + 5, font.line)
        return font.line * (1.15 if head else 1.0)

    def _wants(self, plot: Plot) -> float:
        """The height of a plot if the user says nothing."""
        panel = plot.panel
        if panel.height:
            return panel.height * self.base.size / 8
        if panel.rows:
            return self._row_height() * float(self._ends_of_rows(plot)[-1])
        wide = plot.wide or 0.8 * self.wide / self._grid(len(self.spec.panels))[0]
        if panel.square:
            return wide
        if panel.round:
            return self._circle(plot, None)[1]
        return min(max(0.45 * wide, 120.0), 215.0) * max(1.0, self.base.size / 9)

    def _row_height(self) -> float:
        return 1.75 * self.looks.font("text_columns").size

    def _least(self, plot: Plot) -> float:
        least = self._least_apart(plot) if self.spec.horizontal else 0.0
        if plot.panel.rows:
            font = self.looks.font("text_columns")
            ends = self._ends_of_rows(plot)
            rows_ = np.diff(ends)  # the texts of the row with the least room must fit
            lines = 1 + (rows_ - 1) / MORE
            need = float(((lines * font.line + 1) / rows_).max(initial=0.0))
            least = max(1.25 * font.size, need) * float(ends[-1])
        if plot.y.axis.kind == "names":
            font = self.looks.font("tick_labels", axis="y")
            rows = [
                len(self._tick_lines(t, font, 0.35 * self.wide))
                for t in plot.y.axis.texts or plot.y.axis.names
            ]
            most = max(rows, default=1)  # with air between two names of several lines
            names = (font.line * most + (3 if most > 1 else 0)) * len(rows)
            return max(least or LEAST[1] / 2, names)
        if plot.panel.rows:
            return least
        return max(least, min(LEAST[1], panel_least(plot.panel.height)))

    def _least_apart(self, plot: Plot) -> float:
        """So high that no two numbers at the y axis or in a column touch."""
        font, least = self.looks.font("tick_labels", axis="y"), 0.0
        ticks = self._ticks("y", plot.y, plot.y.axis.most)[0]
        rows = [[(v, 1.05 * font.size) for v in ticks]]
        for c in self._column_sizes(plot):
            rows.append([(at, own.line * len(lines) + 4 * (len(lines) > 1))
                         for at, (own, _, lines)
                         in zip(c.column.at, c.cells, strict=True)])  # fmt: skip
        for row in rows if plot.y.axis.kind != "names" else rows[1:]:
            spots = sorted((float(plot.y.scale(at)), high) for at, high in row)
            for (a, one), (b, two) in pairwise(spots):
                least = max(least, (one + two) / 2 / (b - a))
        return least

    # ---- the marks of the y axis, now that the height is known

    def _y_ticks(self, plot: Plot) -> None:
        self._up("y", plot.y, plot.high)
        if plot.y2 and not self._again("y", plot.y2, plot.y):
            self._up("y2", plot.y2, plot.high)
        elif plot.y2:
            plot.y2.small = self._small_ticks("y2", plot.y2)

    def _up(self, which: str, side: Side, size: float) -> None:
        font = self.looks.font("tick_labels", axis="y")
        for most in range(8, 1, -1):
            side.places, side.texts = self._ticks(which, side, most)
            at = [float(v) for v in side.scale(side.places) * size]
            gaps = [abs(b - a) for a, b in pairwise(at)]
            free = side.said.get("ticks") is None and side.axis.ticks is None
            if side.axis.kind == "names" or not gaps:
                break
            if min(gaps) >= (2.4 if free else 1.05) * font.size or most == 2:
                if min(gaps) < font.size:
                    raise TooSmall(
                        "the numbers of the y axis have no room",
                        more_height=(font.size - min(gaps)) * len(at),
                    )
                break
        side.small = self._small_ticks(which, side)

    # ---- a plot whose x axis goes around a center

    def _spokes(self, plot: Plot) -> tuple[Floats, Floats]:
        """The directions, clockwise from the top."""
        turn = 2 * np.pi * np.arange(n := len(plot.x.texts)) / n
        return np.sin(turn), np.cos(turn)

    def _spoke_names(self, plot: Plot) -> list[list[Line]]:
        if not self.looks.visible("tick_labels", axis="x"):
            return [[] for _ in plot.x.texts]
        font = self.looks.font("tick_labels", axis="x")
        room = min(10.5 * font.size, 0.24 * plot.wide)
        names = [str(self.own(t)) for t in plot.x.texts]
        words = [max((width(w, font) for w in n.split()), default=0.0) for n in names]
        return [self.lines(n, font, max(room, w + 0.5))
                for n, w in zip(names, words, strict=True)]  # fmt: skip

    def _circle(self, plot: Plot, high: float | None) -> tuple[float, float]:
        """Its radius, and the height that it needs with its names."""
        font = self.looks.font("tick_labels", axis="x")
        names, radius = self._spoke_names(plot), 0.4 * plot.wide
        spots = [*zip(*self._spokes(plot), names, strict=True)]
        for x, _, lines in spots:
            size = max((width(v, font) for v in lines), default=0.0)
            if abs(x) > 0.25:
                radius = min(radius, (plot.wide / 2 - size) / abs(x) - AWAY)
        deep = [
            (abs(y), font.line * len(v) * (1.0 if abs(y) >= 0.7 else 0.5))
            for _, y, v in spots
        ]
        if high is not None:
            radius = min(radius, *((high / 2 - h) / y - AWAY for y, h in deep if y > 0))
        need = 2 * max((radius + AWAY) * y + h for y, h in deep)
        return radius, max(need, 2 * radius)

    def _go_round(self, page: Page, plot: Plot) -> None:
        """Rings, spokes and names. The marks get their places in points."""
        name, side = plot.panel.name, plot.y
        font = self.looks.font("tick_labels", axis="x")
        radius = self._circle(plot, plot.high)[0]
        names, (across, up) = self._spoke_names(plot), self._spokes(plot)
        self._room_around(plot, radius, names)
        scale = side.scale
        if scale.low != 0:
            raise InputError(
                "y_axis(): the center of a radar plot is 0. Set only the outer ring, "
                f"limits=(0, {scale.high:g})."
            )
        most = max((float(np.nanmax(m.y)) for m in plot.marks
                    if len(m.y) and not np.isnan(m.y).all()), default=0.0)  # fmt: skip
        if most > scale.high * (1 + 1e-9):
            raise InputError(
                f"y_axis(): the highest value is {most:.1f}, above limits=(0, "
                f"{scale.high:g}). A line cannot leave the plot. Write a higher limit."
            )
        side.said = {"format": "percent", **side.said} if side.axis.percent else (
            side.said)  # fmt: skip
        for many in (5, 4, 3, 2):  # the last ring is the end, if it can
            side.places, side.texts = self._ticks("y", side, many)
            if (
                side.places
                and np.isclose(side.places[-1], scale.high)
                and len(self._ring_spots(plot, side, radius)) == len(side.places) - 1
            ):
                break
        middle_ = plot.left + plot.wide / 2, plot.bottom + plot.high / 2

        def moved_(m: Mark) -> Mark:
            i, far = m.x.astype(int), np.asarray(scale(m.y)) * radius
            return replace(m, x=plot.wide / 2 + across[i] * far,
                           y=plot.high / 2 + up[i] * far)  # fmt: skip

        marks = [moved_(m) for m in plot.marks]
        rings = []
        if self.looks.visible("grid", axis="y"):
            turn = np.linspace(0, 2 * np.pi, 181)
            rings = [
                Mark("grid", "line", plot.wide / 2 + far * np.sin(turn),
                     plot.high / 2 + far * np.cos(turn), axis="y")
                for far in np.asarray(scale(side.places)) * radius if far > 0
            ]  # fmt: skip
        plot.marks = (*rings, *marks)
        plot.x = replace(plot.x, scale=Scale(0.0, plot.wide), places=[])
        plot.y = replace(side, scale=Scale(0.0, plot.high))
        if self.looks.visible("grid", axis="x"):
            look = self.looks.look("grid", axis="x")
            x, y = middle_
            page.strokes += [
                Stroke(x, y, x + radius * a, y + radius * b, look, True, "grid", "x")
                for a, b in zip(across, up, strict=True)
            ]
        for x, y, lines in zip(across, up, names, strict=True):
            for i, line in enumerate(lines):
                box = _beside_spoke(x, y, radius, width(line, font),
                                    font.line * len(lines))  # fmt: skip
                at = middle_[1] + box[3] - font.line * (i + 0.5)
                place = middle_[0] + box[0], middle(at, font)
                page.texts.append(
                    Text(*place, line, font, "tick_labels", panel=name, axis="x")
                )
        self._ring_texts(page, plot, side, radius)

    def _ring_spots(
        self, plot: Plot, side: Side, radius: float
    ) -> list[tuple[Line, float, float]]:
        """The numbers of the rings that have room, and their middles.

        They stand between the first two spokes, where no line has a corner.
        """
        font, out = self._ring_font(), []
        turn = np.pi / len(plot.x.texts)
        most, last = 0.0, (np.inf, np.inf)
        for far, text in [*zip(side.scale(side.places), side.texts, strict=True)][::-1]:
            line = self.lines(text, font)[0]
            x, y = (float(far) * radius * f(turn) for f in (math.sin, math.cos))
            w = width(line, font)
            free = last[0] - x >= (w + most) / 2 + 2 or last[1] - y >= font.line
            if far > 0 and free:
                out.append((line, x, y))
                most, last = w, (x, y)
        return out[::-1]

    def _ring_font(self) -> Font:
        font = self.looks.font("tick_labels", axis="y")
        return replace(font, size=0.875 * font.size)

    def _ring_texts(self, page: Page, plot: Plot, side: Side, radius: float) -> None:
        hidden = side.said.get("visible") is False
        if hidden or not self.looks.visible("tick_labels", axis="y"):
            return
        font, spots = self._ring_font(), self._ring_spots(plot, side, radius)
        for line, x, y in spots:
            x, y = x + plot.left + plot.wide / 2, y + plot.bottom + plot.high / 2
            w = width(line, font)
            page.boxes.append(Box(x - w / 2 - 1, y - font.size / 2, w + 2, font.size,
                                  {"color": "white", "alpha": 0.8}, False))  # fmt: skip
            page.texts.append(
                Text(x - w / 2, middle(y, font), line, font, "tick_labels",
                     panel=plot.panel.name, axis="y")
            )  # fmt: skip
        if lost := sum(v > 0 for v in side.places) - len(spots):
            rings = "1 ring" if lost == 1 else f"{lost} rings"
            self.note(f"{rings} without a number, for lack of space.", by_size=True)

    def _room_around(
        self, plot: Plot, radius: float, names: Sequence[Sequence[Line]]
    ) -> None:
        """No two names touch, and something is left of the plot."""
        font = self.looks.font("tick_labels", axis="x")
        spots = [*zip(*self._spokes(plot), names, strict=True)]

        def fits(radius: float) -> bool:
            boxes = [
                _beside_spoke(x, y, radius, max(width(v, font) for v in lines),
                              font.line * len(lines))
                for x, y, lines in spots if lines
            ]  # fmt: skip
            return radius >= 30 and not any(
                a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]
                for a, b in zip(boxes, [*boxes[1:], *boxes[:1]], strict=True)
            )

        if fits(radius):
            return
        need = next((r for r in range(30, 1000, 5) if r > radius and fits(r)), 1000)
        columns = self._grid(len(self.spec.panels))[0]
        more = 2.0 * (need - radius) + 2
        by_height = self.high is not None and radius < self._circle(plot, None)[0] - 1
        raise TooSmall(
            f"{len(names)} names have no room around the plot. Choose fewer with "
            "at_least= or levels=, or shorter ones with levels=",
            **{"more_height" if by_height else "more_width": more * columns},
        )

    # ---- everything with its place

    def _frame(self, page: Page, plot: Plot) -> None:
        looks, name = self.looks, plot.panel.name
        left, bottom = plot.left, plot.bottom
        right, top = left + plot.wide, bottom + plot.high
        if looks.visible("stripes") and plot.panel.rows and plot.column == 0:
            look = looks.look("stripes")
            rows = self._ends_of_rows(plot)
            edges = top - rows / rows[-1] * plot.high
            for a, b in list(pairwise(map(float, edges)))[1::2]:
                box = Box(PAD - 3, b, self.wide - 2 * PAD + 6, a - b, look)
                page.boxes.append(replace(box, part="stripes"))
        for which, side in (("x", plot.x), ("y", plot.y)):
            for part, places in (("grid", side.places), ("minor_grid", side.small)):
                said = looks.visible(part, axis=which)
                named = any(
                    s.part == part and s.axis in (None, which) for s in looks.says
                )
                if not said or (part == "grid" and not side.axis.grid and not named):
                    continue
                if side.axis.kind == "names" and not named:
                    continue
                look = looks.look(part, axis=which)
                for v in side.scale(places):
                    if which == "x":
                        x = left + float(v) * plot.wide
                        line = Stroke(x, bottom, x, top, look, True, part, "x")
                    else:
                        y = bottom + float(v) * plot.high
                        line = Stroke(left, y, right, y, look, True, part, "y")
                    page.strokes.append(line)
        bordered = looks.visible("borders", panel=name)
        if bordered:
            look = looks.look("borders", panel=name)
            for a, b, c, d in (
                (left, bottom, right, bottom), (left, top, right, top),
                (left, bottom, left, top), (right, bottom, right, top),
            ):  # fmt: skip
                page.strokes.append(Stroke(a, b, c, d, look, part="borders"))
        for which, side in (("x", plot.x), ("y", plot.y)):
            if not looks.visible("axis_lines", axis=which):
                continue
            paired = which == "y" and self.spec.paired
            if side.axis.kind == "none" and not paired:
                continue
            if side.said.get("visible") is False:
                continue
            if which == "x" and self.spec.stacked and not plot.x_shown:
                continue  # one axis at the bottom for all
            look = looks.look("axis_lines", axis=which)
            edge, way = (top, -1) if plot.on_top else (bottom, 1)
            if not bordered:
                start = right if paired and not plot.column else left
                ends = (left, edge, right, edge) if which == "x" else (
                    start, bottom, start, top)  # fmt: skip
                page.strokes.append(Stroke(*ends, look, False, "axis_lines", which))
            if side.axis.kind == "names" and which == "y":
                continue
            for places, size in ((side.places, TICK), (side.small, SMALL_TICK)):
                for v in map(float, side.scale(places)):
                    if which == "x":
                        x = left + v * plot.wide
                        page.strokes.append(
                            Stroke(
                                x,
                                edge,
                                x,
                                edge - way * size,
                                look,
                                False,
                                "axis_lines",
                                "x",
                            )
                        )
                    else:
                        y = bottom + v * plot.high
                        page.strokes.append(
                            Stroke(
                                left, y, left - size, y, look, False, "axis_lines", "y"
                            )
                        )
        for which, twin in (("x", plot.x2), ("y", plot.y2)):
            if twin is not None:
                self._frame_again(page, plot, which, twin, bordered)
        if plot.y_shown and looks.visible("tick_labels", axis="y"):
            if plot.y.said.get("visible") is False:
                return
            font = looks.font("tick_labels", axis="y")
            room = 0.35 * self.wide if plot.y.axis.kind == "names" else None
            for v, text in zip(plot.y.scale(plot.y.places), plot.y.texts, strict=True):
                if not text:
                    continue
                lines = self._tick_lines(text, font, room)
                y = bottom + float(v) * plot.high + font.line * (len(lines) - 1) / 2
                for row in lines:
                    x = left - TICK - AIR - width(row, font)
                    page.texts.append(
                        Text(
                            x,
                            middle(y, font),
                            row,
                            font,
                            "tick_labels",
                            panel=name,
                            axis="y",
                        )
                    )
                    y -= font.line

    def _frame_again(
        self, page: Page, plot: Plot, which: str, side: Side, bordered: bool
    ) -> None:
        """A second axis: its line, ticks, numbers and label."""
        looks, name, tops = self.looks, plot.panel.name, which == "x"
        left, bottom = plot.left, plot.bottom
        right, top = left + plot.wide, bottom + plot.high
        over = top + self.above.get(name, 0.0)  # beyond the brackets
        aside = right + self.aside.get(name, 0.0)
        at = [
            float(v)
            for v in side.scale(side.places) * (plot.wide if tops else plot.high)
        ]

        def put(x: float, y: float, x2: float, y2: float) -> None:
            look = looks.look("axis_lines", axis=which)
            page.strokes.append(
                Stroke(x, y, x2, y2, look, False, "axis_lines", f"{which}2")
            )

        def write(line: Line, x: float, y: float, part: str, turn: float = 0) -> None:
            font = looks.font(part, axis=which)
            page.texts.append(Text(x, y, line, font, part, turn, name, f"{which}2"))

        if looks.visible("axis_lines", axis=which):
            if tops and (over > top or not bordered):
                put(left, over, right, over)
            elif not tops and not bordered:
                put(aside, bottom, aside, top)
            small = side.scale(side.small) * (plot.wide if tops else plot.high)
            for places, long in ((at, TICK), (map(float, small), SMALL_TICK)):
                for v in places:
                    if tops:
                        put(left + v, over, left + v, over + long)
                    else:
                        put(aside, bottom + v, aside + long, bottom + v)
        font = looks.font("tick_labels", axis=which)
        shown = looks.visible("tick_labels", axis=which)
        for v, text in zip(at, side.texts, strict=True):
            lines = self._tick_lines(text, font) if shown and text else []
            for i, line in enumerate(lines):
                x, y = aside + TICK + AIR, bottom + v + font.line * (
                    (len(lines) - 1) / 2 - i)  # fmt: skip
                if tops:
                    x = left + v - width(line, font) / 2
                    y = over + TICK + AIR + font.line * (len(lines) - i - 0.5)
                write(line, x, middle(y, font), "tick_labels")
        font = looks.font("axis_labels", axis=which)
        room = plot.label_room if tops else self._label_height(plot)
        lines = self._label_of(which, side, font, room)
        for i, line in enumerate(lines):
            half = width(line, font) / 2
            if tops:
                y = (
                    over
                    + self._top_ticks(plot)
                    + 2
                    + font.line * (len(lines) - i - 0.5)
                )
                x = left + plot.wide / 2 - half
                write(line, x, middle(y, font), "axis_labels")
                continue
            if 2 * half > plot.high + 20:
                raise TooSmall("the label of the y axis is longer than the plot",
                               more_height=2 * half - plot.high - 20)  # fmt: skip
            x = aside + max(self._tick_room("y2", side), TICK) + 5
            x += font.line * (i + 0.5) + 0.36 * font.size
            write(line, x, bottom + plot.high / 2 - half, "axis_labels", 90.0)

    def _shift(self, free: float, usual: str = "") -> float:
        """How far to the right a label of a panel stands. ``free``: the room beside it.

        ``usual``: where this figure has its labels, if the user says nothing.
        """
        said = self.looks.words("panel_labels")
        align = said.get("align") or usual or said.get("usual", "center")
        return max(free, 0.0) * SHIFT[align]

    def _heading(self, page: Page, plot: Plot, over: tuple[list[Line], float]) -> None:
        bold, room = self.looks.font("panel_labels"), self._heading_room(plot)
        name = len(self.lines(plot.panel.name, bold, room))
        y = plot.bottom + plot.high + over[1] - 2
        usual = ("left" if plot.column else "right") if self.spec.paired else ""
        plain = replace(bold, bold=False)
        fonts = [bold if i < name else plain for i in range(len(over[0]))]
        wide = max([plot.wide, *map(width, over[0], fonts)])  # a name can be wider
        for line, font in zip(over[0], fonts, strict=True):
            x = plot.left + self._shift(wide - width(line, font), usual)
            page.texts.append(
                Text(x, middle(y - font.line / 2, font), line, font, "panel_labels",
                     panel=plot.panel.name)
            )  # fmt: skip
            y -= font.line

    def _x_texts(self, page: Page, plot: Plot) -> None:
        if not plot.x_shown or not self.looks.visible("tick_labels", axis="x"):
            return
        if plot.x.said.get("visible") is False:
            return
        font, name = self.looks.font("tick_labels", axis="x"), plot.panel.name
        above = plot.on_top
        top = plot.bottom - TICK - AIR
        angle = self._angle(plot)
        a = math.radians(angle)
        for v, text in zip(plot.x.scale(plot.x.places), plot.x.texts, strict=True):
            if not text:
                continue
            x = plot.left + float(v) * plot.wide
            lines = self._x_lines(plot, text, font)
            if above:  # its last line stands right above the plot
                top = plot.bottom + plot.high + TICK + AIR + font.line * len(lines)
            if not a:
                for i, line in enumerate(lines):
                    y = middle(top - font.line * (i + 0.5), font)
                    page.texts.append(
                        Text(x - width(line, font) / 2, y, line, font, "tick_labels",
                             panel=name, axis="x")
                    )  # fmt: skip
                continue
            (line,) = lines
            size = width(line, font) if (a > 0) != above else 0.0
            half = math.cos(a) * font.size / 2
            y = plot.bottom + plot.high + TICK + AIR + half if above else top - half
            page.texts.append(
                Text(
                    x - size * math.cos(a) + 0.36 * font.size * math.sin(a),
                    y - size * math.sin(a) - 0.36 * font.size * math.cos(a),
                    line, font, "tick_labels", angle, name, "x",
                )
            )  # fmt: skip

    def _labels(self, page: Page, plots: Sequence[Plot]) -> None:
        """The names of the axes. One for all panels, if they share it."""
        font = self.looks.font("axis_labels", axis="x")
        done: set[tuple[Any, ...]] = set()
        for p in plots:
            deep = self._tick_depth(p) + 2
            corners = self._corners(p) if p.x_shown else []
            for (x, align), lines in corners:
                for i, line in enumerate(lines):
                    at = x - width(line, font) if align == "right" else x
                    y = middle(p.bottom - deep - font.line * (i + 0.5), font)
                    text_ = Text(
                        at, y, line, font, "axis_labels", panel=p.panel.name, axis="x"
                    )
                    page.texts.append(text_)
            if corners:
                deep += 2 + font.line * max(len(v) for _, v in corners)
            text = self._x_label(p) if p.x_shown else ""
            names = self.lines(text, font, p.label_room)
            for i, line in enumerate(names):
                x = p.left + p.wide / 2 - width(line, font) / 2
                y = p.bottom - deep - font.line * (i + 0.5)
                if p.on_top:
                    y = p.bottom + p.high + self._text_depth(p) + 2
                    y += font.line * (len(names) - i - 0.5)
                page.texts.append(
                    Text(
                        x,
                        middle(y, font),
                        line,
                        font,
                        "axis_labels",
                        panel=p.panel.name,
                        axis="x",
                    )
                )
        font = self.looks.font("axis_labels", axis="y")
        if not self.looks.visible("axis_labels", axis="y"):
            return
        for p in plots:
            text = self._y_label(p)
            if not p.y_shown or not text or (p.row, p.column) in done:
                continue
            done.add((p.row, p.column))
            room = 5 + max(self._y_used(q) for q in plots if q.column == p.column)
            lines = self.lines(text, font, self._label_height(p))
            for i, line in enumerate(reversed(lines)):
                size = width(line, font)
                y = p.bottom + min(p.high - size, max(0.0, (p.high - size) / 2))
                if size > p.high + 20:
                    raise TooSmall(
                        "the label of the y axis is longer than the plot",
                        more_height=(size - p.high - 20)
                        * (1 + max(q.row for q in plots)),
                    )
                x = p.left - room - font.line * (i + 0.5) + 0.36 * font.size
                page.texts.append(
                    Text(x, y, line, font, "axis_labels", 90.0, p.panel.name, "y")
                )

    def _rows(self, page: Page, plot: Plot, below: Mapping[str, str]) -> None:
        if not below or self.spec.below is None:
            return
        font, name = self.looks.font("axis_table"), plot.panel.name
        rows = self._cells(plot, below)
        at = [plot.left + v for v in self._cell_places(plot)]
        if not at:
            return
        first = int(np.argmin(at))
        cell = max((width(c[first], font) for _, _, c in rows if c), default=0.0)
        cell = font.size if self.upright else cell
        names = max((width(n, font) for h, n, _ in rows if not h), default=0.0)
        left = min(at[first] - cell / 2 - 8, plot.left - TICK) - names
        y = plot.bottom - self._under(plot, {})[0] - 6
        for head, text, cells in rows:
            own = replace(font, bold=True) if head else font
            deep = self._row_deep((head, text, cells), font)
            y -= deep / 2
            if plot.column == 0:
                page.texts.append(
                    Text(left, middle(y, own), text, own, "axis_table", panel=name)
                )
            for x, line in zip(at, cells, strict=False):
                half = width(line, font) / 2
                where = (x + 0.36 * font.size, y - half, 90.0) if self.upright else (
                    x - half, middle(y, font), 0.0)  # fmt: skip
                page.texts.append(
                    Text(*where[:2], line, font, "axis_table", where[2], name)
                )
            y -= deep / 2

    # ---- columns of text beside a plot

    def _column_sizes(self, plot: Plot) -> list[_Column]:
        """The columns that are shown, in their order, with the lines of each text."""
        if not (columns := self._texts_beside(plot)):
            return []
        said = self.looks.words("text_columns", panel=plot.panel.name)
        heads, sides = said.get("columns"), said.get("sides", {})
        wrap, share, split, _ = NARROW[self.narrow]
        font = self._column_font()
        out = []
        for c in columns:
            chosen = c.first or (c.key in heads if heads else not c.hidden)
            if not chosen or (c.once and plot.column):
                continue
            side = sides.get(c.key, c.side)
            if side == "center":  # between two plots
                side = "left" if plot.column else "right"
            head = heads.get(c.key) if heads else None
            head = c.head if head is None else head
            head = _LEVEL.sub(lambda m: self.number(m[0]), head)
            cells, most = [], 0.0
            for i, text in enumerate(c.texts):
                if c.groups and not self.looks.visible("text_columns", c.groups[i]):
                    text = ""
                own = replace(font, bold=font.bold or bool(c.bold and c.bold[i]))
                more = 9.0 * c.indent[i] if c.indent else 0.0
                if c.first:
                    lines = self.lines(text, own, share * self.wide - more)
                else:
                    lines = self._cell(self.cell(text), own, split)
                cells.append((own, more, lines))
                most = max([most, *(width(v, own) + more for v in lines)])
            bold = replace(font, bold=True)
            # A little wider than its texts, so that "Hazard ratio" stays together.
            words = [most, 21.0, *(width(v, bold) for v in str(self.own(head)).split())]
            over = self.lines(head, bold, 1.15 * max(words) if wrap else None)
            size = max([most, *(width(v, bold) for v in over)])
            out.append(_Column(c, side, over, cells, size))
        order = [*heads] if heads else []
        out.sort(
            key=lambda v: (len(order) if v.side == "right" else -1) if v.column.first
            else order.index(v.column.key) if v.column.key in order else -1
        )  # fmt: skip
        return out

    def _column_font(self) -> Font:
        return self.looks.font("axis_table" if self.spec.horizontal else "text_columns")

    def _texts_beside(self, plot: Plot) -> Sequence[TextColumn]:
        """Those of the figure, or the numbers at each box of a horizontal one."""
        below = self.spec.below
        if not self.spec.horizontal or below is None:
            shown = self.looks.visible("text_columns")
            return plot.panel.columns if shown else ()
        out = []
        for word, head in self._rows_wanted().items():
            texts: list[str] = []
            at: list[float] = []
            for g in ("",) if word in below.single else self._groups(below):
                places = self._times(plot)
                texts += below.count(word, plot.panel.name, g, places)
                beside = plot.shrunk * self.spec.beside.get(g, 0.0)
                at += [v + beside for v in places]
            out.append(TextColumn(head, texts, at, "right", key=word))
        return out

    def _reach(self, plot: Plot) -> float:
        """How far numbers at bars, brackets and a second axis reach to the right."""
        bars = 0.0
        if self.spec.horizontal and plot.wide and not plot.x.scale.reverse:
            bars = self._beyond_bars(plot) - plot.wide
        return max(bars, self.aside.get(plot.panel.name, 0.0)) + self._right(plot)

    def _column_rooms(self, plot: Plot) -> tuple[float, float]:
        rooms = {"left": 0.0, "right": 0.0}
        for c in self._column_sizes(plot):
            rooms[c.side] += c.size + NARROW[self.narrow][3]
        return rooms["left"], rooms["right"]

    def _columns(self, page: Page, plot: Plot) -> None:
        name = plot.panel.name
        bold = replace(self._column_font(), bold=True)
        part = "axis_table" if self.spec.horizontal else "text_columns"
        left = self._column_rooms(plot)[0]
        gap = NARROW[self.narrow][3]
        right = plot.left + plot.wide + self._reach(plot)
        x = {"left": plot.left - left, "right": right + gap}
        for c in self._column_sizes(plot):
            start, size = x[c.side], c.size
            x[c.side] += size + gap

            def put(line: Line, y: float, own: Font, more: float = 0.0, c: Any = c,
                    start: float = start, size: float = size) -> None:  # fmt: skip
                w = width(line, own)
                go = {"left": more, "center": (size - w) / 2, "right": size - w}
                at = start + go[c.column.align]
                page.texts.append(Text(at, middle(y, own), line, own, part, panel=name))

            top = plot.bottom + plot.high + (3 if self.spec.paired else 4)
            for i, line in enumerate(reversed(c.head)):
                put(line, top + bold.line * (i + 0.5), bold)
            places = self._row_place(plot, np.asarray(c.column.at, float))
            for at, (own, more, lines) in zip(places, c.cells, strict=True):
                y = plot.bottom + float(plot.y.scale(at)) * plot.high
                y += own.line * (len(lines) - 1) / 2
                for line in lines:
                    put(line, y, own, more)
                    y -= own.line

    def _row_heights(self, plots: Sequence[Plot]) -> None:
        """The rows of plots beside each other have the same heights."""
        for r in {p.row for p in plots}:
            here = [p for p in plots if p.row == r]
            many = np.ones(max(p.panel.rows for p in here))
            for p in (p for p in here if p.panel.rows):
                for things in self._in_rows(p):
                    for a, _, lines in things:
                        many[round(a)] = max(many[round(a)], lines)
                    for (a, one, _), (b, two, _) in pairwise(things):
                        if b > a and round(a) == round(b):
                            # So high is a row whose two texts or symbols do not touch.
                            high = (one + two) / 2 / (b - a)
                            more = 1 + (high / self._row_height() - 1) / MORE
                            many[round(a)] = max(many[round(a)], more)
            self.row_ends[r] = np.append(0.0, np.cumsum(1 + MORE * (many - 1)))

    def _in_rows(self, plot: Plot) -> Iterator[list[tuple[float, float, int]]]:
        """Texts and symbols in the rows: place, height, and number of lines."""
        line = self.looks.font("text_columns").line
        for c in self._column_sizes(plot):
            texts = [len(v) for _, _, v in c.cells]
            # A result that is missing keeps its line; one of a hidden group does not.
            shown = [self.looks.visible("text_columns", g)
                     for g in c.column.groups or [""] * len(texts)]  # fmt: skip
            cells = zip(c.column.at, texts, shown, strict=True)
            yield sorted((at, (many or own) * line, many) for at, many, own in cells)
        found: dict[str, list[tuple[float, float, int]]] = {"points": [], "text": []}
        for m in plot.panel.marks:
            name = plot.panel.name
            if m.shape in found and self.looks.visible(
                m.part, m.group, name, key=m.key
            ):
                if m.shape == "text":
                    high = self.looks.font(m.part, m.group, name, key=m.key).line
                else:
                    look = self.looks.look(m.part, m.group, name, key=m.key, own=m.own)
                    high = look["markersize"] + 1
                found[m.shape] += [(float(y), high, 1) for y in m.y]
        for things in found.values():
            yield sorted(things)

    def _ends_of_rows(self, plot: Plot) -> Floats:
        return self.row_ends.get(plot.row, np.arange(plot.panel.rows + 1.0))

    def _row_place(self, plot: Plot, y: Any) -> Any:
        """The middle of row 3 on the y axis, when a row above has two lines."""
        if not plot.panel.rows:
            return y
        ends, rows = self._ends_of_rows(plot), plot.panel.rows
        return (
            np.interp(np.asarray(y, float) + 0.5, np.arange(rows + 1), ends)
            * (rows / ends[-1])
            - 0.5
        )

    def _in_its_row(self, plot: Plot, m: Mark) -> Mark:
        """A bar is as thick in a row of two lines as in the others."""
        if m.y2 is None or not plot.panel.rows:
            return replace(m, y=self._row_place(plot, m.y))
        if m.shape != "bars" and not m.at_bar:
            y, y2 = (self._row_place(plot, v) for v in (m.y, m.y2))
            return replace(m, y=y, y2=y2)
        share = plot.panel.rows / float(self._ends_of_rows(plot)[-1])
        half = (m.y2 - m.y) / 2 * share
        middle_ = self._row_place(plot, (m.y + m.y2) / 2)
        return replace(m, y=middle_ - half, y2=middle_ + half)

    def _corners(self, plot: Plot) -> list[tuple[tuple[float, str], list[Line]]]:
        """The texts under the ends of the axis, or beside its middle."""
        font = self.looks.font("axis_labels", axis="x")
        if plot.panel.middle is None:
            ends = {"left": plot.left, "right": plot.left + plot.wide}
            return [
                ((ends[side], side), self.lines(text, font, plot.wide / 2 - 6))
                for side, text in plot.panel.corners
            ]
        at = min(max(float(plot.x.scale(plot.panel.middle)), 0.0), 1.0)
        x = plot.left + at * plot.wide
        out = []
        for side, text in plot.panel.corners:
            left = side == "left"
            room = (x - plot.reach[0] if left else plot.reach[1] - x) - 6
            said = self.own(text)
            said = f"\N{LEFTWARDS ARROW} {said}" if left else (
                f"{said} \N{RIGHTWARDS ARROW}")  # fmt: skip
            lines = self.lines(said, font, room)
            if (more := max(width(v, font) for v in lines) - room) > 0.5:
                raise TooSmall("a text under the axis has no room", more_width=more)
            place = (x - 6, "right") if left else (x + 6, "left")
            out.append((place, lines))
        return out

    # ---- above and beyond the data

    def _arrows(self, page: Page, plot: Plot) -> None:
        """The heads at the ends of intervals that go on beyond the axis."""
        for m, x, y, way in plot.arrows:
            assert m.y2 is not None
            level = bool(np.all(m.y == m.y2))
            a, b = plot.at(x, self._row_place(plot, y))
            a, back = float(a) + (0 if level else m.aside), HEAD * way
            page.marks.append(
                Mark(
                    m.part, "line", np.array([a - back * level, a]),
                    np.array([float(b) - back * (not level), float(b)]),
                    group=m.group, own=m.own, key=m.key, caps=HEAD,
                )
            )  # fmt: skip

    def _bar_ends(self, plot: Plot, m: Mark, marks: Sequence[Mark]) -> Floats:
        """Where the numbers of these bars can begin: beyond the interval as well."""
        assert m.x2 is not None and m.y2 is not None
        level = _lying(plot)
        at, ends = ((m.y + m.y2) / 2, m.x2) if level else ((m.x + m.x2) / 2, m.y2)
        for s in marks:
            if s.part != "error_bars" or s.group != m.group or s.x2 is None:
                continue
            if self.looks.visible("error_bars", s.group, plot.panel.name):
                there, high = (s.y, s.x2) if level else (s.x, cast(Floats, s.y2))
                same = np.isclose(at[:, None], there[None, :], atol=1e-6)
                ends = np.maximum(ends, np.where(same, high, 0.0).max(1, initial=0))
        scale = (plot.x if level else plot.y).scale
        out: Floats = np.clip(ends, scale.low, scale.high)
        return out

    def _number_font(self, plot: Plot, m: Mark) -> Font:
        return self.looks.font("data_labels", m.group, plot.panel.name, key=m.key)

    def _beyond_bars(self, plot: Plot) -> float:
        """How far the numbers at lying bars reach, in points from where they start."""
        name, out = plot.panel.name, 0.0
        if not _lying(plot):
            return out
        for m in plot.panel.marks:
            if m.at_bar == "end" and self.looks.visible("data_labels", m.group, name):
                font = self._number_font(plot, m)
                ends = plot.x.scale(self._bar_ends(plot, m, plot.panel.marks))
                ends = 1 - ends if plot.x.scale.reverse else ends
                for v, text in zip(ends * plot.wide, m.texts, strict=True):
                    out = max(out, float(v) + 3 + width(self.number(text), font))
        return out

    def _turn_numbers(self, plots: Sequence[Plot]) -> None:
        """All numbers at bars stand alike: flat, turned, or not at all."""
        self.lying = 0.0
        for plot in plots:
            marks = [m for m in plot.marks if m.at_bar == "end" and len(m.texts)
                     and m.shape == "text"]  # fmt: skip
            if not marks:
                continue
            level = _lying(plot)
            both = [
                plot.at(0, (m.y + cast(Floats, m.y2)) / 2)[1] if level
                else plot.at((m.x + cast(Floats, m.x2)) / 2, 0)[0]
                for m in marks
            ]  # fmt: skip
            gaps = np.diff(np.unique(np.concatenate(both).round(3)))
            gap = float(gaps.min(initial=plot.high if level else plot.wide))
            for m in marks:
                font = self._number_font(plot, m)
                most = max(width(self.number(t), font) for t in m.texts)
                if (font.size if level else most + 1.5) <= gap:
                    continue
                if level or 1.02 * font.size > gap:
                    self.lying = None
                elif self.lying is not None:
                    self.lying = 90.0
        if self.lying is None and not self._tell_cut_bars(plots):
            self.note("The bars are too thin to be labeled.", by_size=True)

    def _tell_cut_bars(self, plots: Sequence[Plot]) -> bool:
        """The values of cut bars, if there is no room for them at the bars."""
        found = [
            (float(end), text) for p in plots for m in p.marks if m.at_bar == "end"
            and m.shape == "text" and m.y2 is not None
            and not self.looks.visible(m.part, m.group, p.panel.name, key=m.key)
            for end, text in zip(m.y2, m.texts, strict=True)
        ]  # fmt: skip
        texts = [t for _, t in sorted(found, reverse=True)]
        if len(texts) > 8:
            sides = [sorted(v for v in found if (v[0] < 0) == down) for down in (1, 0)]
            ends = [f"{v[0][1]} to {v[-1][1]}" for v in sides if v]
            what = f"{len(texts)} cut bars: {' and '.join(ends)}"
            self.note(f"Values of the {what}.", by_size=True)
        elif texts:
            self.note(f"Values of the cut bars: {listed(texts)}.", by_size=True)
        return bool(texts)

    def _numbers_at_bars(self, page: Page, plot: Plot) -> None:
        """Beyond the end of each bar, or in the middle of its part."""
        level, turned = _lying(plot), plot.x.scale.reverse
        lines = {s.x for s in page.strokes if s.part == "reflines" and s.x == s.x2}
        crossed = sorted(lines, reverse=turned)
        for m in plot.marks:
            if m.at_bar == "middle":
                self._numbers_within(page, plot, m)
            elif m.at_bar == "end" and m.shape == "text" and self.lying is not None:
                assert m.x2 is not None and m.y2 is not None
                font, name = self._number_font(plot, m), plot.panel.name
                x, y = plot.at((m.x + m.x2) / 2, (m.y + m.y2) / 2)
                ends = self._bar_ends(plot, m, plot.marks)
                far = plot.at(ends, 0)[0] + 3 if level else plot.at(0, ends)[1]
                down = [not level] & (plot.at(0, m.y2)[1] < plot.at(0, m.y)[1])
                for text, u, v, end, hangs in zip(m.texts, x, y, far, down,
                                                  strict=True):  # fmt: skip
                    line = self.lines(self.number(text), font)[0]
                    w, tall = width(line, font), (UP + DOWN) * font.size
                    if self.lying and not level:
                        w, tall = tall, w
                    end += 0 if level else -2 - tall if hangs else 2
                    if level:
                        a = end - 6 - w if turned else end
                        for u in crossed:  # beyond a line that would cross it
                            if a - 1 < u < a + w + 1:
                                past = u - 2 - w if turned else u + 2
                                inside = plot.left <= past <= plot.left + plot.wide - w
                                a = past if inside else a
                        b = middle(v, font)
                    elif self.lying:
                        a, b = u + 0.36 * font.size, end
                    else:
                        a, b = u - w / 2, end + DOWN * font.size
                    turn = 0.0 if level else self.lying or 0.0
                    page.texts.append(
                        Text(float(a), float(b), line, font, "data_labels", turn, name)
                    )
                    if hangs:
                        plot.lows.append((u - w / 2, u + w / 2, end))
                    elif self.spec.horizontal:
                        plot.tops.append((v - tall / 2, v + tall / 2, float(a) + w))
                    elif not level:
                        plot.tops.append((u - w / 2, u + w / 2, end + tall))

    def _symbols_at_bars(self, plot: Plot) -> None:
        """Beyond the end of their bar and its number, and beyond each other."""
        scale, name = plot.y.scale, plot.panel.name
        tops, lows = [*plot.tops], [*plot.lows]
        reached: dict[tuple[float, int], float] = {}
        out = []
        for m in plot.marks:
            if m.shape != "points" or not m.at_bar or m.y2 is None:
                out.append(m)
                continue
            look = self.looks.look(m.part, m.group, name, key=m.key, own=m.own)
            size, places = float(look["markersize"]), []
            x, start = plot.at(m.x, m.y)
            ends = plot.at(m.x, np.clip(m.y2, scale.low, scale.high))[1]
            for u, a, b in zip(x, start, ends, strict=True):
                way = -1 if b < a else 1
                bar = round(float(u), 1), way
                numbers = lows if way < 0 else tops
                near = [way * v for c, d, v in numbers if c - 1 < u < d + 1]
                far = reached.get(bar, max([way * b, *near]))
                reached[bar] = far + size + 3
                places.append(way * (far + 3 + size / 2))
                (plot.lows if way < 0 else plot.tops).append(
                    (u - size / 2, u + size / 2, way * (far + 3 + size))
                )
            share = (np.array(places) - plot.bottom) / plot.high
            share = 1 - share if scale.reverse else share
            y = scale.low + share * (scale.high - scale.low)  # bars have no log axis
            out.append(replace(m, y=y, y2=None))
        plot.marks = tuple(out)
        below = plot.bottom - min((v[2] for v in plot.lows), default=math.inf)
        self.beneath[name] = max(
            self.beneath.get(name, 0.0), round(below + 0.5, 1), 0.0
        )

    def _numbers_within(self, page: Page, plot: Plot, m: Mark) -> None:
        """In the middle of the parts of a bar, where a part is large enough."""
        assert m.x2 is not None and m.y2 is not None and m.over is not None
        level, name = _lying(plot), plot.panel.name
        font, look = self._number_font(plot, m), self.looks.look(
            m.over[0], m.group, name, own=m.over[1])  # fmt: skip
        if look.get("alpha", 1) >= 0.5:
            font = readable(font, look["color"])
        (a, b), (c, d) = plot.at(m.x, m.y), plot.at(m.x2, m.y2)
        more = (4, 1) if level else (2, 3)
        for text, x, y, x2, y2 in zip(m.texts, a, b, c, d, strict=True):
            line = self.lines(self.number(text), font)[0]
            w, u, v = width(line, font), (x + x2) / 2, (y + y2) / 2
            if abs(x2 - x) < w + more[0] or abs(y2 - y) < font.size + more[1]:
                self.outside["small"] += x != x2 and y != y2
                continue
            if look.get("hatch"):  # no pattern behind the letters
                high, fill = 1.1 * font.size, {"color": look["color"]}
                page.boxes.append(Box(u - w / 2 - 1.5, v - high / 2, w + 3, high, fill,
                                      False, "data_labels"))  # fmt: skip
            page.texts.append(
                Text(float(u - w / 2), middle(float(v), font), line, font,
                     "data_labels", panel=name)
            )  # fmt: skip

    def _numbers_in_cells(self, page: Page) -> None:
        """All of them with letters of one size, or none and a note."""
        found = [(p, m) for p in page.plots for m in p.marks if m.at_bar == "cell"]
        if not self.shade or not found:
            return
        need, room, high = 0.0, math.inf, math.inf
        for plot, m in found:
            font = self.looks.font(m.part, "", plot.panel.name, own=m.own)
            wide = [width(self.number(t), font) / font.size for t in m.texts]
            need = max([need, *wide])
            room = min(room, plot.wide / (plot.x.scale.high - plot.x.scale.low))
            high = min(high, plot.high / (plot.y.scale.high - plot.y.scale.low))
        for plot, m in found:
            name, said = plot.panel.name, self.looks.words(m.part, "", plot.panel.name)
            font = self.looks.font(m.part, "", name, own=m.own)
            if need * font.size + 3 > room and "fontsize" not in said:
                font = replace(font, size=max((room - 3) / need, 0.75 * font.size))
            if need * font.size + 2.9 > room or 1.1 * font.size > high:
                text = "The cells are too small to show their numbers."
                self.note(text, by_size=True)
                return
            assert m.values is not None
            for x, y, v, text in zip(*plot.at(m.x, m.y), m.values, m.texts,
                                     strict=True):  # fmt: skip
                own = font
                if "color" not in said:
                    own = replace(font, color=letters_on(self.shade(float(v))))
                line = self.lines(self.number(text), font)[0]
                at = float(x) - width(line, font) / 2
                page.texts.append(Text(at, middle(float(y), font), line, own,
                                       "data_labels", panel=name))  # fmt: skip

    def _stats_in_plots(self, page: Page) -> None:
        """In plots that show nothing else, all of one size.

        The rows of the groups stand there if they have room.
        """
        found, shown = self.spec.results, self._results()
        plots = [p for p in page.plots if p.panel.stats]
        if not found or not shown or not plots:
            return
        names = [g for g in dict.fromkeys(g for _, g in found.texts)
                 if g == EVERYBODY or self.looks.visible("add_stats", g)]  # fmt: skip
        fixed = "fontsize" in self.looks.words("add_stats")
        sizes = [1.0] if fixed else [1.0, 0.875, 0.75]
        for some, size in product(dict.fromkeys([(*names,), (EVERYBODY,)]), sizes):
            blocks = [self._small_table(p.panel.name, some, shown, size) for p in plots]
            if any(b.wide > p.wide - 4 or b.high > p.high - 4
                   for p, b in zip(plots, blocks, strict=True)):  # fmt: skip
                continue
            for p, b in zip(plots, blocks, strict=True):
                x = p.left + (p.wide - b.wide) / 2
                self._put(page, b, x, p.bottom + (p.high + b.high) / 2)
            if len(some) < len(names):
                text = "The statistics of the groups have no room."
                self.note(f"{text} They are in .results.", by_size=True)
            return
        text = "The statistics have no room. They are in .results."
        self.note(text, by_size=True)

    def _small_table(
        self, panel: str, names: Sequence[str], shown: Sequence[str], size: float
    ) -> _Block:
        """With several groups a column for each statistic, else a row."""
        found, out = self.spec.results, _Block()
        assert found is not None
        said = self.looks.words("add_stats").get("heads") or {}
        font = self.looks.font("add_stats")
        font = replace(font, size=size * font.size)
        bold = replace(font, bold=True)
        heads = [self.lines(said.get(s, found.heads[s]), bold)[0] for s in shown]
        texts = [[self.lines(self.number(found.texts.get((panel, g), {}).get(s, "")),
                             font) for s in shown] for g in names]  # fmt: skip
        if len(names) == 1:
            lead = max(width(h, bold) for h in heads) + 0.75 * font.size
            for head, text in zip(heads, texts[0], strict=True):
                y = out.high + font.line / 2
                out.text(0, y, head, bold, "add_stats")
                for line in text:
                    out.text(lead, y, line, font, "add_stats")
                out.high += font.line
            return out
        color = {e.group: self.looks.look(e.part, e.group, own=e.own)["color"]
                 for e in self.spec.entries if e.group}  # fmt: skip
        own = [self.lines(g, font)[0] for g in names]
        x = max(width(v, font) for v in own)
        for i, (g, name) in enumerate(zip(names, own, strict=True)):
            ink = replace(font, color=color.get(g, font.color))
            out.text(0, font.line * (i + 1.5), name, ink, "add_stats")
        for j, head in enumerate(heads):
            column = [line for row in texts for line in row[j]]
            wide = max(width(head, bold), *(width(v, font) for v in column))
            x += 0.9 * font.size + wide
            out.text(x - wide / 2, font.line / 2, head, bold, "add_stats", "center")
            for i, row in enumerate(texts):
                for line in row[j]:
                    at = x - width(line, font)
                    out.text(at, font.line * (i + 1.5), line, font, "add_stats")
        out.high = font.line * (len(names) + 1)
        return out

    def _tell_small(self) -> None:
        many, ends = self.outside.pop("small", 0), " too small to be labeled."
        self.notes = [n for n in self.notes if not n.endswith(ends)]
        if many:
            what = "1 segment is" if many == 1 else f"{many} segments are"
            self.note(f"{what}{ends}", by_size=True)

    def _brackets(self, page: Page, plot: Plot) -> None:
        """Beyond everything that stands between their ends, and beyond each other.

        They stand above upright boxes and bars, and at the right of horizontal ones.
        ``u`` goes along the axis of the groups, and ``v`` away from it.
        """
        name, level = plot.panel.name, self.spec.horizontal
        shown = []
        seen = functools.partial(self.looks.visible, panel=name)
        (low, size), (floor, far) = (
            (plot.left, plot.wide), (plot.bottom, plot.high)
        )[:: -1 if level else 1]  # fmt: skip
        roof = floor + far  # nothing is drawn beyond the axis

        def along(places: Any) -> Any:
            return plot.at(0, places)[1] if level else plot.at(places, 0)[0]

        def put(u: float, v: float, u2: float, v2: float, look: Any) -> None:
            ends = (v, u, v2, u2) if level else (u, v, u2, v2)
            page.strokes.append(Stroke(*ends, look, part="brackets"))

        for b in self.spec.brackets:
            if b.panel == name and seen("brackets", key=b.key):
                u, u2 = sorted(
                    float(along(place + plot.shrunk * beside))
                    for place, beside in b.ends
                )
                # Values beside the middle of a box belong to it too.
                (place, beside), half = b.ends[0], plot.panel.widest[0] / 2
                sides = [place + plot.shrunk * (beside + k) for k in (-half, half)]
                first, last = along(np.array(sides))
                shown.append((u, u2, abs(float(last - first)) / 2, b))
        if level and not shown:
            return
        marks = [corners_of(plot, m, level) for m in plot.marks]
        written = self._corners_of_texts(plot, level)
        made = []
        for u, u2, half, b in sorted(shown, key=lambda v: v[1] - v[0]):
            look = self.looks.look("brackets", panel=name, key=b.key)
            font = self.looks.font("data_labels", panel=name, key=b.key)
            told = seen("data_labels", key=b.key)
            room = 0.3 * self.wide if level else plot.wide
            lines = self.lines(self.number(b.text), font, room) if told else []
            w = max((width(v, font) for v in lines), default=0.0)
            deep = font.line * len(lines)
            span, away = (deep, w + 1.5) if level else (w, deep)
            # The text stays within the plot, so it can stand beside the middle.
            middle_ = max(min((u + u2) / 2, low + size - span / 2), low + 2 + span / 2)
            a, c = min(u, middle_ - span / 2) - 3, max(u2, middle_ + span / 2) + 3
            v = floor
            for start, end, top in (one for m in marks for one in m):
                if start < max(c, u2 + half) and end > min(a, u - half):
                    v = max(v, min(top, roof))
            for start, end, top in (*plot.tops, *written):
                if start < c and end > a:
                    v = max(v, top)
            made.append(
                (
                    _Room(a, c, 1.5 + away, v, b.ends[0][0], (u, u2)),
                    (u, u2, middle_, span, away, deep),
                    lines,
                    font,
                    look,
                )
            )
        needed = [one[0] for one in made]
        across = "x" if level else "y"
        lines_ = sorted(
            floor + min(max(self._ref_at(r, plot)[0], 0.0), 1.0) * far
            for r in self.spec.refs
            if r.axis == across and len(r.at) == 1 and _ref_in(r, plot.panel)
            and self._ref_shown(r, plot)
        )  # fmt: skip
        heights = _bracket_heights(needed, lines_)
        self.levels[name] = _levels(needed, heights)
        for (_, sizes, lines, font, look), v in zip(made, heights, strict=True):
            u, u2, middle_, span, away, deep = sizes
            put(u, v - 3, u, v, look)
            put(u, v, u2, v, look)
            put(u2, v, u2, v - 3, look)
            top = v + 1.5 + away
            if lines and v < roof:  # no line of the grid through the text
                box = middle_ - span / 2 - 1.5, v + 1, span + 3, away
                x, y, wide, high = (box[1], box[0], box[3], box[2]) if level else box
                page.boxes.append(Box(x, y, wide, high, {"color": "white"}, False))
            for i, line in enumerate(lines):
                x, y = middle_ - width(line, font) / 2, top - font.line * (i + 0.5)
                if level:
                    x, y = v + 3, middle_ + deep / 2 - font.line * (i + 0.5)
                page.texts.append(Text(x, middle(y, font), line, font, "data_labels",
                                       panel=name))  # fmt: skip
        tops = [v + one[0].high for one, v in zip(made, heights, strict=True)]
        over = max((*tops, *(top for _, _, top in plot.tops)), default=0.0) - roof
        rooms = self.aside if level else self.above
        rooms[name] = max(rooms.get(name, 0.0), round(over + 0.5, 1), 0.0)

    def _corners_of_texts(
        self, plot: Plot, level: bool
    ) -> list[tuple[float, float, float]]:
        """The same as `corners_of()` for the texts that stand at a value."""
        out = []
        for m in plot.marks:
            if m.shape != "text" or m.at_bar or m.loc or m.lead or m.free:
                continue
            font, inset = self._text_font(plot, m), INSET * m.border
            for x, y, text in zip(*plot.at(m.x, m.y), m.texts, strict=True):
                lines = self.lines(self.number(text), font)
                if not lines or not np.isfinite([x, y]).all():
                    continue
                wide = max(width(v, font) for v in lines)
                go = {"left": 0.0, "center": wide / 2, "right": wide}[m.align]
                x = min(max(x + m.away[0] - go, PAD), self.wide - PAD - wide) - inset
                half = font.line * len(lines) / 2 + inset
                y += m.away[1]
                box = (x, x + wide + 2 * inset, y + half)
                out.append((y - half, y + half, box[1]) if level else box)
        return out

    def _fewer_brackets(self, levels: int) -> str:
        """More than six levels: the shorter way, in the words of this figure."""
        spec = self.spec
        which, ends = "y" if spec.horizontal else "x", [b.ends for b in spec.brackets]
        axis = getattr(spec.panels[0], which)
        groups = [*spec.beside] or [*axis.names]
        ways = []
        if not {*ends[0]}.intersection(*ends[1:]):
            to = f'.add_comparison(..., reference="{groups[0]}")'
            ways.append(f"compare with one group, {to}")
        last, known = max(place for (place, _), _ in ends), [*axis.names]
        names = {v: k for k, v in axis.places.items()} or dict(enumerate(known))
        if spec.beside and last in names and len({a[0] for a, _ in ends}) > 1:
            ways.append(f'show one place, .add_bracket({which}="{names[last]}")')
        fewer = f" For fewer, {', or '.join(ways)}." if ways else ""
        return f"The brackets stand on {levels} levels.{fewer}"

    # ---- lines and ranges at a value

    def _ref_texts(self, plot: Plot, which: str) -> list[tuple[Ref, list[Line]]]:
        font = self.looks.font("data_labels")
        room = plot.wide / 2 if which == "x" and plot.wide else 0.3 * self.wide
        return [
            (r, self.lines(self.number(r.label), font, room))
            for r in self.spec.refs
            if r.axis == which and r.label and _ref_in(r, plot.panel)
            and self._ref_shown(r, plot)
            and not (self.spec.stacked and which == "x" and r.panel is None
                     and plot.row)  # a line through all panels has its text on top
        ]  # fmt: skip

    def _ref_shown(self, ref: Ref, plot: Plot) -> bool:
        part = "shading" if len(ref.at) > 1 else ref.part
        axis = getattr(plot, ref.axis).axis
        if axis.names and any(isinstance(v, int | float) and v >= len(axis.names)
                              for v in ref.at):  # fmt: skip
            return False  # a number has no place among names
        if ref.log and not getattr(plot, ref.axis).scale.log:
            return False
        return self.looks.visible(
            part, panel=plot.panel.name, key=ref.key
        ) and not self._ref_beyond(ref, plot)

    def _ref_beyond(self, ref: Ref, plot: Plot) -> bool:
        """Does it lie outside the plot, because the axis has limits?"""
        at = self._ref_at(ref, plot)
        return min(at) > 1 + 1e-9 or max(at) < -1e-9

    def _ref_at(self, ref: Ref, plot: Plot) -> list[float]:
        """Its places in the plot, 0 to 1. On a log axis, 0 lies infinitely far down."""
        side: Side = getattr(plot, ref.axis)
        places = [self.place(ref.axis, side.axis, v) for v in ref.at]
        rows = ref.axis == "y" and plot.panel.rows > 0
        names = all(text_of(v) in side.axis.names for v in ref.at)
        if len(places) > 1 and (names or rows):  # all that stands there
            places = [min(places) - 0.5, max(places) + 0.5]
        if rows:
            places = [float(self._row_place(plot, v)) for v in places]
        at = side.scale(places)
        return [*np.where(np.isnan(at), np.inf if side.scale.reverse else -np.inf, at)]

    def _ref_room(self, plot: Plot) -> float:
        font = self.looks.font("data_labels")
        found = [v for _, lines in self._ref_texts(plot, "y") for v in lines]
        return max((width(v, font) for v in found), default=-5.0) + 5

    def _refs(self, page: Page, plot: Plot) -> None:
        left, bottom, name = plot.left, plot.bottom, plot.panel.name
        right, top = left + plot.wide, bottom + plot.high
        shaded = [m for m in plot.marks if m.part == "shading"]
        plot.marks = tuple(m for m in plot.marks if m.part != "shading")
        for m in shaded:  # behind the grid, as all that is shaded
            look = self.looks.look("shading", m.group, name, key=m.key, own=m.own)
            assert m.x2 is not None and m.y2 is not None
            (a, b), (c, d) = plot.at(m.x, m.y), plot.at(m.x2, m.y2)
            a, c = np.clip([a, c], left, right)
            b, d = np.clip([b, d], bottom, top)
            for x, y, x2, y2 in zip(a, b, c, d, strict=True):
                if x2 > x and y2 > y:
                    page.boxes.append(Box(x, y, x2 - x, y2 - y, look, part="shading"))
        for ref in self.spec.refs:
            if not _ref_in(ref, plot.panel) or not self._ref_shown(ref, plot):
                continue
            at = [min(max(float(v), 0.0), 1.0) for v in self._ref_at(ref, plot)]
            if len(at) > 1:
                look = self.looks.look("shading", panel=name, key=ref.key)
                a, b = sorted(at)
                page.boxes.append(
                    Box(
                        left + a * plot.wide,
                        bottom,
                        (b - a) * plot.wide,
                        plot.high,
                        look,
                        part="shading",
                    )
                    if ref.axis == "x"
                    else Box(
                        left,
                        bottom + a * plot.high,
                        plot.wide,
                        (b - a) * plot.high,
                        look,
                        part="shading",
                    )
                )
                continue
            look = self.looks.look(ref.part, panel=name, key=ref.key, own=ref.own)
            v = at[0]
            behind = not (plot.x.axis.flat or plot.y.axis.flat)  # bars would cover it
            if ref.axis == "x":
                x = left + v * plot.wide
                ends = x, bottom, x, top
            else:
                y = bottom + v * plot.high
                ends = left, y, right, y
            page.strokes.append(Stroke(*ends, look, behind, ref.part))
        font = self.looks.font("data_labels")
        for which in "xy":
            found = self._ref_texts(plot, which)
            size = plot.wide if which == "x" else plot.high
            wants = [
                float(np.mean(np.clip(self._ref_at(r, plot), 0, 1))) * size
                for r, _ in found
            ]
            needs = [
                max(width(v, font) for v in lines) + 6
                if which == "x"
                else font.line * len(lines)
                for _, lines in found
            ]
            low, high = 0.0, size + (0 if which == "y" else 8)
            if (more := sum(needs) - high) > 0:
                raise TooSmall(
                    "the texts of the reference lines have no room",
                    *((more, 0.0) if which == "x" else (0.0, more)),
                )
            for (ref, lines), at_ in zip(
                found, within(wants, needs, low, high), strict=True
            ):
                for i, line in enumerate(lines):
                    w = width(line, font)
                    if which == "x":
                        x = left + at_ - w / 2
                        y = top + 2 + self.above.get(name, 0.0) + self._top(plot)
                        y += font.line * (len(lines) - i - 0.5)
                    else:
                        x = right + self._reach(plot) + self._column_rooms(plot)[1] + 5
                        y = bottom + at_ + font.line * ((len(lines) - 1) / 2 - i)
                    page.texts.append(
                        Text(x, middle(y, font), line, font, ref.part, panel=name)
                    )

    def _data_texts(self, page: Page) -> None:
        """Texts that stand at the data."""
        for plot in page.plots:
            lost, led = 0, []
            for m in plot.marks:
                if m.shape != "text" or m.at_bar or m.loc:
                    continue
                if m.lead:
                    led.append(m)
                    continue
                font = self._text_font(plot, m)
                if m.free:
                    lost += self._free_texts(page, plot, m, font)
                    continue
                if len(m.x) and np.isinf([*m.x, *m.y]).all():
                    self._corner_text(page, plot, m, font)
                    continue
                if m.border or m.arrow_to:
                    self._own_text(page, plot, m, font)
                    continue
                for x, y, text in zip(*plot.at(m.x, m.y), m.texts, strict=True):
                    if not (
                        plot.left - 1 <= x <= plot.left + plot.wide + 1
                        and plot.bottom - 1 <= y <= plot.bottom + plot.high + 1
                    ):  # beyond the axis, as its point
                        continue
                    lines = self.lines(self.number(text), font)
                    y += m.away[1] + font.line * (len(lines) - 1) / 2
                    for line in lines:
                        w = width(line, font)
                        go = {"left": 0.0, "center": w / 2, "right": w}[m.align]
                        at = min(max(x + m.away[0] - go, PAD), self.wide - PAD - w)
                        page.texts.append(
                            Text(float(at), middle(float(y), font), line, font,
                                 "data_labels", panel=plot.panel.name)
                        )  # fmt: skip
                        y -= font.line
            lost += self._led_texts(page, plot, led)
            head = f"{plot.panel.name}: " if plot.panel.name else ""
            what = " not shown for lack of space."
            self.notes = [
                n for n in self.notes if not (n.startswith(head) and n.endswith(what))
            ]
            if lost:
                self.note(f"{head}{lost} text{'s' * (lost > 1)}{what}", by_size=True)

    def _text_font(self, plot: Plot, m: Mark) -> Font:
        font = self.looks.font(
            "data_labels", m.group, plot.panel.name, key=m.key, own=m.own
        )
        if "color" in m.own and not self.looks.words("data_labels").get("color"):
            font = replace(font, color=m.own["color"])
        return font

    def _own_text(self, page: Page, plot: Plot, m: Mark, font: Font) -> None:
        """What ``add_text()`` wrote, with a border, in a corner, or with an arrow."""
        block, inset = _Block(border=m.border), INSET * m.border
        room = plot.wide - 2 * EDGE - 2 * inset if m.loc else None
        lines = self.lines(self.number(m.texts[0]), font, room)
        if m.texts[0] and not lines:  # .replace_text() removed it
            return
        wide = max((width(v, font) for v in lines), default=0.0)
        go = {"left": 0.0, "center": wide / 2, "right": wide}[m.align]
        for line in lines:
            y = block.high + font.line / 2
            block.text(go, y, line, font, "data_labels", m.align)
            block.high += font.line
        block.wide += 2 * inset
        block.high += 2 * inset
        if m.loc:
            x, top = self._place_inside(page, plot, block, {"loc": m.loc}, "add_text")
        else:
            if not plot.holds(m.x, m.y).all():
                return
            x, y = (float(v[0]) for v in plot.at(m.x, m.y))
            x = min(max(x - go, PAD + inset), self.wide - PAD - inset - wide) - inset
            top = y + block.high / 2
            if m.border:
                self._on_ground(page, plot, block, x, top, "add_text")
            else:
                self._put(page, block, x, top)
        if m.arrow_to and self._has_arrow(plot, m):
            air = 0.0 if m.border or not lines else 2.0
            low, high = [x, top - block.high], [x + block.wide, top]
            box = np.array([np.subtract(low, air), np.add(high, air)])
            self._arrow_from(page, plot, m, box)

    def _has_arrow(self, plot: Plot, m: Mark) -> bool:
        return self.looks.visible("arrows", panel=plot.panel.name, key=m.key)

    def _arrow_from(self, page: Page, plot: Plot, m: Mark, box: Floats) -> None:
        """From the edge of this box to just before its point."""
        assert m.arrow_to is not None
        x, y = m.arrow_to
        if not plot.holds(x, y):
            return
        point = np.array([float(v) for v in plot.at(x, self._row_place(plot, y))])
        start = box.mean(axis=0)
        way = point - start
        with np.errstate(divide="ignore", invalid="ignore"):
            out = float(np.nanmin(np.append((box[1] - start) / abs(way), 1.0)))
        far = float(np.hypot(*way))
        start, end = start + out * way, point - 4.0 * way / max(far, 1e-9)
        if far * (1 - out) < 4.0 + HEAD:
            self.warnings.append(
                f"add_text(): {m.texts[0]!r} has no room for its arrow, because it "
                "stands at the point. Move the text."
            )
            return
        x_, y_ = np.array([start, end]).T
        arrow = Mark("arrows", "line", x_, y_, key=m.key, caps=HEAD)
        page.marks.append(arrow)

    def _corner_text(self, page: Page, plot: Plot, m: Mark, font: Font) -> None:
        """At a corner of the plot, whatever its axes: ``inf`` is their high end."""
        right = (m.x[0] > 0) != plot.x.scale.reverse
        top = (m.y[0] > 0) != plot.y.scale.reverse
        half = plot.wide / 2 - 6  # the other half is for the other corner
        lines = self.lines(self.number(m.texts[0]), font, half)
        y = plot.bottom + (plot.high - 8 if top else 8 + font.line * (len(lines) - 1))
        texts = [
            Text(plot.left + (plot.wide - 4 - width(line, font) if right else 4),
                 middle(float(y - i * font.line), font), line, font, "data_labels",
                 panel=plot.panel.name)
            for i, line in enumerate(lines)
        ]  # fmt: skip
        for text in texts:  # a line that runs through a text has a gap there
            (a, b), (c, d) = text.corners.min(axis=0), text.corners.max(axis=0)
            page.boxes += [
                Box(s.x - 2, b, 4, d - b, {"color": "white"}, behind=False)
                for s in page.strokes if s.part == "reflines" and s.x == s.x2
                and a < s.x < c and min(s.y, s.y2) < d and max(s.y, s.y2) > b
            ]  # fmt: skip
        page.texts += texts

    def _free_texts(self, page: Page, plot: Plot, m: Mark, font: Font) -> int:
        """Each text above, below or beside its point, where nothing else stands.

        Gives how many have no room.

        The name of a group may lie on the gray lines of the others, if it must.
        """
        none, shapes = np.zeros((0, 2)), ("line", "segments", "arrows")
        refs = [
            np.linspace((s.x, s.y), (s.x2, s.y2), 200)
            for s in page.strokes if s.part in ("reflines", "lines", "data_labels")
        ]  # fmt: skip

        def ink(marks: Sequence[Mark]) -> tuple[tuple[Any, float], ...]:
            lines = [path_of(plot, o) for o in marks if o.shape in shapes]
            points = [path_of(plot, o) for o in marks if o.shape == "points"]
            return (np.concatenate([none, *lines, *refs]), 1.0), (
                np.concatenate([none, *points]), 3.5)  # fmt: skip

        tries = [ink(plot.marks)]
        grounds = self._grounds(plot) if m.lane else []
        if m.lane:  # not across the end of a dark bar, where no color can be read
            ends = [np.linspace((x, b), (x, d), 9) for a, b, c, d, dark in grounds
                    if dark for x in (a, c)]  # fmt: skip
            tries[0] = (*tries[0], (np.concatenate([none, *ends]), 1.0))
        elif m.group:
            tries.append(ink([o for o in plot.marks if o.group]))
        taken = [t.corners for t in page.texts]
        tall, gap, lost = (UP + DOWN) * font.size, 5.5, 0
        for x, y, text in zip(*plot.at(m.x, m.y), m.texts, strict=True):
            across, up = x - plot.left, y - plot.bottom
            if not (text and 0 <= across <= plot.wide and 0 <= up <= plot.high):
                continue
            line = self.lines(self.number(text), font)[0]
            w = width(line, font)
            around = (
                (x - w / 2, y + gap), (x - w / 2, y - gap - tall),
                (x + gap, y + 1), (x - gap - w, y + 1),
                (x + gap, y - tall / 2), (x - gap - w, y - tall / 2),
                (x + gap, y - tall - 1), (x - gap - w, y - tall - 1),
            )[slice(4, 6) if m.lane else slice(None)]  # fmt: skip
            for things, (a, b) in product(tries, around):
                box = np.array([[a, b], [a + w, b + tall]])
                edge = np.array([[plot.left, plot.bottom], [0, 0]])
                edge[1] = edge[0] + [plot.wide, plot.high]
                off = -2 if m.lead else 1  # a name in a cloud keeps off the axes
                if (box[0] < edge[0] - off).any() or (box[1] > edge[1] + off).any():
                    continue
                if any(((at > box[0] - far) & (at < box[1] + far)).all(axis=1).any()
                       for at, far in things):  # fmt: skip
                    continue
                apart = np.array([0.35 * font.size, 0.0])
                wider = rectangle(np.array([box[0] - apart, box[1] + apart]))
                if any(meets(wider, other) for other in taken):
                    continue
                on = [dark for u, v, u2, v2, dark in grounds
                      if u < a + w / 2 < u2 and v < b + tall / 2 < v2]  # fmt: skip
                own = replace(font, color="white") if on and on[-1] else font
                new = Text(float(a), float(b + DOWN * font.size), line, own,
                           "data_labels", panel=plot.panel.name)  # fmt: skip
                page.texts.append(new)
                taken.append(new.corners)
                break
            else:
                if not (m.lead and any(
                    self._led_text(page, plot, (x, y), text, font, tries[0], over)
                    for over in (False, True)[: 1 + m.must]
                )):  # fmt: skip
                    lost += 1
        return lost

    def _led_texts(self, page: Page, plot: Plot, marks: Sequence[Mark]) -> int:
        """The texts of a cloud of points. Gives how many have no room.

        One without room has the first choice in the next try, and the try that loses
        the fewest stays.
        """
        texts, strokes = len(page.texts), len(page.strokes)
        best: tuple[int, list[Text], list[Stroke]] | None = None
        order = [*marks]
        for _ in range(TRIES):
            lost = []
            for m in order:
                font = self.looks.font("data_labels", m.group, plot.panel.name,
                                       key=m.key, own=m.own)  # fmt: skip
                if self._free_texts(page, plot, m, font):
                    lost.append(m)
            if best is None or len(lost) < best[0]:
                best = len(lost), page.texts[texts:], page.strokes[strokes:]
            del page.texts[texts:], page.strokes[strokes:]
            if not lost or len(lost) > 12:  # so many need room, not another order
                break
            order.sort(key=lambda m: all(m is not v for v in lost))
        assert best is not None
        page.texts += best[1]
        page.strokes += best[2]
        return best[0]

    def _led_text(
        self, page: Page, plot: Plot, at: tuple[float, float], text: str, font: Font,
        things: Sequence[tuple[Floats, float]], over: bool,
    ) -> bool:  # fmt: skip
        """Farther from its point, with a line to it, ``over`` others or not.

        Is there room?
        """
        point, tall = np.array(at), (UP + DOWN) * font.size
        whole = self.number(text)
        ways = [self.lines(whole, font),
                self.lines(whole, font, min(105.0, 0.42 * plot.wide))]  # fmt: skip
        frame = np.array([(0, 0), (plot.wide, plot.high)])
        frame += np.array([plot.left, plot.bottom])
        others = np.concatenate([p for p, far in things if far > 1])
        others = others[(np.hypot(*(others - point).T) > 0.5) & (not over)]
        corners = [t.corners for t in page.texts]
        corners += [rectangle(np.array([(a, b), (c, d)]))
                    for a, b, c, d, _ in self._grounds(plot)
                    if not (a < at[0] < c and b < at[1] < d)]  # fmt: skip
        taken = [(c, c.min(axis=0), c.max(axis=0)) for c in corners]
        leads = [np.linspace((s.x, s.y), (s.x2, s.y2), 60)
                 for s in page.strokes if s.part == "data_labels"]  # fmt: skip
        ink = [*things, *((v, 1.5) for v in leads)]
        spots = np.concatenate([p for p, _ in ink])
        far = np.concatenate([np.full((len(p), 1), v) for p, v in ink])
        halves = [
            np.array(
                [
                    max(width(v, font) for v in lines),
                    font.line * (len(lines) - 1) + tall,
                ]
            )
            / 2
            for lines in ways
        ]
        turns = [2 * math.pi * k / 16 for k in range(16)]
        for away, i, turn in product(
            (3, 9, 16, 24, 34, 46, 60, 80, 105), (0, 1), turns
        ):
            lines, half = ways[i], halves[i]
            middle_ = point + (half + 3.5 + away) * (math.cos(turn), math.sin(turn))
            box = np.array([middle_ - half, middle_ + half])
            if (box[0] < frame[0] + 1).any() or (box[1] > frame[1] - 1).any():
                continue
            if ((spots > box[0] - far) & (spots < box[1] + far)).all(axis=1).any():
                continue
            end = np.clip(point, box[0], box[1])
            way = (end - point) / max(float(np.hypot(*(end - point))), 1e-9)
            line = np.linspace(point + 4 * way, end - way, 40)
            if (np.hypot(*(others[:, None] - line).transpose(2, 0, 1)) < 4).any():
                continue
            wider = rectangle(box + np.array([(-2.5, -1), (2.5, 1)]))
            a, b = np.minimum(wider[0], point), np.maximum(wider[2], point)
            near = [t for t, low, high in taken if (low < b).all() and (high > a).all()]
            if any(meets(wider, t) or meets(line[[0, 0, -1, -1]], t) for t in near):
                continue
            y = box[1, 1] - UP * font.size
            for one in lines:
                x = middle_[0] - width(one, font) / 2
                page.texts.append(Text(float(x), float(y), one, font, "data_labels",
                                       panel=plot.panel.name))  # fmt: skip
                y -= font.line
            if away > 5:
                look = {"color": SOFT, "linewidth": 0.6, "linestyle": "solid"}
                a, b = line[0], line[-1]
                page.strokes.append(
                    Stroke(float(a[0]), float(a[1]), float(b[0]), float(b[1]), look,
                           part="data_labels")
                )  # fmt: skip
            return True
        return False

    def _grounds(self, plot: Plot) -> list[tuple[float, float, float, float, bool]]:
        """The bars on the page, from the lowest layer up, and which are dark."""
        out = []
        for m in plot.marks:
            if m.shape != "bars" or m.x2 is None or m.y2 is None:
                continue
            look = self.looks.look(m.part, m.group, plot.panel.name, own=m.own)
            letters = readable(Font(), look["color"])
            dark = letters != Font() and look.get("alpha", 1) >= 0.5
            both = (*plot.at(m.x, m.y), *plot.at(m.x2, m.y2))
            for a, b, c, d in zip(*both, strict=True):
                out.append((min(a, c), min(b, d), max(a, c), max(b, d), dark))
        return out

    # ---- the legend

    def _legend(self, plots: Sequence[Plot], room: float) -> tuple[_Block | None, str]:
        """The names of the groups, and the results that stand beside them.

        A legend in the plot is kept in ``inner``. Here comes what needs own room.
        """
        self.inner = None
        if self.shade:
            return self._color_bar(self.shade, plots, room)
        said = self.looks.words("legend")
        results = self._results()
        shown = self.looks.visible("legend")
        # If names at the lines do not fit there, `arrange` asks again with a legend.
        loc = said.get("loc") or "bottom"
        if self.spec.sheet is not None and loc not in (*SIDES, "lines"):
            loc = "bottom"  # a corner that a theme names is one of axes
        at_results = self.looks.words("add_stats").get("loc")
        if at_results or any(p.panel.stats for p in plots):  # they stand in a plot
            results = ()
        entries = self._entries()
        if said.get("shared"):  # one legend for several figures names the groups
            entries = [e for e in entries if e.part == "censored"]
        self.censored_key = None
        if self.corner and shown:
            for e in [e for e in entries if e.part == "censored"]:
                self.censored_key = e
                entries.remove(e)
        elif shown and self.looks.words("censored").get("border") and any(
            e.part == "censored" for e in entries
        ):  # fmt: skip
            self.warnings.append(
                'censored(): beside 0, 0 is no room, so "Censored" stands in the '
                "legend, without a border of its own."
            )
        self.lines_named = shown and loc == "lines"
        if self.lines_named and said.get("title") and not results:
            self.warnings.append(
                "legend(): names at the lines have no title. Choose another place: "
                'legend("upper right", title="Treatment").'
            )
        if self.lines_named and said.get("ncols"):
            self.warnings.append(
                "legend(): names at the lines have no columns. Choose another place: "
                'legend("bottom", ncols=2).'
            )
        if self.lines_named and said.get("border"):
            self.warnings.append(
                "legend(): names at the lines have no border. Choose another place: "
                'legend("upper right", border=True).'
            )
        if self.lines_named:
            if self._can_name_lines(plots):
                shown = False
            else:
                self.lines_named, loc = False, "bottom"
        names = {e.group for e in self.spec.entries if e.part != "censored"}
        if self.lines_named:  # the names stand there, but not what a mark means
            entries = [e for e in entries if not e.group or e.part == "marks"]
            shown = True
        shown = shown and bool(entries)
        if not shown and not results:
            return None, ""
        alone = len(names) < 2 and len(entries) < 2
        if any(e.label and (e.said or not e.group) for e in entries):
            alone = False  # what a symbol or a shaded range means
        if alone and not results and "loc" not in said:
            return None, ""
        if not shown and self.looks.words("legend").get("visible") is False:
            entries = []
        side = loc if loc in SIDES else "inside" if shown else "bottom"
        if side == "inside":  # the names there, the results below the plot
            inner = self._legend_block(
                entries, (), plots, room, {"ncols": 1, **said}, True
            )
            if not self.lines_named:
                self.inner = inner
                if not results:
                    return None, ""
                entries, shown = [], False
            side = "bottom"
        if not shown:  # the results stand alone
            said = {**said, "border": False}
        wish = said
        if side in ("left", "right"):
            room, said = 0.4 * self.wide, {"ncols": 1, **said}
        block = None
        try:
            block = self._legend_block(entries, results, plots, room, said, shown)
        except TooSmall:
            if side not in ("left", "right"):
                raise
        if block is None or (side in ("left", "right") and (
            self.wide - 2 * PAD - block.wide - 12 < 0.45 * self.wide
        )):  # fmt: skip
            side = "bottom"
            self.warnings.append(
                "legend(): beside the plot is too little room, so the legend stands "
                "below it."
            )
            block = self._legend_block(
                entries, results, plots, self.wide - 2 * PAD, wish, shown
            )
        self.legend_side = side
        return block, side

    def _color_bar(
        self, shade: Shade, plots: Sequence[Plot], room: float
    ) -> tuple[_Block | None, str]:
        """A strip with the colors, its ticks and what they are, instead of a legend."""
        if not self.looks.visible("colorbar"):
            return None, ""
        side = self.looks.words("colorbar").get("loc", "bottom")
        upright = side in ("left", "right")
        font = self.looks.font("colorbar")
        texts = [self.lines(self.number(t), font)[0] for t in shade.texts]
        sizes = [width(t, font) for t in texts]
        thick, tick = 8.0, 2.5
        edge = {"color": "none", "edgecolor": INK, "linewidth": 0.5}
        share = [(v - shade.low) / (shade.high - shade.low) for v in shade.ticks]
        head = self.lines(shade.label, font, 0.22 * self.wide if upright else room)
        out = _Block(high=font.line * len(head) + 2.0 * bool(head))
        start = out.high
        # Each step goes on to the end below the next ones, so that no gap is seen.
        steps = np.linspace(0, 1, 65)[:-1]
        colors = [shade(shade.low + (s + 1 / 128) * (shade.high - shade.low))
                  for s in steps]  # fmt: skip
        if upright:
            space = min(self.heights.get(p.row, 110.0) for p in plots) - out.high
            long, half = min(max(space, 60.0), 130.0), font.size / 2
            long = max(long, 1.25 * font.size * len(texts))
            for s, color in zip(steps, colors, strict=True):
                out.boxes.append((0, start + half, thick, (1 - s) * long,
                                  {"color": color}))  # fmt: skip
            out.boxes.append((0, start + half, thick, long, edge))
            for v, text in zip(share, texts, strict=True):
                y = start + half + (1 - v) * long
                out.boxes.append((thick, y - 0.25, tick, 0.5, {"color": INK}))
                out.text(thick + tick + 2, y, text, font, "colorbar")
            out.wide = max([out.wide, thick + tick + 2 + max(sizes, default=0.0)])
            out.high += long + 2 * half
        else:
            before, after = sizes[0] / 2, sizes[-1] / 2
            need = sum(sizes) + APART * len(sizes)
            long = max(160.0, need / 0.8)
            long = min(long, room - before - after)
            at = [before + v * long for v in share]
            gaps = zip(at, at[1:], sizes, sizes[1:], strict=False)
            if any(b - a < (s + t) / 2 + 2 for a, b, s, t in gaps):
                raise TooSmall("the numbers of the color bar have no room",
                               more_width=need)  # fmt: skip
            for s, color in zip(steps, colors, strict=True):
                out.boxes.append((before + s * long, start, (1 - s) * long, thick,
                                  {"color": color}))  # fmt: skip
            out.boxes.append((before, start, long, thick, edge))
            for x, text in zip(at, texts, strict=True):
                out.boxes.append((x - 0.25, start + thick, 0.5, tick, {"color": INK}))
                y = start + thick + tick + 1 + font.line / 2
                out.text(x, y, text, font, "colorbar", "center")
            out.wide = max([out.wide, before + long + after,
                            *(width(v, font) for v in head)])  # fmt: skip
            out.high += thick + tick + 1 + font.line
        for i, line in enumerate(head):
            x, align = (0.0, "left") if upright else (out.wide / 2, "center")
            out.text(x, font.line * (i + 0.5), line, font, "colorbar", align)
        self.legend_side = side
        return out, side

    def _entries(self) -> list[Entry]:
        """What the legend names. A sample shows only what is seen of its group."""
        out: list[Entry] = []
        named = [e for e in self.spec.entries if e.part != "censored"]
        alone = {e.group for e in named} - {""} == {EVERYBODY}  # it says nothing
        for e in self.spec.entries:
            if alone and e.group:
                continue
            if e.part == "censored" and (signs := self._censor_signs()):
                if len(signs) > 1:  # no common key: a note explains them
                    continue
                e = replace(e, own={**e.own, "marker": signs.pop()})
            line = self.looks.visible(e.part, e.group, key=e.key)
            sign = e.sign and self.looks.visible(e.sign, e.group, key=e.sign_key)
            if line:
                out.append(e if sign else replace(e, sign="", sign_key=""))
            elif sign:
                out.append(
                    replace(e, part=e.sign, key=e.sign_key, sign="", sign_key="")
                )
        return out

    def _censor_signs(self) -> set[str]:
        """The symbols of the censored subjects, of all groups that are shown."""
        return {
            self.looks.look("censored", g, own={"marker": "P"})["marker"]
            for g in self.spec.groups if self.looks.visible("censored", g)
        }  # fmt: skip

    def _results(self) -> tuple[str, ...]:
        found = self.spec.results
        return () if found is None else found.printed(self.looks)

    def _legend_block(
        self, entries: Sequence[Entry], results: Sequence[str],
        plots: Sequence[Plot], room: float, said: Mapping[str, Any], keys: bool,
    ) -> _Block:  # fmt: skip
        out = _Block(border=bool(said.get("border")))
        if out.border:
            room -= 2 * INSET
        font = self.looks.font("legend")
        title = said.get("title", self.spec.legend_title)
        if "title" in said and entries:  # the first names are what the figure is about
            first = entries[0].title
            entries = [replace(e, title="") if e.title == first else e for e in entries]
        every, results = results, self._by_group(results)
        if results:
            if said.get("ncols", 1) > 1:
                raise InputError(
                    "legend(): ncols= is for names alone, and here the statistics "
                    "stand beside them. Add .add_stats(visible=False), or "
                    '.add_stats(loc="upper right").'
                )
            self._table(out, entries, every, plots, font, title, keys, room)
            known = self._with_results([p.panel.name for p in plots])
            signs = [e for e in entries if e.group not in known]
            if signs:
                self._flow(out, signs, font, room, 0, KEY["line"] if keys else 0.0)
        else:
            self._sections(out, entries, font, room, said.get("ncols") or 0, title)
            blocks = [p.panel.name for p in plots]
            for b in blocks:
                self._whole(out, every, b, 0.0, room, b if len(blocks) > 1 else "")
        if out.border:
            out.wide, out.high = out.wide + 2 * INSET, out.high + 2 * INSET
        return out

    def _by_group(self, results: Sequence[str]) -> tuple[str, ...]:
        found = self.spec.results
        return tuple(s for s in results if not (found and s in found.whole))

    def _stats_font(self, font: Font) -> Font:
        """The letters of the legend, and what ``.add_stats()`` says about its own."""
        said = self.looks.words("add_stats")
        letters = {w: said.get(w, getattr(font, w)) for w in LETTERS}
        return replace(font, size=float(said.get("fontsize", font.size)),
                       color=said.get("color", font.color), **letters)  # fmt: skip

    def _whole(
        self, out: _Block, results: Sequence[str], panel: str, x: float, room: float,
        before: str = "",
    ) -> None:  # fmt: skip
        """The statistics of all groups together: ``Gray's test: p = 0.003``."""
        found = self.spec.results
        assert found is not None or not results
        look = self.looks.words("add_stats")
        font = self._stats_font(self.looks.font("legend"))
        for s in results:
            text = found.whole.get(s, {}).get(panel) if found else None
            if not text:
                continue
            words = [self.own(before)] if before else []
            head = (look.get("heads") or {}).get(s, found.heads[s])  # type: ignore[union-attr]
            words += [self.own(head)]
            line = ": ".join([*filter(None, words), self.number(text)])
            for one in _measure.lines(line, font, room - x):
                out.text(x, out.high + font.line / 2, one, font, "add_stats")
                out.high += font.line

    def _sections(
        self, out: _Block, entries: Sequence[Entry], font: Font, room: float,
        columns: int, title: str,
    ) -> None:  # fmt: skip
        """A title stands before its names, and above them if they are a column.

        ``title``: of the entries without their own. Each title has its own lines.
        """
        entries = [e if e.title else replace(e, title=title) for e in entries]
        titles = dict.fromkeys(e.title for e in entries)
        bold = replace(font, bold=True)
        lead = max((width(self.own(t), bold) + 10 for t in titles if t), default=0.0)
        try:
            named = _Block()
            self._flow(named, [e for e in entries if title and e.title == title], font,
                       room - lead, columns)  # fmt: skip
            column = len(named.keys) > 1 and len({k[0] for k in named.keys}) == 1
        except TooSmall:  # so many columns have room only without the title
            column = True
        heads = {t: self.lines(t, bold, room) for t in titles}
        if column or lead > 0.4 * room or any(len(v) > 1 for v in heads.values()):
            lead = 0.0
        for title in titles:
            own = _Block()
            self._flow(own, [e for e in entries if e.title == title], font,
                       room - lead, columns)  # fmt: skip
            for line in heads[title]:
                out.text(0, out.high + font.line / 2, line, bold)
                out.high += 0.0 if lead else font.line
            for x, y, line, look, part in own.texts:
                out.texts.append((x + lead, y + out.high, line, look, part))
            for x, y, entry, size in own.keys:
                out.keys.append((x + lead, y + out.high, entry, size))
            out.wide = max(out.wide, own.wide + lead)
            out.high += own.high

    def _key(self, entry: Entry) -> float:
        line = entry.sign == entry.part  # a thick mean: its line and its symbol
        if PARTS[entry.part].kind == "point":
            look = self.looks.look(
                entry.part, entry.group, key=entry.key, own=entry.own
            )
            if "arrow" in look.get("marker", ""):
                return max(KEY["point"], _parts.ARROW * float(look["markersize"]) + 1)
        return KEY["line" if line else PARTS[entry.part].kind]

    def _flow(
        self, out: _Block, entries: Sequence[Entry], font: Font, room: float,
        columns: int, least: float = 0.0,
    ) -> None:  # fmt: skip
        """Side by side while there is room, then in columns of the same width.

        ``least``: of the samples, so that the names stand below those of a table.
        """
        if not entries:
            return
        lead = max(least, *map(self._key, entries))
        texts = [self.lines(e.label, font, room - lead - 5) for e in entries]
        sizes = [
            lead + 5 + max((width(v, font) for v in lines), default=0.0)
            for lines in texts
        ]
        between = 14.0
        many = columns or len(entries)
        if not columns and sum(sizes) + between * (len(sizes) - 1) > room:
            many = max(1, int((room + between) // (max(sizes) + between)))
            many = -(-len(entries) // -(-len(entries) // many))
        one_line = many >= len(entries) and not columns
        widths = [max(sizes[j::many]) for j in range(min(many, len(entries)))]
        if columns and sum(widths) + between * (len(widths) - 1) > room + 0.5:
            need = sum(widths) + between * (len(widths) - 1) - room
            raise TooSmall(f"a legend of {columns} columns has no room", need)
        for i in range(0, len(entries), many):
            x, high = 0.0, font.line * max(map(len, texts[i : i + many]))
            for j, entry in enumerate(entries[i : i + many]):
                lines = texts[i + j]
                y = out.high + (high - font.line * (len(lines) - 1)) / 2
                out.keys.append((x, out.high + high / 2, entry, lead))
                for k, line in enumerate(lines):
                    out.text(x + lead + 5, y + k * font.line, line, font)
                x += (sizes[i + j] if one_line else widths[j]) + between
            out.high += high + 1.5

    def _table(
        self, out: _Block, entries: Sequence[Entry], results: Sequence[str],
        plots: Sequence[Plot], font: Font, title: str, keys: bool, room: float,
    ) -> None:  # fmt: skip
        """A small table: a row for each group, a column for each statistic."""
        found = self.spec.results
        assert found is not None
        said = self.looks.words("add_stats").get("heads") or {}
        bold = replace(font, bold=True)
        cell = self._stats_font(font)
        top, deep_line = replace(cell, bold=True), max(font.line, cell.line)
        every, results = results, self._by_group(results)
        blocks = [p.panel.name for p in plots]
        names = self._with_results(blocks) or [""]
        by_name = {e.group: e for e in entries if e.group in names}
        rows = [(b, g) for b in blocks for g in names if (b, g) in found.texts or not g]
        # Without groups, or if a panel is a group, a row has the name of the panel.
        everybody = names == [EVERYBODY]
        alone = len(blocks) > 1 and (everybody or all(b == g for b, g in rows))
        lead = KEY["line"] + 5 if keys and by_name else 0.0
        lead = 0.0 if alone and everybody else lead
        own = {
            (b, g): self.lines(b if alone else g, font, 0.3 * room)
            if g and (alone or by_name or not everybody)
            else []
            for b, g in rows
        }
        first = [width(v, font) for lines in own.values() for v in lines]
        # As wide as the texts; headings on more lines; "(8.0, 14.2)" on its own line;
        # the name of a group above its results.
        for narrow in range(4):
            texts = {
                (b, g, s): self._cell(
                    self.number(found.texts.get((b, g), {}).get(s, "")),
                    cell, narrow > 1,
                )
                for b, g in own for s in results
            }  # fmt: skip
            x, places = lead + (0.0 if narrow == 3 else max(first, default=0.0)), []
            heads = []
            for s in results:
                cells = [v for b, g in own for v in texts[b, g, s]]
                size = max((width(v, cell) for v in cells), default=0.0)
                text = said[s] if s in said else self.number(found.heads[s])
                head = self.lines(text, top, max(size, 20.0) if narrow else None)
                size = max(size, *(width(v, top) for v in head), 0.0)
                heads.append(head)
                places.append(x + 14 + size / 2)
                x += 14 + size
            if x <= room + 0.5:
                break
        else:
            raise TooSmall("the results have no room beside the names", x - room)
        many = max(map(len, heads), default=1)
        for at, head in zip(places, heads, strict=True):
            for k, line in enumerate(head):
                y = out.high + deep_line * (many - len(head) + k + 0.5)
                out.text(at, y, line, top, "add_stats", "center")
        for line in self.lines(title, bold):
            out.text(0, out.high + deep_line * (many - 0.5), line, bold)
        out.high += deep_line * many
        for b in blocks:
            here = [g for g in names if (b, g) in own]
            headed = here and len(blocks) > 1 and not alone
            for line in self.lines(b, bold, room) if headed else ():
                out.text(0, out.high + font.line / 2, line, bold)
                out.high += font.line
            for g in here:
                name = own[b, g]
                deep = max(len(texts[b, g, s]) for s in results)
                skip = len(name) if narrow == 3 and g else 0
                high = deep_line * max(len(name), 1, deep + skip)
                if lead and g in by_name:
                    y = out.high + deep_line * max(1, len(name)) / 2
                    out.keys.append((0, y, by_name[g], KEY["line"]))
                for k, line in enumerate(name):
                    out.text(lead, out.high + deep_line * (k + 0.5), line, font)
                for at, s in zip(places, results, strict=True):
                    for k, line in enumerate(texts[b, g, s]):
                        y = out.high + deep_line * (skip + k + 0.5)
                        out.text(at, y, line, cell, "add_stats", "center")
                out.high += high
            self._whole(out, every, b, lead, room)
        out.high += 1.5

    def _list(
        self, out: _Block, results: Sequence[str], panel: str, font: Font
    ) -> None:
        """Without groups: one statistic below the other, as in an inset of SAS."""
        found = self.spec.results
        assert found is not None
        said = self.looks.words("add_stats").get("heads") or {}
        bold = replace(font, bold=True)
        heads = [self.lines(said.get(s, found.heads[s]), bold)[0] for s in results]
        lead = max(width(head, bold) for head in heads) + 8
        for s, head in zip(results, heads, strict=True):
            text = self.lines(self.number(found.texts[panel, EVERYBODY][s]), font)[0]
            y = out.high + font.line / 2
            out.text(0, y, head, bold, "add_stats")
            out.text(lead, y, text, font, "add_stats")
            out.high += font.line

    def _with_results(self, blocks: Sequence[str]) -> list[str]:
        """The groups with a row in the table. A hidden line or symbol changes nothing.

        What the user put in with ``add_points(label=)`` has a name, but no results.
        """
        found = self.spec.results
        assert found is not None
        names = dict.fromkeys(e.group for e in self.spec.entries if e.group)
        return [
            g for g in names if self.looks.visible("add_stats", g)
            and any((b, g) in found.texts for b in blocks)
        ]  # fmt: skip

    def _cell(self, text: str, font: Font, narrow: bool) -> list[Line]:
        """``12.1 (8.0, 14.2)``, on two lines if there is little room."""
        before, bracket, after = text.partition(" (")
        if not (narrow and bracket):
            return self.lines(text, font)
        return [*self.lines(before, font), *self.lines(f"({after}", font)]

    def _legend_x(self, plots: Sequence[Plot], legend: _Block, left: float) -> float:
        """In the middle of the plots, as far as the page has room."""
        ends = [(p.left, p.left + p.wide) for p in plots] or [(left, self.wide - PAD)]
        middle = (min(a for a, _ in ends) + max(b for _, b in ends)) / 2
        last = max(PAD, self.wide - PAD - legend.wide)
        return min(max(PAD, middle - legend.wide / 2), last)

    INSIDE: Mapping[str, tuple[float, float]] = {
        "upper left": (0, 1), "upper center": (0.5, 1), "upper right": (1, 1),
        "center left": (0, 0.5), "center": (0.5, 0.5), "center right": (1, 0.5),
        "lower left": (0, 0), "lower center": (0.5, 0), "lower right": (1, 0),
    }  # fmt: skip

    def _inside(self, page: Page, plots: Sequence[Plot]) -> None:
        """The legend in the first plot, and the results and texts in corners."""
        said, words = self.looks.words("legend"), self.looks.words("add_stats")
        for p in plots:
            held: dict[Any, str] = {}
            there = [("legend()", said.get("loc"))] * bool(self.inner and p is plots[0])
            there += [("add_stats()", words.get("loc"))] * bool(self._results())
            there += [(f"add_text({m.texts[0]!r})", m.loc) for m in p.marks if m.loc]
            for what, loc in there:
                loc = tuple(loc) if isinstance(loc, list) else loc
                if loc and loc in held:
                    raise InputError(
                        f"{held[loc]} and {what} both stand at {loc!r}. Give one of "
                        "them another corner."
                    )
                held[loc] = what
        if self.inner:
            self._place_inside(page, plots[0], self.inner, said, "legend")
        if (loc := words.get("loc")) and (results := self._results()):
            if any(p.panel.stats for p in plots):
                raise InputError(
                    "add_stats(): loc= is not for this figure, where the statistics "
                    "have plots of their own."
                )
            for p in plots:
                block = _Block(border=bool(words.get("border")))
                inset = INSET * block.border
                font, room = self.looks.font("add_stats"), p.wide - 9 - 2 * inset
                by_group = self._by_group(results)
                if not by_group:
                    self._whole(block, results, p.panel.name, 0.0, room)
                elif self._with_results([p.panel.name]) == [EVERYBODY]:
                    self._list(block, by_group, p.panel.name, font)
                else:
                    self._table(block, (), results, [p], font, "", False, room)
                block.wide, block.high = block.wide + 2 * inset, block.high + 2 * inset
                self._place_inside(page, p, block, {"loc": loc}, "add_stats")
        for p in plots:
            for m in p.marks:
                if m.loc:
                    font = self.looks.font("data_labels", panel=p.panel.name, key=m.key)
                    self._own_text(page, p, m, font)

    def _censored_border(self) -> bool | None:
        said = self.looks.words("legend").get("border")
        return cast("bool | None", self.looks.words("censored").get("border", said))

    def _key_in_corner(self, page: Page, plot: Plot, entry: Entry) -> None:
        """What the marks of the censored mean, beside 0, 0 where a curve is far away.

        A curve that rises leaves the upper corner free.
        """
        font, sign, off = self.looks.font("legend"), 8.0, 6.0
        lines = self.lines(entry.label, font)
        if not lines:
            return
        block = _Block(border=bool(self._censored_border()))
        inset = 3.0 if block.border else 0.0
        block.text(sign + 3, font.line / 2, lines[0], font, entry.part)
        block.wide, block.high = block.wide + 2 * inset, font.line + 2 * inset
        t = np.linspace(0, 1, 60)[:, None]
        lying = [
            np.array([[r.x, r.y]]) * (1 - t) + np.array([[r.x2, r.y2]]) * t
            for r in page.strokes if r.part in ("reflines", "lines")
        ]  # fmt: skip
        for m in plot.marks:  # the edges of a band
            if m.shape == "area" and m.y2 is not None:
                lying += [
                    path_of(plot, replace(m, shape="line", y=y, y2=None))
                    for y in (m.y, m.y2)
                ]
        x = plot.left + off
        for top in (plot.bottom + off + block.high, plot.bottom + plot.high - off):
            box = np.array(
                [[x - 4, top - block.high - 3], [x + block.wide + 4, top + 3]]
            )
            if box[1, 0] > plot.left + plot.wide / 2 or covered(plot, box) or any(
                ((at > box[0]) & (at < box[1])).all(axis=1).any() for at in lying
            ) or any(meets(rectangle(box), t.corners) for t in page.texts):  # fmt: skip
                continue
            at = top - inset - font.line / 2
            page.keys.append(Key(x + inset, at, entry, sign, entry.part))
            return self._put(page, block, x, top, inset)
        raise NoCorner

    def _place_inside(
        self, page: Page, plot: Plot, block: _Block, said: Mapping[str, Any], what: str
    ) -> tuple[float, float]:
        """Gives its left end and its top."""
        if block.wide > plot.wide - 8 or block.high > plot.high - 8:
            raise TooSmall(
                f"{what}(): there is no room inside the plot",
                max(0.0, block.wide + 9 - plot.wide),
                max(0.0, block.high + 9 - plot.high),
            )
        loc = said.get("loc")
        ax, ay = self.INSIDE[loc] if isinstance(loc, str) else loc  # type: ignore[misc]
        x = plot.left + EDGE + ax * (plot.wide - block.wide - 2 * EDGE)
        top = plot.bottom + EDGE + block.high + ay * (plot.high - block.high - 2 * EDGE)
        self._on_ground(page, plot, block, x, top, what)
        return x, top

    def _on_ground(
        self, page: Page, plot: Plot, block: _Block, x: float, top: float, what: str
    ) -> None:
        """On white, so that nothing runs through its letters."""
        box = np.array([[x - 2, top - block.high - 1], [x + block.wide + 2, top + 1]])
        hits, other = covered(plot, box), 'corner, or loc="bottom" below the plot'
        if what == "add_text":
            found = {t.part: None for t in page.texts
                     if meets(rectangle(box), t.corners, 0.6)}  # fmt: skip
            (left, low), (right, high) = box
            if any(s.part == "brackets" and min(s.x, s.x2) < right
                   and max(s.x, s.x2) > left and min(s.y, s.y2) < high
                   and max(s.y, s.y2) > low for s in page.strokes):  # fmt: skip
                found["brackets"] = None
            hits, other = ", ".join(filter(None, [hits, *found])), "place"
        if hits:
            self.warnings.append(
                f"{what}(): this place covers part of the data ({hits}). Try another "
                f"{other}."
            )
        look = {"color": "white", "alpha": 0.85}
        (a, b), (w, h) = map(float, box[0]), map(float, box[1] - box[0])
        page.boxes.append(Box(a, b, w, h, look, behind=False))
        self._put(page, block, x, top)

    # ---- the names at the lines

    def _can_name_lines(self, plots: Sequence[Plot]) -> bool:
        """With a line for each subject, no line has the name of its group alone.

        A group whose line is hidden would have no name at all.
        """
        if self.spec.sheet is not None:  # it raises `NoRoom` if they do not fit
            return self.looks.visible(self.spec.named)
        lines = [self._named(p.panel.marks) for p in plots]
        subjects = [[m.group for m in own if m.tip != m.group] for own in lines]
        part, groups = self.spec.named, {e.group for e in self._entries() if e.group}
        seen = all(
            self.looks.visible(part, g, p.panel.name) for g in groups for p in plots
        )
        return seen and any(lines) and all(len({*own}) == len(own) for own in subjects)

    def _named(self, marks: Sequence[Mark]) -> list[Mark]:
        part = self.spec.named
        groups = {e.group for e in self.spec.entries if e.group}
        return [
            m for m in marks
            if m.part == part and m.shape == "line" and m.group in groups
        ]  # fmt: skip

    def _names_at_lines(self, page: Page) -> None:
        """Each name stands at its line, where the other lines are far away."""
        font = self.looks.font("legend", own={"bold": True})
        ink = self.looks.words("legend").get("color")
        for plot in page.plots:
            # The first line of a group has its name.
            first: dict[str, Mark] = {}
            for m in self._named(plot.marks):
                first.setdefault(m.group, m)
            lines = [*first.values()]
            paths = {m.group: path_of(plot, m) for m in lines}
            seen = [
                (m.group, ink_of(plot, m, self.looks.look(
                    m.part, m.group, plot.panel.name, key=m.key, own=m.own
                )))
                for m in plot.marks if m.shape in ("line", "points", "segments")
            ]  # fmt: skip
            t = np.linspace(0, 1, 60)[:, None]
            seen += [
                ("", np.array([[r.x, r.y]]) * (1 - t) + np.array([[r.x2, r.y2]]) * t)
                for r in page.strokes if r.part in ("reflines", "lines")
            ]  # fmt: skip
            taken = [t.corners for t in page.texts]
            taken += [rectangle(((b.x, b.y), (b.x + b.w, b.y + b.h)))
                      for b in page.boxes if not b.behind]  # fmt: skip
            for m in lines:
                look = self.looks.look(
                    m.part, m.group, plot.panel.name, key=m.key, own=m.own
                )
                own = replace(font, color=ink or look["color"])
                line = self.lines(m.group, own)[0]
                other = [at for g, at in seen if g and g != m.group]
                rest = [at for g, at in seen if not g or g == m.group]
                spot = name_place(plot, paths[m.group], other, rest, taken, line, own)
                if spot is None:
                    if not self.looks.words("legend").get("again"):
                        self.lines_named = False
                    raise NoRoom
                text = Text(*spot, line, own, "legend", panel=plot.panel.name)
                taken.append(text.corners)
                page.texts.append(text)


class NoRoom(Exception):  # noqa: N818
    """The names have no room at the lines, so a legend is needed."""


class NoCorner(Exception):  # noqa: N818
    """Curves lie in the corners, so the legend explains the censored."""


def within(
    places: Sequence[float], sizes: Sequence[float], low: float, high: float
) -> list[float]:
    """As `spread`, and no text leaves the room from ``low`` to ``high``."""
    out = spread(places, sizes)
    order = sorted(range(len(out)), key=lambda i: out[i])
    for i in reversed(order):
        out[i] = min(out[i], high - sizes[i] / 2)
        high = out[i] - sizes[i] / 2
    for i in order:
        out[i] = max(out[i], low + sizes[i] / 2)
        low = out[i] + sizes[i] / 2
    return out


def doubled(low: float, high: float, most: int) -> list[float]:
    """0.25, 0.5, 1, 2, 4, or every second of them. Nothing, if they do not fit."""
    a, b = math.ceil(math.log2(low) - 1e-9), math.floor(math.log2(high) + 1e-9)
    for step in range(1, 5):
        out = [2.0**i for i in range(a, b + 1) if i % step == 0]
        if len(out) < min(most, 3):
            break
        if len(out) <= most:
            return out
    return []


def fewer(places: list[float], most: int) -> list[float]:
    """Of a log axis: 0.1, 1, 10 instead of 0.1, 0.2, 0.5, 1, then 0.01, 1, 100."""
    if len(places) <= most:
        return places
    tens = [v for v in places if abs(math.log10(v) - round(math.log10(v))) < 1e-9]
    if len(tens) < 2:
        return places[:: len(places) - 1] if most < 3 else places[::2]
    for step in range(1, len(tens)):
        out = [v for v in tens if round(math.log10(v)) % step == 0]
        if len(out) <= most:
            break
    return out if len(out) > 1 else tens[:: len(tens) - 1]


def _touching(own: Sequence[tuple[float, float, int, int]]) -> list[list[Any]]:
    """The symbols of a row in groups that cover each other. Each: place and size."""
    out: list[list[Any]] = []
    reach = -math.inf
    for one in sorted(own):
        if one[0] - one[1] / 2 < reach:
            out[-1].append(one)
        else:
            out.append([one])
        reach = max(reach, one[0] + one[1] / 2)
    return out


def _levels_of(group: Sequence[tuple[float, float, int, int]]) -> tuple[list[int], int]:
    """For each symbol the first level with room, and how many levels there are."""
    ends: list[float] = []
    out = []
    for x, size, _, _ in group:
        free = [k for k, end in enumerate(ends) if end <= x - size / 2]
        level = free[0] if free else len(ends)
        ends[level : level + 1] = [x + size / 2]
        out.append(level)
    return out, len(ends)


def _edge_to_edge(m: Mark, scale: Scale) -> Mark:
    """A line in steps that begins at the left edge and ends at the right one.

    Of the steps beyond an edge the last one counts: so high is the line there.
    """
    before = np.flatnonzero(m.x <= scale.low)
    first = int(before[-1]) if len(before) else 0
    last = int(np.argmax(m.x >= scale.high))
    x, y = m.x[first : last + 1].copy(), m.y[first : last + 1].copy()
    x[0], x[-1], y[-1] = scale.low, scale.high, y[-2] if len(y) > 1 else y[-1]
    return replace(m, x=x, y=y)


def corners_of(
    plot: Plot, m: Mark, level: bool = False
) -> list[tuple[float, float, float]]:
    """For each thing of a mark: its left and right end and its top, on the page.

    ``level``: its lower and upper end, and its right end.
    """
    if m.shape == "text" or not len(m.x):
        return []
    x, y = plot.at(m.x, m.y)
    x2, y2 = plot.at(m.x if m.x2 is None else m.x2, m.y if m.y2 is None else m.y2)
    if level:
        x, y, x2, y2 = y, x, y2, x2
    if m.shape in ("line", "area", "polygon"):
        return [
            (min(a, b), max(a, b), max(c, d))
            for a, b, c, d in zip(x, x[1:], np.maximum(y, y2), np.maximum(y, y2)[1:],
                                  strict=False)
        ]  # fmt: skip
    size = 3.0 if m.shape == "points" else 0.0
    return [
        (min(a, b) + m.aside - size, max(a, b) + m.aside + size, max(c, d) + size)
        for a, b, c, d in zip(x, x2, y, y2, strict=True)
        if np.isfinite(a + b + c + d)
    ]


def moved(m: Mark, x: float, y: float) -> Mark:
    """A mark on a page without axes, moved by so many points."""
    return replace(
        m, x=m.x + x, y=m.y + y,
        x2=None if m.x2 is None else m.x2 + x, y2=None if m.y2 is None else m.y2 + y,
    )  # fmt: skip


def some(m: Mark, keep: Any) -> Mark:
    """Only these points or segments."""
    texts = [t for t, k in zip(m.texts, keep, strict=True) if k] if (
        len(m.texts) == len(m.x)) else m.texts  # fmt: skip
    return replace(
        m, x=m.x[keep], y=m.y[keep], texts=texts,
        x2=None if m.x2 is None else m.x2[keep],
        y2=None if m.y2 is None else m.y2[keep],
        about=None if m.about is None else m.about[keep],
        sizes=None if m.sizes is None else m.sizes[keep],
        least=None if m.least is None else m.least[keep],
        again=None if m.again is None else m.again[keep],
    )  # fmt: skip


def _once(marks: Sequence[Mark]) -> list[Mark]:
    """Where the groups have one place, a second symbol would only hide the first."""
    out = [m if m.again is None else some(m, ~_hiding(m, marks)) for m in marks]
    return [m for m in out if m.again is None or len(m.x)]


def _hiding(m: Mark, marks: Sequence[Mark]) -> Mask:
    """Which of these lie on the symbol of the same value at a smaller group?"""
    assert m.again is not None
    there = [
        (o.x + 1j * o.y)[~o.again] for o in marks
        if o.again is not None and (o.key, o.part) == (m.key, m.part)
        and abs(o.aside - m.aside) < SAME_PLACE
    ]  # fmt: skip
    return m.again & np.isin(m.x + 1j * m.y, np.concatenate(there))


def _lying(plot: Plot) -> bool:
    """Do its bars go from left to right?"""
    return plot.y.axis.kind == "names" or plot.panel.rows > 0


def _beside_spoke(
    x: float, y: float, radius: float, wide: float, high: float
) -> tuple[float, float, float, float]:
    """The place of a name at the end of a spoke: left, right, bottom and top."""
    a, b = (radius + AWAY) * x, (radius + AWAY) * y
    left = a - wide / 2 if abs(x) <= 0.25 else a if x > 0 else a - wide
    low = b - high / 2 if abs(y) < 0.7 else b if y > 0 else b - high
    return left, left + wide, low, low + high


def _ref_in(ref: Ref, panel: Panel) -> bool:
    mine = ref.panel in (None, panel.of(ref.axis))
    return mine and not (ref.axis == "y" and panel.counts)


def _is_log(axis: Axis, said: Mapping[str, Any]) -> bool:
    return bool(said.get("scale", "log" if axis.log else "linear") == "log")


def panel_least(height: float) -> float:
    return max(18.0, 0.6 * height) if height else LEAST[1]


def _joined(m: Mark) -> Mark:
    """Its line leads over the places without a value."""
    return some(m, np.isfinite(m.y if m.y2 is None else m.y + m.y2))


def stretched(value: Any, before: Sequence[float], after: Sequence[float]) -> Floats:
    """As `numpy.interp`, and beyond the ends it goes on as between the last two."""
    v, a, b = (np.asarray(one, float) for one in (value, before, after))
    out = np.interp(v, a, b)
    first, last = (b[1] - b[0]) / (a[1] - a[0]), (b[-1] - b[-2]) / (a[-1] - a[-2])
    out = out + np.minimum(v - a[0], 0) * first + np.maximum(v - a[-1], 0) * last
    return cast(Floats, out)


def path_of(plot: Plot, mark: Mark) -> Floats:
    """Points along a mark on the page, close enough that no text slips between."""
    low = plot.y.scale.low  # on a log axis a line to 0 leaves the plot there
    x, y = plot.at(mark.x, np.where(mark.y <= 0, low, mark.y)
                   if plot.y.scale.log else mark.y)  # fmt: skip
    x = x + mark.aside
    ends = mark.shape in ("segments", "arrows")
    if ends and mark.x2 is not None and mark.y2 is not None:
        c, d = plot.at(mark.x2, mark.y2)
        a, b = np.column_stack([x, y]), np.column_stack([c + mark.aside, d])
        return np.concatenate([a + t * (b - a) for t in np.linspace(0, 1, 60)])
    if mark.shape == "points" or len(x) < 2:
        return np.column_stack([x, y])
    if mark.steps:
        x, y = np.repeat(x, 2)[1:], np.repeat(y, 2)[:-1]
    parts = [
        np.column_stack([np.linspace(a, c, n), np.linspace(b, d, n)])
        for a, b, c, d in zip(x, y, x[1:], y[1:], strict=False)
        if np.isfinite(a + b + c + d)
        for n in (max(2, int(max(abs(c - a), abs(d - b)) / 2) + 1),)
    ]
    return np.concatenate([np.zeros((0, 2)), *parts])


def covered(plot: Plot, box: Floats) -> str:
    """What of the data lies in this box."""
    count: dict[str, int] = {}
    for m in plot.marks:
        if m.shape == "bars" or (m.shape == "area" and m.part != "bands"):
            if _under(plot, m, box):
                count[m.part] = count.get(m.part, 0) + 1
            continue
        if m.shape not in ("line", "points", "segments"):
            continue
        at = path_of(plot, m)
        inside = ((at > box[0]) & (at < box[1])).all(axis=1)
        if inside.any():
            count[m.part] = count.get(m.part, 0) + 1
    return ", ".join(count)


def _named(axis: Axis) -> bool:
    """Do its places have names, such as "Baseline", and not only numbers?"""
    try:
        for place in axis.places:
            float(place)
    except ValueError:
        return axis.kind == "number"
    return False


def _under(plot: Plot, m: Mark, box: Floats) -> bool:
    """Does a bar or an area lie in this box?"""
    (left, low), (right, high) = box
    if m.y2 is None:
        return False
    x, y = plot.at(m.x, m.y)
    x2, y2 = plot.at(m.x if m.x2 is None else m.x2, m.y2)
    if m.shape == "area":  # its edges at a few places in the box
        order, at = np.argsort(x), np.linspace(left, right, 9)
        at = at[(at >= x.min()) & (at <= x.max())] if len(x) else at[:0]
        y, y2 = (np.interp(at, x[order], v[order]) for v in (y, y2))
        x = x2 = at
    inside = (np.minimum(x, x2) < right) & (np.maximum(x, x2) > left)
    inside &= (np.minimum(y, y2) < high) & (np.maximum(y, y2) > low)
    return bool(inside.any())


def ink_of(plot: Plot, mark: Mark, look: Mapping[str, Any]) -> Floats:
    """As `path_of`, but a symbol is as large and an interval as wide as it is drawn."""
    at = path_of(plot, mark)
    if mark.shape == "segments" and mark.caps and mark.x2 is not None:
        upright = np.array_equal(mark.x, mark.x2, equal_nan=True)
        half = mark.caps / 2 * np.array([upright, not upright])
        return np.concatenate([at - half, at, at + half])
    if mark.shape != "points":
        return at
    turn = np.linspace(0, 2 * np.pi, 13)
    edge = float(look.get("markersize", 4.5)) / 2 * np.c_[np.cos(turn), np.sin(turn)]
    edge[0] = 0
    return np.concatenate([step + at for step in edge])


def name_place(
    plot: Plot, path: Floats, others: Sequence[Floats], rest: Sequence[Floats],
    taken: Sequence[Floats], line: Line, font: Font,
) -> tuple[float, float] | None:  # fmt: skip
    """Above or below its line, where the lines of the others are farthest away.

    ``rest`` is what it may stand near, but not touch: its own symbols, a line at a
    value.
    """
    if not len(path):
        return None
    none = np.zeros((0, 2))
    other, own = np.concatenate([none, *others]), np.concatenate([none, *rest])
    w, up, down = width(line, font), UP * font.size, DOWN * font.size
    right, top = plot.left + plot.wide, plot.bottom + plot.high
    best: tuple[float, float, float] | None = None
    for x in np.arange(plot.left + 3, right - w - 1, max(4.0, plot.wide / 60)):
        mine = path[(path[:, 0] >= x - 1) & (path[:, 0] <= x + w + 1)]
        if not len(mine) or mine[:, 0].max() < x + w / 2:
            continue
        above, below = mine[:, 1].max() + down, mine[:, 1].min() - up
        for y, off in ((above + 3, 0), (below - 3, 0), (above + 6, 3), (below - 6, 3)):
            box = np.array([[x, y - down], [x + w, y + up]])
            if box[0, 1] < plot.bottom + 2 or box[1, 1] > top - 1:
                continue
            free, near = (
                float(np.hypot(*(np.clip(at, box[0], box[1]) - at).T).min())
                if len(at) else 99.0
                for at in (other, own)
            )  # fmt: skip
            # Nearer to its own line than to any other, and nothing runs through it.
            if near < 2.0 or free < 8.0 + off:
                continue
            if any(meets(rectangle(box), text) for text in taken):
                continue
            score = min(free, 30.0) - off + 6 * (x - plot.left) / plot.wide
            if best is None or score > best[0]:
                best = score, float(x), float(y)
    return None if best is None else best[1:]


def rectangle(box: Any) -> Floats:
    (a, b), (c, d) = box
    return np.array([(a, b), (c, b), (c, d), (a, d)])


def meets(a: Floats, b: Floats, slack: float = 0.0) -> bool:
    """Do two boxes, that can be turned, share a place?"""
    for one in (a, b):
        for (px, py), (qx, qy) in zip(one, np.roll(one, -1, axis=0), strict=True):
            n = np.array([qy - py, px - qx])
            size = np.hypot(*n)
            if not size:
                continue
            u, v = a @ n / size, b @ n / size
            if u.max() <= v.min() + slack or v.max() <= u.min() + slack:
                return False
    return True


def arrange(
    spec: Spec, looks: Looks, size: tuple[float, float | None],
    across: int | None = None, corner: bool = True,
) -> Page:  # fmt: skip
    """``size`` in points. Without a height, the figure is as high as it needs."""
    layout = Layout(spec, looks, *size, across)
    layout.corner = corner
    try:
        page = layout.page()
        page.seen = layout.seen
        return page
    except NoRoom:
        return arrange(spec, _with_legend(looks), size, across, corner)
    except NoCorner:
        return arrange(spec, looks, size, across, corner=False)
    except TooSmall:
        beside = layout._grid(len(spec.panels))[0]
        if across or beside < 2 or spec.paired or spec.sheet is not None:
            raise
        try:  # fewer panels beside each other
            return arrange(spec, looks, size, beside - 1, corner)
        except TooSmall:
            pass
        raise


def _with_legend(looks: Looks) -> Looks:
    from ._parts import Say

    return replace(looks, says=(*looks.says, Say("legend", {"loc": "bottom"})))


@dataclass(frozen=True)
class _Room:
    """What a bracket with its text needs."""

    start: float
    end: float
    high: float
    """From its line to the end of its text."""
    floor: float
    """It stands beyond this, the highest thing of the data below it."""
    place: float
    """The visit that it belongs to."""
    line: tuple[float, float]

    def touches(self, other: _Room) -> bool:
        return self.start < other.end and self.end > other.start

    def spans(self, other: _Room) -> bool:
        """Does its line reach over the whole other one?"""
        first, last = self.line
        return first < other.line[0] + 0.1 and last > other.line[1] - 0.1


MOST_LEVELS = 6
"""With more brackets above each other, the figure tells the shorter way."""


def _bracket_heights(rooms: Sequence[_Room], lines: Sequence[float]) -> list[float]:
    """Where the lines of the brackets stand. The first ones are the narrowest.

    None comes near to one of ``lines``, the reference lines, and no text lies on one.

    Those of one visit stand as near to the data as they can. Where the texts of several
    visits are in each other's way, all of them share levels, as few as possible.
    """
    out, left = [0.0] * len(rooms), {*range(len(rooms))}
    while left:
        some = {min(left)}
        while more := {i for i in left - some
                       if any(rooms[i].touches(rooms[k]) for k in some)}:  # fmt: skip
            some |= more
        left -= some
        together = [(i, rooms[i]) for i in sorted(some)]
        if len({one.place for _, one in together}) > 1:
            heights = _on_levels([one for _, one in together], lines)
        else:
            heights = _each_above([one for _, one in together], lines)
        for (i, _), v in zip(together, heights, strict=True):
            out[i] = v
    return out


def _levels(rooms: Sequence[_Room], heights: Sequence[float]) -> int:
    """How many stand above each other at most."""
    known: list[tuple[_Room, int]] = []
    for _, one in sorted(zip(heights, rooms, strict=True), key=lambda found: found[0]):
        below = [n for other, n in known if one.touches(other)]
        known.append((one, 1 + max(below, default=0)))
    return max((n for _, n in known), default=0)


def _clear(v: float, high: float, lines: Sequence[float]) -> float:
    """This height, or one that is 4 points above a reference line.

    ``high``: from the line of the bracket to the end of its text.
    """
    for line in lines:  # from the lowest one
        if v - 4 < line < v + max(high, 4):
            v = line + 4
    return v


def _each_above(rooms: Sequence[_Room], lines: Sequence[float]) -> list[float]:
    out: list[float] = []
    for one in rooms:
        below = [v + other.high for other, v in zip(rooms, out, strict=False)
                 if one.touches(other)]  # fmt: skip
        out.append(_clear(max([one.floor, *below]) + 8, one.high, lines))
    return out


def _on_levels(rooms: Sequence[_Room], lines: Sequence[float]) -> list[float]:
    levels: list[list[_Room]] = []
    at = []
    for one in rooms:
        inner = [i for i, level in enumerate(levels) if any(map(one.spans, level))]
        free = (i for i in range(max(inner, default=-1) + 1, len(levels))
                if not any(map(one.touches, levels[i])))  # fmt: skip
        if (i := next(free, len(levels))) == len(levels):
            levels.append([])
        levels[i].append(one)
        at.append(i)
    v, heights = max(one.floor for one in rooms), []
    for level in levels:
        high = max(one.high for one in level)
        heights.append(_clear(v + 8, high, lines))
        v = heights[-1] + high
    return [heights[i] for i in at]
