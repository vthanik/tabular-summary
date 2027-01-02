"""The look of a whole figure: ``"clinical"``, ``"journal"``, ``"fda"``, or your own."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .._errors import InputError, nearest, need_dictionary
from ._parts import EACH, PARTS, Say, checked, checked_list

SERIF = ("Times New Roman", "Liberation Serif", "Tinos", "DejaVu Serif")
"""Times, and fonts with the same letters for computers without it."""
NAMED: dict[str, tuple[Say, ...]] = {
    "clinical": (),
    "journal": (
        Say("font", {"names": SERIF}),
        Say("title", {"below": True, "bold": False}),
        Say("panel_labels", {"usual": "left"}),
    ),
    # The usual letters and the bold title at the left are those of the FDA guide.
    "fda": (Say("title", {"in_line": True}),),
}
LETTERS = ("fontsize", "color")
DECIMAL = "decimal_mark"


def says_of(theme: Any, where: str = "theme()") -> tuple[Say, ...]:
    """What a theme says, by its name or by the attributes of an object.

    An object can come from another package, so only its attributes are read. A
    ``tabreport.Theme`` has its ``base`` and its ``steps``. Others have ``font``,
    ``fontsize``, ``color`` and the lists of ``.groups()``.
    """
    if isinstance(theme, str):
        if theme.casefold() not in NAMED:
            known = ", ".join(f'"{one}"' for one in NAMED)
            raise InputError(f"{where}: {theme!r} is no theme. Themes are: {known}.")
        return NAMED[theme.casefold()]
    base, steps = getattr(theme, "base", None), getattr(theme, "steps", None)
    if isinstance(base, str) and isinstance(steps, tuple):
        return (*says_of(base), *_of_steps(steps))
    said = {
        word: value for word in ("font", *LETTERS, *EACH)
        if (value := getattr(theme, word, None)) is not None and not callable(value)
    }  # fmt: skip
    if not said:
        raise InputError(
            f'{where}: write "clinical", "journal" or "fda", or give a theme of your '
            f"own, not {theme!r}. The same look for several figures is also a function "
            "of yours: .pipe(my_look)."
        )
    font = {w: checked(where, w, said[w]) for w in LETTERS if w in said}
    if names := said.get("font"):
        font["names"] = (names,) if isinstance(names, str) else tuple(names)
    lists = {w: checked_list(w, said[w]) for w in EACH if w in said}
    says = Say("font", font), Say("groups", lists)
    return tuple(s for s in says if s.words)


def on_top(study: Any, theme: Any, where: str = "theme()") -> tuple[Say, ...]:
    """What a theme says on top of ``study``, the theme of the study or None.

    As in a table: another base takes the place of its letters, and its words stay.
    """
    from tabreport._build import theme_of
    from tabreport._theme import Step, Theme

    says = says_of(theme, where)
    if study is None:
        return says
    if isinstance(theme, str):
        theme = theme.casefold()
    elif not isinstance(theme, Theme):  # an object with lists of colors
        kept = ("replace_text", "formats", "add_footnote")
        words = [step for step in study.steps if step[0] in kept]
        return (*_of_steps(tuple(words)), *says)
    base, steps = theme_of([Step("theme", (), {"theme": x}) for x in (study, theme)])
    return (*NAMED[base], *_of_steps(tuple(steps)))


def of_the_study(
    now: tuple[Say, ...], theme: Any, colors: Any, groups: Sequence[str],
    study: Any = None,
) -> tuple[Say, ...]:  # fmt: skip
    """What ``.plot_theme()`` of the subjects says, in place of what it said before.

    ``now``: what it said before. ``groups``: the names of the treatments. ``study``:
    the theme of the study, whose words stay.
    """
    where = "plot_theme()"
    look = [say for say in now if say.part != "group"]
    own = [say for say in now if say.part == "group"]
    if theme is not None or not colors:
        look = [*on_top(study, theme, where)]
    if colors:
        new = _by_name(colors, groups, where)
        own = [say for say in own if say.group not in colors] + new
    return (*look, *own)


def _by_name(colors: Any, groups: Sequence[str], where: str) -> list[Say]:
    """``{"Placebo": "gray"}``. A figure without placebo leaves it out."""
    if not groups:
        raise InputError(
            f"{where}: colors= names treatments, and these subjects have none. Name "
            "their variable in ts.subject_data(..., by=...)."
        )
    example = f'{{"{groups[0]}": "gray"}}'
    need_dictionary(colors, "colors=", example)
    for name in colors:
        if name not in groups:
            raise InputError(
                f"{where}: there is no treatment {name!r}. "
                + nearest(name, groups, "The treatments are")
            )
    return [
        Say("group", {"color": checked(where, "color", color)}, name)
        for name, color in colors.items()
    ]


def _of_steps(steps: tuple[Any, ...]) -> list[Say]:
    """The steps of a report that a figure has too: font, title, notes and words."""
    out = []
    for name, args, words in steps:
        if name == "font":
            names = {"names": (words["name"],)} if "name" in words else {}
            size = {w: words[w] for w in LETTERS if w in words}
            out.append(Say("font", names | size))
        elif name in ("title", "add_footnote"):
            look = {w: words[w] for w in PARTS[name].words if w in words}
            # A dictionary explains short forms, which a figure does by itself.
            last = [x for x in args if isinstance(x, str)] if name != "title" else []
            out.append(Say(name, look | ({"last": (*last,)} if last else {})))
        elif name == "replace_text":
            out.append(Say(name, {"changes": words["changes"]}))
        elif name == "formats" and DECIMAL in words:
            out.append(Say(name, {DECIMAL: words[DECIMAL]}))
    return [one for one in out if one.words]
