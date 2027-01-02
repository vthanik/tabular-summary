"""One rule for all methods: a part has a name, and what is said last wins."""

from __future__ import annotations

import copy
import inspect
import re
from types import SimpleNamespace as Look
from typing import Any, NamedTuple

import pandas as pd
import pytest
from looking import faults, texts

import tabsummary as ts
from tabsummary import InputError
from tabsummary.plot import _foreign
from tabsummary.plot._parts import ADDED, FIGURES, PARTS, WORDS

PEOPLE = pd.DataFrame(
    {
        "months": [2, 4, 5, 9, 3, 6, 8, 12],
        "died": [1, 1, 0, 1, 1, 0, 1, 0],
        "arm": ["Placebo"] * 4 + ["Drug"] * 4,
        "sex": ["Women", "Men"] * 4,
    }
)


def curves(**more):
    return ts.plot.survival(
        PEOPLE, time="months", event={"died": 1}, by="arm", **more
    )  # fmt: skip


def look(plot, part, group="", panel="", axis="", own=None):
    return plot._looks().look(part, group, panel, axis, own=own)


# ---- what is said last wins


def test_what_is_said_last_wins():
    plot = curves().lines(linewidth=3).lines(linewidth=1, group="Drug")
    assert look(plot, "lines", "Drug")["linewidth"] == 1
    assert look(plot, "lines", "Placebo")["linewidth"] == 3
    again = plot.lines(linewidth=2)
    assert look(again, "lines", "Drug")["linewidth"] == 2


def test_a_method_changes_nothing_in_place():
    first = curves()
    before = first._bytes("png", 60)
    first.title("New").group("Drug", color="red").x_axis(rotation=90).bands()
    first.layout(width=3.5).add_refline(x=4, label="here").legend("top")
    assert first._bytes("png", 60) == before


def test_font_is_the_base_wherever_it_stands():
    for plot in (
        curves().title("T", fontsize=20).font(fontsize=7),
        curves().font(fontsize=7).title("T", fontsize=20),
    ):
        assert plot._looks().font("title").size == 20
        assert plot._looks().font("tick_labels").size == 7


def test_a_part_is_shown_as_soon_as_it_is_named():
    plot = curves()
    assert not plot._looks().visible("bands") and not plot._looks().visible("borders")
    assert plot.bands()._looks().visible("bands")
    assert plot.borders(color="gray")._looks().visible("borders")
    hidden = plot.bands().bands(visible=False)
    assert not hidden._looks().visible("bands")


@pytest.mark.parametrize("loc", [None, "upper right", "lines", "bottom", "right"])
def test_results_stay_when_the_legend_goes(loc):
    """The hazard ratio and the p-value vanished with the legend."""
    plot = (
        curves()
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
        .legend(loc, visible=False)
    )
    page = plot._layout_of()
    assert not page.keys
    said = " ".join(texts(page))
    assert "Hazard ratio" in said and "Reference" in said
    bare = plot.add_stats(visible=False)
    said = " ".join(texts(bare._layout_of()))
    assert "Hazard ratio" not in said and "p-value" not in said and "NE" not in said
    assert "hazard ratio" in set(bare.results["statistic"])


def test_group_changes_the_curve_and_its_sample_and_not_the_grid():
    plot = (
        curves().legend("bottom").bands().group("Placebo", color="#777777", linewidth=3)
    )
    page = plot._layout_of()
    lines = [m for m in page.plots[0].marks if m.part in ("lines", "bands")]
    seen = {
        (m.part, m.group): look(plot, m.part, m.group, own=m.own) for m in lines
    }  # fmt: skip
    assert seen["lines", "Placebo"]["color"] == "#777777"
    assert seen["lines", "Placebo"]["linewidth"] == 3
    assert seen["bands", "Placebo"]["color"] == "#777777"
    assert seen["bands", "Placebo"].get("linewidth") != 3, "a wider curve, not band"
    assert seen["lines", "Drug"]["color"] != "#777777"
    entry = next(k.entry for k in page.keys if k.entry.group == "Placebo")
    assert look(plot, entry.part, entry.group, own=entry.own)["linewidth"] == 3
    assert look(plot, "grid", axis="y")["color"] != "#777777"


def test_a_hidden_group_leaves_no_trace():
    page = curves().group("Placebo", visible=False)._layout_of()
    assert "Placebo" not in " ".join(texts(page))
    assert {m.group for m in page.plots[0].marks} == {"Drug"}


def test_one_axis_or_one_panel_only():
    plot = curves(panels="sex").axis_labels(color="red", axis="y")
    assert look(plot, "axis_labels", axis="y")["color"] == "red"
    assert "color" not in look(plot, "axis_labels", axis="x")
    plot = plot.lines(linewidth=4, panel="Men")
    assert look(plot, "lines", "Drug", "Men")["linewidth"] == 4
    assert look(plot, "lines", "Drug", "Women")["linewidth"] == 1.6


# ---- a theme


def test_a_theme_lies_below_the_figure_wherever_it_stands():
    theme = Look(fontsize=7, color="gray", colors=["black", "red"])
    own = {"color": "green"}
    for plot in (
        curves().legend(fontsize=10).group("Drug", color="blue").theme(theme),
        curves().theme(theme).legend(fontsize=10).group("Drug", color="blue"),
    ):
        assert plot._looks().font("legend").size == 10
        assert plot._looks().font("tick_labels").size == 7
        assert plot._looks().font("tick_labels").color == "gray"
        assert look(plot, "lines", "Drug", own=own)["color"] == "blue"
        assert look(plot, "lines", "Placebo", own=own)["color"] in ("black", "red")


def test_the_clinical_theme_is_the_look_without_a_theme():
    assert curves().theme("clinical")._bytes("png", 60) == curves()._bytes("png", 60)
    back = curves().theme("journal").theme("clinical")
    assert back._bytes("png", 60) == curves()._bytes("png", 60)


def test_the_journal_theme_is_times_new_roman():
    plot = (
        curves()
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
        .theme("journal")
    )
    assert plot._looks().base().names[0] == "Times New Roman"
    assert plot._looks().font("legend").size == curves()._looks().font("legend").size
    assert plot.results.equals(
        curves()
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
        .results
    )


class Step(NamedTuple):
    """A step of a theme of tabreport: its name, and what is written in it."""

    name: str
    args: tuple[Any, ...]
    words: dict[str, Any]


def test_a_theme_of_a_report_has_steps():
    ours = Look(base="journal", steps=(
        Step("font", (), {"name": "Arial", "fontsize": 7, "color": "navy"}),
        Step("title", (), {"italic": True, "color": "red", "align": "left"}),
        Step("cells", (), {"color": "green"}),
    ))  # fmt: skip
    plot = curves().title("Figure 1").theme(ours)
    assert plot._looks().base().names[0] == "Arial"
    title = plot._looks().font("title")
    assert title.italic and title.color == "red"
    assert plot._looks().font("legend").size == 7
    assert plot._looks().font("legend").color == "navy"
    serif = curves().theme(Look(base="journal", steps=()))
    assert serif._looks().base().names[0] == "Times New Roman"


# ---- names of other tools


def test_the_name_of_another_tool_leads_to_ours():
    plot = curves()
    for word, says in {
        "risk_table": 'Write .axis_table("at risk")',
        "inset": "Write .add_stats()",
        "axvline": "Write .add_refline(x=12)",
        "ci": "Write .bands()",
        "censor": "Write .censored()",
        "stats_table": "Write .add_stats()",
        "band": "Did you mean .bands()?",
        "whatever": "plot.show(names=True)",
    }.items():
        with pytest.raises(AttributeError, match=re.escape(says)):
            getattr(plot, word)
    with pytest.raises(AttributeError, match=re.escape("Write .x_axis(label=")):
        plot.xlabel("Months")


def test_every_name_that_we_offer_exists_and_no_foreign_one_does():
    for word, ours in _foreign._OF.items():
        assert hasattr(ts.plot.Figure, ours.split("(")[0][1:]), ours
        assert not hasattr(ts.plot.Figure, word), word


def test_an_error_inside_a_property_is_not_hidden(monkeypatch):
    def broken(self):
        return self.months.there

    monkeypatch.setattr(ts.plot.Figure, "numbers", property(broken))
    with pytest.raises(AttributeError, match=re.escape("no .months()")):
        getattr(curves(), "numbers")  # noqa: B009


def test_a_figure_can_be_copied():
    assert copy.deepcopy(curves()).notes == curves().notes
    assert not hasattr(curves(), "_repr_jpeg_")


# ---- mistakes are errors where they are made


@pytest.mark.parametrize(
    ("wrong", "says"),
    [
        (lambda p: p.lines(lw=2), "Write linewidth="),
        (lambda p: p.legend(position="top"), "Write loc="),
        (lambda p: p.x_axis(angle=45), "Write rotation="),
        (lambda p: p.x_axis(rotaton=45), "Did you mean 'rotation'"),
        (lambda p: p.group("Placbo", color="red"), "Did you mean 'Placebo'"),
        (lambda p: p.group("Drug", color="redd"), "'redd' is not a color"),
        (lambda p: p.lines(linestyle="dash"), "is not a line style"),
        (lambda p: p.lines(linewidth=-1), "0 for no line"),
        (lambda p: p.lines(linewidth=True), "0 for no line"),
        (lambda p: p.bands(alpha=3), "from 0"),
        (lambda p: p.censored(marker="sq"), "is not a marker"),
        (lambda p: p.legend("upper rihgt"), "Did you mean 'upper right'"),
        (lambda p: p.legend((2, 3)), "from 0 to 1"),
        (lambda p: p.legend(ncols=0), "ncols= is 1 or more"),
        (lambda p: p.x_axis(limits=5), "limits= are two values"),
        (lambda p: p.x_axis(rotation=120), "from -90 to 90"),
        (lambda p: p.y_axis(scale="ln"), "'linear' or 'log'"),
        (lambda p: p.boxes(), "a survival plot has no boxes"),
        (
            lambda p: p.add_refline(x=6).reflines(color="red", group="Drug"),
            "group= is not known",
        ),
        (lambda p: p.lines(panel="Men"), "has no panels"),
        (lambda p: p.grid(axis="z"), "axis= is 'x' or 'y'"),
        (lambda p: p.add_refline(x=1, y=2), "write x= or y="),
        (lambda p: p.add_refline(), "write x= or y="),
        (lambda p: p.add_shading(x=3), "a range is two values"),
        (lambda p: p.axis_table("at rsk"), "Did you mean 'at risk'"),
        (
            lambda p: p.add_stats("hazard ratio").notes,
            r"needs a comparison\. Write \.add_comparison",
        ),
        (lambda p: p.layout(width=89), 'Did you mean "89mm"'),
        (lambda p: p.layout(height="tall"), "is a number of inches"),
        (lambda p: p.layout(columns=0), "columns= is 1 or more"),
        (lambda p: p.theme("big"), 'Themes are: "clinical", "journal", "fda"'),
        (lambda p: p.customize("big"), "give a function"),
        (lambda p: p.formats(decimal_mark=";"), "decimal_mark="),
        (lambda p: p.save("km.doc"), "must end in"),
    ],
)
def test_a_wrong_word_is_an_error_at_its_method(wrong, says):
    with pytest.raises((InputError, AttributeError), match=says):
        wrong(curves())


def test_bars_are_never_cut_at_their_foot():
    data = pd.DataFrame({"visit": ["A", "B"], "y": [40, 50]})
    plot = ts.plot.Figure(data, x="visit").add_bars(y="y")
    with pytest.raises(InputError, match="limits= must hold 0"):
        plot.y_axis(limits=(30, 60))
    cut = plot.y_axis(limits=(0, 45))
    assert "Outside the range of the axes: a part of the bars." in cut.notes


# ---- the table of parts and the methods are one


def test_every_part_has_its_method_with_the_words_of_its_kind():
    for name in PARTS:
        method = getattr(ts.plot.Figure, name, None)
        if name == "brackets":
            continue  # they come with their figure
        assert method is not None and method.__doc__, name
    for name, parts in FIGURES.items():
        assert not {k for k in parts if k not in {*PARTS, "axes"}}, name
    assert set(ADDED) <= set(PARTS)


def test_an_editor_lists_only_what_this_figure_has():
    seen = dir(curves())
    assert {"lines", "bands", "legend", "x_axis", "save", "add_refline"} <= {*seen}
    assert not {"boxes", "bars", "whiskers"} & {*seen}


def test_every_method_and_every_word_is_explained():
    for name, method in inspect.getmembers(ts.plot.Figure, inspect.isfunction):
        if name.startswith("_"):
            continue
        assert method.__doc__, name
        assert "—" not in method.__doc__


# ---- the words on the page


def test_other_words_and_a_decimal_comma():
    plot = (
        curves()
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
        .replace_text({"Number at risk": "Patients at risk", "Censored": "Still alive"})
        .formats(decimal_mark=",")
    )
    page = plot._layout_of()
    said = " ".join(texts(page))
    assert "Patients at risk" in said and "Still alive" in said
    assert "Number at risk" not in said
    results = " ".join(texts(page, "legend") + texts(page, "add_stats"))
    assert "," in results and "." not in results.replace("vs.", "")
    assert faults(page) == []


def test_a_label_in_markdown():
    import tabreport as tr

    plot = curves().x_axis(label=tr.markdown("Dose (mg/m^2^)"))
    line = next(t for t in plot._layout_of().texts if t.part == "axis_labels").line
    assert [(r.text, r.script) for r in line] == [
        ("Dose (mg/m", ""), ("2", "super"), (")", ""),
    ]  # fmt: skip


def test_a_theme_says_what_it_is_not():
    """People know theme(fontsize=8) and ready-made themes from other packages."""
    for wrong in ("dark", {"fontsize": 8}, None, Look, Look(size=8)):
        with pytest.raises(InputError, match=r"theme\(\): .*\"?journal"):
            curves().theme(wrong)
    with pytest.raises(AttributeError, match=r'\.theme\("journal"\)'):
        curves().style  # noqa: B018


def test_the_results_in_the_legend_have_their_own_letters():
    """They took those of the legend, and add_stats(fontsize=10) did nothing."""
    plot = (
        curves()
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
        .add_stats(fontsize=10, color="red")
    )
    page = plot._layout_of()
    found = {(t.font.size, t.font.color) for t in page.texts if t.part == "add_stats"}
    assert found == {(10.0, "red")} and faults(page) == []
    names = {t.font.size for t in page.texts if t.part == "legend"}
    assert names == {8.0}
    small = (
        curves()
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
        .legend(fontsize=6)
        ._layout_of()
    )
    assert {t.font.size for t in small.texts if t.part == "add_stats"} == {6.0}


# ---- the help


def test_the_help_of_every_method_explains_every_word():
    seen, home = 0, ts.plot.Figure
    for name in dir(home):
        one = getattr(home, name)
        if name.startswith("_") or not inspect.isfunction(one):
            continue
        told = re.findall(r"^    \*{0,2}(\w+): ", inspect.getdoc(one) or "", re.M)
        words = [w for w in inspect.signature(one).parameters if w != "self"]
        assert told == words, f"{home.__name__}.{name}"
        seen += len(words)
    assert seen > 100


# ---- the same words on every part


@pytest.mark.parametrize("part", [*PARTS])
def test_a_method_takes_every_word_of_its_kind_and_no_other(part):
    look = {w for words in WORDS.values() for w in words} | {*PARTS[part].more}
    takes = {*inspect.signature(getattr(ts.plot.Figure, part)).parameters} & look
    assert takes == {*PARTS[part].words}


@pytest.mark.parametrize(
    ("method", "kind"),
    [
        ("add_line", "line"), ("add_points", "point"), ("add_bars", "fill"),
        ("add_refline", "line"), ("add_text", "text"), ("add_bracket", "line"),
    ],
)  # fmt: skip
def test_what_you_put_in_takes_the_same_words(method, kind):
    takes = {*inspect.signature(getattr(ts.plot.Figure, method)).parameters}
    assert {*WORDS[kind]} <= takes


def test_a_dash_of_your_own_is_drawn_as_it_is_written():
    plot = curves().lines(linestyle=(8, 2), linewidth=2)
    assert re.search(r"stroke-dasharray: ?16,4", plot._bytes("svg").decode())


def test_a_width_of_0_is_no_line_and_no_error():
    for style in ("dashed", (8, 2)):
        assert curves().lines(linewidth=0, linestyle=style)._bytes("png", 60)
