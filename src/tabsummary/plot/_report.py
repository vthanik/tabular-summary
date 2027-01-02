"""How a figure stands on a page of `tabreport`: title and notes belong to the page."""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import replace
from inspect import signature
from typing import Any, Literal

from .._abbreviations import HEADS, read_line
from .._errors import InputError
from ._layout import Page, TooSmall, arrange
from ._measure import FONTS
from ._pages import OF_ROWS, title_lines
from ._theme import SERIF

WIDEST = 8.4
"""A page with more room than this, in inches, lies on its side."""
TURNED = 2.5, 3.42
"""What a page of letter or A4 paper gains at least on one side if it is turned, and
what it loses at most on the other side, in inches."""
MORE_LINES = 0.3
"""Titles can need more lines on a narrower page. This is kept for them, in inches."""
SMALLEST = 6.5
"""Smaller letters than these, in points, are not advised."""


class Drawing:
    """The figure without its title and notes, in the size that the page gives.

    The page makes its notes before it knows this size. So a note that depends on it,
    "3 segments are too small to be labeled.", stays in the figure.
    """

    def __init__(self, figure: Any) -> None:
        shown = figure._looks().visible("add_footnote")
        self.figure = figure._say("title", {"visible": False})._say(
            "add_footnote", {"by_size": True, "visible": shown}
        )
        self.room: tuple[float, float] | None = None
        """What the page has for it, in inches."""

    @property
    def values(self) -> dict[str, str]:
        """What a title can name in braces: ``{"sex": "F"}``."""
        return dict(self.figure._spec.file)

    def titled(self, lines: Sequence[str]) -> Drawing:
        """The same below these lines. A value that they name is not said again."""
        spec, looks = self.figure._spec, self.figure._looks()
        own = looks.words("title").get("lines", ())
        if not spec.page or [*lines] == title_lines(own, spec):
            return self
        text = " ".join(lines).replace("{{", "").replace("}}", "")
        named = tuple(w for w in (f"{{{name}}}" for name in spec.page) if w in text)
        return Drawing(self.figure._say("title", {"lines": named}))

    def _page(self, width: float, height: float | None) -> Page:
        made = self.figure
        size = width * 72, None if height is None else height * 72
        return arrange(made._spec, made._looks(), size, made._across)

    def fit(self, width: float, height: float) -> tuple[float, float]:
        """As wide as the page and as high as looks good, or what ``layout()`` said."""
        self.room = width, height
        return self._fitted(width, height)

    def _fitted(self, width: float, height: float) -> tuple[float, float]:
        own = self.figure._size
        wide = min(width, own[0] or width)
        spec = self.figure._spec
        if not own[0] and (spec.wide or spec.wide_with):
            wide = min(width, self.figure._layout_of().width / 72)
        high = own[1] or max(0.6 * wide, self._page(wide, None).height / 72)
        return wide, min(high, height)

    def least(self, width: float | None = None) -> tuple[float, float]:
        """The first width that is enough, or this one, and the height it needs."""
        for wide in [width] if width else [step / 4 for step in range(8, 60)]:
            try:
                usual = self._page(wide, None).height / 72
            except TooSmall:
                continue
            for part in (0.5, 0.6, 0.7, 0.8, 0.9):
                try:
                    self._page(wide, part * usual)
                except TooSmall:
                    continue
                return wide, part * usual
            return wide, usual
        return width or 2.0, 1.5

    def draw(self, width: float, height: float) -> Any:
        """A figure of matplotlib of this size."""
        from ._measure import settings
        from ._paint import drawn

        made = self.figure
        try:
            page = made._layout_of(width, height)
        except InputError:
            self._check_room(width, height)
            raise
        with settings(made._looks().base().names):
            out = drawn(page, made._looks(), made._change).figure
            out.draw_without_rendering()
        return out

    # ---- if the page is too small

    def _check_room(self, width: float, height: float) -> None:
        """Say what helps in a report. ``told()`` has checked what ``layout()`` said."""
        try:
            self._page(width, height)
        except TooSmall as error:
            name, ways = self.figure._spec.name, self._ways(width, height)
            raise InputError(
                f"{name} plot: {error.what} on this page of the report. Write "
                + (", or ".join(ways) or "fewer titles and notes, or show less")
                + "."
            ) from None

    def _ways(self, width: float, height: float) -> list[str]:
        """What would do. It is tried, so that the answer is true."""
        out, figure = [], self.figure
        wide, high = self.room or (width, height)
        way, other = turned(wide, high)
        if min(other) > 0 and _fits(figure, *self._fitted(*other)):
            out.append(f'.page(orientation="{way}") on the report')
        if fewer := self._fewer(width, height):
            out.append(f"per_page={fewer} in {figure._spec.name}()")
        for size in smaller(figure._looks().base().size):
            if _fits(figure.font(fontsize=size), width, height):
                out.append(f".font(fontsize={size:g}) on the figure")
                break
        return out

    def _fewer(self, width: float, height: float) -> int | None:
        """So many rows or plots fit on each page, if they are divided evenly."""
        from .. import plot

        spec = self.figure._spec
        if spec.name not in OF_ROWS:
            return next((n for n in range(len(spec.panels) - 1, 0, -1) if _fits(
                self.figure._with(_spec=replace(spec, per_page=n).pictures()[0]),
                width, height)), None)  # fmt: skip
        function = getattr(plot, spec.name, None)
        if function is None or "per_page" not in signature(function).parameters:
            return None
        rows = max(max(p.rows, len(p.y.names)) for p in spec.panels)
        row = 1.25 * self.figure._looks().base().size / 72  # as in _layout
        lack = next(
            (n for n in range(1, rows) if _fits(self.figure, width, height + n * row)),
            rows,
        )
        if lack >= rows:
            return None
        return math.ceil(rows / math.ceil(rows / (rows - lack)))


def turned(wide: float, high: float) -> tuple[str, tuple[float, float]]:
    """The other orientation of a page with this room, and its room, in inches."""
    gain, loss = TURNED
    if wide > WIDEST:
        return "portrait", (wide - loss, high + gain - MORE_LINES)
    return "landscape", (wide + gain, high - loss)


def smaller(size: float) -> Iterator[float]:
    """The sizes of letters that can be advised, the largest first."""
    while (size := size - 0.5) >= SMALLEST:
        yield size


def _fits(figure: Any, width: float, height: float) -> bool:
    size = width * 72, height * 72
    try:
        arrange(figure._spec, figure._looks(), size, figure._across)
    except TooSmall:
        return False
    return True


def base_of(looks: Any) -> Literal["journal", "fda"] | None:
    """The theme that the figure starts from, if it is not the usual one."""
    title = looks.words("title")
    return "journal" if title.get("below") else "fda" if title.get("in_line") else None


def page_theme(looks: Any) -> Any:
    """The theme of the page. The title outside the plot has the font of the plot."""
    from tabreport import Theme

    said = {word for say in looks.says if say.part == "font" for word in say.words}
    font = looks.base()
    base = base_of(looks) or "clinical"
    usual = (SERIF if base == "journal" else FONTS)[0]
    name = font.names[0] if font.names[0] != usual else None
    size = font.size if "fontsize" in said else None
    return Theme(base).font(name, fontsize=size) if name or size else base


def told(figure: Any) -> dict[str, Any]:
    """What the page gets: the plot, its notes, and a text for who cannot see it.

    Several pictures are a list, and each gets a page of its own.
    """
    if len(pages := figure._pages()) > 1:
        return {"data": pages}
    looks, drawing = figure._looks(), Drawing(figure)
    title = title_lines(looks.words("title").get("lines", ()), figure._spec)
    said: dict[str, Any] = {"data": drawing, "alt": figure.alt}
    if base_of(looks):
        said["theme"] = page_theme(looks)
    if title and looks.visible("title"):
        said["title"] = title
    if looks.visible("add_footnote"):
        page = drawing.figure._layout_of()
        last = looks.last_notes(without=figure._study_theme)
        notes = [n for n in page.notes if n not in page.by_size]
        notes += filter(None, (*looks.notes(), *last))
        lines = [n for n in notes if not n.startswith(HEADS)]
        short = [read_line(n) for n in notes if n.startswith(HEADS)]
        if notes:
            said["add_footnote"] = [*lines, *short]
    return below_it(said, figure._study_theme, looks)


def below_it(said: dict[str, Any], theme: Any, looks: Any) -> dict[str, Any]:
    """With the theme of the study, which lies below that of the figure."""
    if theme is None:
        return said
    if theme.base != "clinical" and not base_of(looks):
        said["theme"] = "clinical"  # the figure has left that of the study
    return {**said, "steps": [("theme", (), {"theme": theme})]}
