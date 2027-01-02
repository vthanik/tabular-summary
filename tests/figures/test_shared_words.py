"""The words that figures share with tables: letters, notes, lines, files."""

from __future__ import annotations

import re
import warnings

import pandas as pd
import pytest
from looking import faults, texts

import tabsummary as ts
from tabsummary import InputError

PEOPLE = pd.DataFrame(
    {
        "months": [2, 4, 5, 9, 3, 6, 8, 12],
        "died": [1, 1, 0, 1, 1, 0, 1, 0],
        "arm": ["Placebo"] * 4 + ["Drug"] * 4,
        "y": [1, 2, 3, 4, 3, 4, 5, 6],
    }
)


def curves(**more):
    said = {"time": "months", "event": {"died": 1}, "by": "arm", **more}
    return ts.plot.survival(PEOPLE, **said)


def letters(plot, part):
    return {(t.font.bold, t.font.italic, t.font.underline)
            for t in plot._layout_of().texts if t.part == part}  # fmt: skip


# ---- bold, italic, underline


@pytest.mark.parametrize(
    "part", ["title", "add_footnote", "axis_labels", "tick_labels"]
)
def test_bold_italic_and_underline_are_three_switches(part):
    plot = curves().title("Figure 1")
    usual = letters(plot, part)
    assert usual == {(part == "title", False, False)}
    new = getattr(plot, part)(italic=True, underline=True)
    assert letters(new, part) == {(part == "title", True, True)}
    new = getattr(new, part)(bold=False, underline=False)
    assert letters(new, part) == {(False, True, False)}


def test_an_underlined_title_has_a_line_of_its_own():
    """The svg has one more path for each line of the title, not a font."""

    def paths(plot):
        return plot._bytes("svg").count(b"<path")

    plain = curves().title("ABC")
    assert paths(plain.title(underline=True)) == paths(plain) + 1


@pytest.mark.parametrize("wrong", ["bold", 1, "normal"])
def test_bold_is_true_or_false(wrong):
    with pytest.raises(InputError, match=r"title\(\): bold= is True or False"):
        curves().title("A", bold=wrong)


def test_the_words_of_matplotlib_lead_to_ours():
    for word, value, says in (
        ("fontweight", "bold", "bold="), ("weight", "bold", "bold="),
        ("fontstyle", "italic", "italic="),
    ):  # fmt: skip
        with pytest.raises(InputError, match=f"{word}= is not known. Write {says}"):
            curves().title("A", **{word: value})


# ---- the title and the notes


def test_a_title_has_as_many_lines_as_it_is_given():
    plot = curves().title("Figure 14.2.1", "Overall survival", "All subjects")
    assert texts(plot._layout_of(), "title") == [
        "Figure 14.2.1", "Overall survival", "All subjects",
    ]  # fmt: skip
    assert faults(plot._layout_of()) == []
    assert texts(plot.title("B")._layout_of(), "title") == ["B"]
    again = plot.title(color="red")
    assert texts(again._layout_of(), "title") == texts(plot._layout_of(), "title")


def test_each_footnote_is_one_more():
    plot = curves().add_footnote("First.").add_footnote("Second.", "Third.")
    said = texts(plot._layout_of(), "add_footnote")
    assert said[-3:] == ["First.", "Second.", "Third."]
    assert said[:-3] == texts(curves()._layout_of(), "add_footnote")
    assert not texts(plot.add_footnote(visible=False)._layout_of(), "add_footnote")


def test_a_dictionary_explains_abbreviations_in_one_line():
    plot = curves().add_footnote({"OS": "overall survival"}, "Data of 2026.")
    said = " ".join(texts(plot._layout_of(), "add_footnote"))
    assert said.count("Abbreviation") == 1
    assert "OS, overall survival" in said and said.endswith("Data of 2026.")


@pytest.mark.parametrize("wrong", [3, None, ["A", 3]])
def test_a_line_is_a_text(wrong):
    for name in ("title", "add_footnote"):
        with pytest.raises(InputError, match=rf"{name}\(\)"):
            getattr(curves(), name)(wrong)


def test_old_names_are_gone_and_lead_to_the_new_ones():
    for old, new in (
        ("footnote", '.add_footnote("...")'), ("border", ".borders()"),
        ("stats", ".add_stats()"),
    ):  # fmt: skip
        with pytest.raises(AttributeError, match=re.escape(f"Write {new}")):
            getattr(curves(), old)
    assert not hasattr(ts.plot, "Theme")


# ---- your own function


def test_pipe_gives_the_figure_to_a_function_of_yours():
    def small(plot, size, *, color="black"):
        return plot.font(fontsize=size, color=color)

    plot = curves().pipe(small, 6, color="gray")
    assert plot._looks().base().size == 6 and plot._looks().base().color == "gray"
    with pytest.raises(InputError, match=r"pipe\(\).*Write return"):
        curves().pipe(lambda plot: None)
    for plot in (curves(), ts.plot.combine([curves(), curves()])):
        with pytest.raises(InputError, match=r"pipe\(\): give a function, not 'x'"):
            plot.pipe("x")


def test_a_list_and_capitals_are_another_form_of_the_right_word():
    def said(plot):
        return plot._bytes("svg")

    plot = curves()
    assert said(plot.title(["One", "Two"])) == said(plot.title("One", "Two"))
    assert said(plot.add_footnote(["One", {"OS": "overall survival"}])) == said(
        plot.add_footnote("One", {"OS": "overall survival"})
    )
    assert said(plot.add_stats(["Median", "events"])) == said(
        plot.add_stats("median", "events")
    )
    assert said(plot.axis_table(["At risk", "events"])) == said(
        plot.axis_table("at risk", "events")
    )
    both = ["Hazard ratio (CI)", "P-value"]
    assert said(plot.add_comparison(both, reference="Placebo")) == said(
        plot.add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
    )
    assert said(plot.theme("Journal")) == said(plot.theme("journal"))
    assert said(plot.font(["No Such Font", "DejaVu Sans"])) == said(
        plot.font("No Such Font", "DejaVu Sans")
    )


def test_a_theme_without_a_name_says_what_to_write():
    says = r'theme\(\): write "clinical", "journal" or "fda"'
    with pytest.raises(InputError, match=says):
        curves().theme()


# ---- files


def test_one_call_writes_several_files(tmp_path):
    names = [tmp_path / f"km.{kind}" for kind in ("png", "tiff", "eps", "pdf", "svg")]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        plot = curves().bands()
        assert plot.save(*names, dpi=100) is plot
    starts = [name.read_bytes()[:4] for name in names]
    assert starts[0] == b"\x89PNG" and starts[1][:2] in (b"II", b"MM")
    assert starts[2] == b"%!PS" and starts[3] == b"%PDF"


def test_dpi_counts_the_points_of_a_picture(tmp_path):
    from PIL import Image

    plot = curves().layout(width=5, height=3)
    plot.save(tmp_path / "a.png", dpi=100)
    plot.save(tmp_path / "b.tiff")
    with Image.open(tmp_path / "a.png") as one, Image.open(tmp_path / "b.tiff") as two:
        assert one.size == (500, 300) and two.size == (1500, 900)


@pytest.mark.parametrize(
    ("names", "says"),
    [
        ((), "write the name of the file"),
        (("a.png", "b.doc"), r"'b.doc' must end in \.pdf"),
        (("a.png", "A.PNG"), "twice"),
        ((3,), "a file has a name, not 3"),
    ],
)
def test_a_wrong_file_stops_before_the_first_is_written(
    tmp_path, monkeypatch, names, says
):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(InputError, match=says):
        curves().save(*names)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("dpi", ["300", 0, -3, float("nan"), float("inf"), True, None])
def test_a_wrong_dpi_stops_before_the_first_is_written(tmp_path, dpi):
    for plot in (curves(), ts.plot.combine([curves(), curves()])):
        with pytest.raises(
            InputError, match=r"save\(\): dpi= is a number above 0, not"
        ):
            plot.save(tmp_path / "a.pdf", tmp_path / "a.png", dpi=dpi)
    assert not list(tmp_path.iterdir())


def test_a_missing_folder_stops_before_the_first_is_written(tmp_path):
    names = tmp_path / "ok.png", tmp_path / "nodir" / "x.png"
    for plot in (curves(), ts.plot.combine([curves(), curves()])):
        with pytest.raises(
            InputError, match=r"save\(\): the folder '.*nodir' does not"
        ):
            plot.save(*names)
    pages = curves(pages="arm", by=None)
    with pytest.raises(InputError, match="nodir"):
        pages.save(tmp_path / "{arm}.png", tmp_path / "nodir" / "{arm}.png")
    assert not list(tmp_path.iterdir())


def test_a_figure_without_statistics_in_a_legend_says_where_its_numbers_are():
    box = ts.plot.boxplot(PEOPLE, "y", by="arm")
    says = r"add_stats\(\): a box plot has no statistics in the legend\. Write .*axis_t"
    with pytest.raises(InputError, match=says):
        box.add_stats("median")
    with pytest.raises(InputError, match=r"boxes\(\): a cumulative incidence plot has"):
        ts.plot.cumulative_incidence(
            PEOPLE, time="months", event={"died": 1}, competing={"died": 0}
        ).boxes()


def test_a_font_that_is_not_installed_stops():
    with pytest.raises(InputError, match=r"font\(\): 'No Such Font' is not installed"):
        curves().font("No Such Font")
    curves().font("No Such Font", "DejaVu Sans")._layout_of()


def test_a_combined_figure_is_saved_and_changed_in_the_same_way(tmp_path):
    both = ts.plot.combine([curves(), curves()])
    names = [tmp_path / "a.png", tmp_path / "a.pdf"]
    assert both.save(*names, dpi=60) is both
    assert both.pipe(lambda plot, name: plot.save(name), tmp_path / "b.svg") is both
    assert all(name.exists() for name in (*names, tmp_path / "b.svg"))
    with pytest.raises(InputError, match="must end in"):
        both.save(tmp_path / "c.png", tmp_path / "c.doc")
    assert not (tmp_path / "c.png").exists()
