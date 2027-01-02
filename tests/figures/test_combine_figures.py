"""Several figures in one: ``ts.plot.combine``."""

from pathlib import Path

import pandas as pd
import pytest
from looking import faults, texts

import tabsummary as ts
from tabsummary import InputError

DATA = Path(__file__).parents[2] / "docs/examples/data"
WEEKS = ["Week 8", "Week 16", "Week 24"]


def read(name):
    return pd.read_csv(DATA / f"{name}.csv")


@pytest.fixture(scope="module")
def safety():
    return ts.subject_data(
        read("adsl"), id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}
    )


@pytest.fixture(scope="module")
def means(safety):
    return safety.plot.means(
        read("advs"), "CHG", x="AVISIT", where={"PARAMCD": "SYSBP"},
        levels={"AVISIT": WEEKS},
    )  # fmt: skip


@pytest.fixture(scope="module")
def ages(safety):
    return safety.plot.boxplot("AGE")


@pytest.fixture(scope="module")
def curves():
    trial = ts.subject_data(read("cancer_adsl"), id="USUBJID", by="TRT01P")
    overall = trial.plot.survival(
        read("cancer_adtte"), time={"AVAL": "Months"}, event={"CNSR": 0},
        where={"PARAMCD": "OS"},
    )  # fmt: skip
    return overall.add_comparison(
        "hazard ratio (ci)", "p-value", reference="Chemotherapy"
    )


def ends(placed):
    """Lower and upper end of the plots of a figure, on the whole sheet."""
    plots = placed.page.plots
    return (
        placed.at[1] + min(p.bottom for p in plots),
        placed.at[1] + max(p.bottom + p.high for p in plots),
    )


def test_the_axes_of_a_row_stand_at_one_height(curves, ages, means):
    _, placed = ts.plot.combine([[curves, ages], [means]])._sheet()
    assert ends(placed[0]) == pytest.approx(ends(placed[1]), abs=0.5)
    assert ends(placed[2])[1] < ends(placed[0])[0]


def test_nothing_lies_outside_the_sheet(curves, ages, means):
    page, placed = ts.plot.combine([[curves, ages], [means]], letters=True)._sheet()
    for one in placed:
        assert one.at[0] >= 0
        assert one.at[1] >= 0
        assert one.at[0] + one.page.width <= page.width + 0.1
        assert one.at[1] + one.page.height <= page.height + 0.1


def test_letters_and_the_notes_of_each_figure(means, ages):
    both = ts.plot.combine([[means, ages]], letters=True)
    page, _ = both._sheet()
    letters = [t.line[0].text for t in page.texts if t.part == "letters"]
    assert letters == ["A", "B"]
    assert any(n.startswith("A: Error bars = 95% CI") for n in both.notes)
    assert any(n.startswith("B: Box = ") for n in both.notes)
    plain = ts.plot.combine([[means, ages]])
    assert not any(n.startswith("A: ") for n in plain.notes)
    assert not [t for t in plain._sheet()[0].texts if t.part == "letters"]


def foot(whole) -> str:
    return " ".join(texts(whole._sheet()[0], "add_footnote"))


def test_the_notes_are_drawn_below_the_figures(means, ages):
    both = ts.plot.combine([[means, ages]], letters=True)
    assert "A: Error bars = 95% CI" in foot(both)
    assert "B: Box = " in foot(both)
    assert faults(both._sheet()[0]) == []


def test_the_own_note_of_each_figure_is_kept(means, ages):
    both = ts.plot.combine(
        [[means.add_footnote("Interim data."), ages.add_footnote("Final data.")]],
        letters=True,
    )
    assert "A: Interim data." in both.notes
    assert "B: Final data." in both.notes
    assert "A: Interim data." in foot(both)
    assert foot(both).count("Interim data.") == 1
    assert "B: Final data." in foot(both)


def test_a_hidden_note_stays_hidden(means, ages):
    both = ts.plot.combine([[means, ages.add_footnote(visible=False)]], letters=True)
    assert "A: Error bars" in foot(both)
    assert "Box = " not in foot(both)
    assert any(n.startswith("B: Box = ") for n in both.notes)


def test_a_note_of_all_figures_stands_there_once(means):
    both = ts.plot.combine([means, means], letters=True)
    assert both.notes == means.notes


def test_one_legend_if_all_would_show_the_same(means):
    small = means.legend("bottom")
    page, placed = ts.plot.combine([small, small])._sheet()
    assert [k.entry.label for k in page.keys] == [
        "Placebo", "Xanomeline Low Dose", "Xanomeline High Dose",
    ]
    assert not any(one.page.keys for one in placed)


def test_different_legends_stay_with_their_figures(means):
    gray = means.group("Placebo", color="gray").legend("bottom")
    page, placed = ts.plot.combine([means.legend("bottom"), gray])._sheet()
    assert not page.keys
    assert all(one.page.keys for one in placed)


def test_names_at_the_lines_need_no_legend(means):
    named = means.legend("lines")
    page, placed = ts.plot.combine([named, named]).layout(width=13)._sheet()
    assert not page.keys
    assert not any(one.page.keys for one in placed)


def test_widths(means, ages):
    _, (a, b) = ts.plot.combine([means, ages], width_ratios=[2, 1])._sheet()
    assert a.page.width == pytest.approx(2 * b.page.width)
    _, placed = ts.plot.combine([[means, ages], [ages]], width_ratios=[2, 1])._sheet()
    assert placed[2].page.width == pytest.approx(7.2 * 72)


def test_the_size_that_was_asked_for(means, ages):
    page, placed = (
        ts.plot.combine([[means, ages], [ages]], letters=True)
        .layout(width="183mm", height=7)
        ._sheet()
    )
    assert (page.width, page.height) == pytest.approx((183 / 25.4 * 72, 7 * 72))
    assert min(ends(p)[0] for p in placed) > 0


def test_too_small_says_a_size_that_is_enough(curves, means):
    wide = ts.plot.combine([curves, curves, means]).layout(width=5)
    with pytest.raises(InputError, match=r"Write \.layout\(width=") as error:
        wide.notes  # noqa: B018
    size = float(str(error.value).split("width=")[1].split(")")[0])
    assert wide.layout(width=size).notes
    low = ts.plot.combine([[means], [means]]).layout(height=2)
    with pytest.raises(InputError, match="height=") as error:
        low.notes  # noqa: B018
    size = float(str(error.value).split("height=")[1].split(")")[0])
    assert low.layout(height=size).notes


@pytest.mark.parametrize("kind", ["png", "svg", "pdf", "tiff", "html"])
def test_files(tmp_path, means, ages, kind):
    ts.plot.combine([means, ages]).save(path := tmp_path / f"both.{kind}")
    assert path.stat().st_size > 5000


def test_the_plots_of_both_figures_are_drawn(tmp_path, means, ages):
    both, path = ts.plot.combine([means, ages]), tmp_path / "both.svg"
    assert both.save(path) is both
    assert both.save(path, tmp_path / "both.html") is both
    text = path.read_text()
    assert 'data-part="error_bars"' in text
    assert 'data-part="boxes"' in text


def test_customize_reaches_its_own_figure(means, ages):
    from tabsummary.plot._paint import drawn

    seen = []
    one = ages.customize(lambda figure, axes: seen.append(axes))
    page, placed = ts.plot.combine([means, one])._sheet()
    sheet = drawn(page, means._looks(), (), placed)
    assert seen == [sheet.figure.axes[1]]


def test_in_a_notebook(means, ages):
    both = ts.plot.combine([means, ages])
    assert both._repr_html_().startswith("<img alt=")
    assert repr(both).startswith("2 figures, 7.2 x ")


def test_on_a_page_of_a_report(tmp_path, means, ages):
    tr = pytest.importorskip("tabreport")
    both = ts.plot.combine([[means, ages]], letters=True)
    said = both.__tabreport__()
    drawing = said["data"]
    assert any(n.startswith("A: Error bars") for n in said["add_footnote"])
    wide, high = drawing.fit(9, 5)
    assert wide == 9
    assert drawing.draw(wide, high).get_size_inches() == pytest.approx((wide, high))
    report = tr.Report(both).title("Figure 1", "Two figures")
    report.save(tmp_path / "both.pdf")
    assert (tmp_path / "both.pdf").stat().st_size > 5000


@pytest.mark.parametrize(
    ("figures", "words", "text"),
    [
        ([], {}, "give rows of figures"),
        ([[]], {}, "give rows of figures"),
        (["a.png"], {}, "must be a figure of ts.plot, not a str"),
        (
            [ts.table(read("adsl"), id="USUBJID").add_summary("AGE")],
            {},
            r"a table is not a figure.*ts\.plot\.forest\(table\)",
        ),
        ("two", {"width_ratios": [1]}, "a number above 0 for each figure of a row"),
        ("two", {"width_ratios": [1, 0]}, "a number above 0"),
    ],
)
def test_errors(ages, figures, words, text):
    given = [ages, ages] if figures == "two" else figures
    with pytest.raises(InputError, match=text):
        ts.plot.combine(given, **words)


def test_figures_without_a_note_go_into_a_report(tmp_path):
    tr = pytest.importorskip("tabreport")
    data = pd.DataFrame({"x": [1, 2, 3], "y": [3.0, 2.0, 1.0], "id": [1, 1, 1]})
    one = ts.plot.lines(data, "y", x="x", id="id")
    both = ts.plot.combine([one, one])
    assert one.notes == both.notes == ()
    tr.Report(both).title("Two figures").save(tmp_path / "both.pdf")
    assert (tmp_path / "both.pdf").stat().st_size > 2000


def test_notes_that_differ_in_their_numbers_say_of_which_figure():
    people = pd.DataFrame({"who": range(6), "arm": [*"ABABAB"]})
    study = ts.subject_data(people, id="who", by="arm")
    lab = pd.DataFrame({"who": range(6), "value": [1.0, 2, 3, 4, None, None]})
    one = study.plot.boxplot(lab, "value")
    two = study.plot.boxplot(lab.assign(value=[1.0, 2, 3, 4, 5, None]), "value")

    def missing(*parts, **how):
        notes = ts.plot.combine([*parts], **how).notes
        return [n.partition(" subjects")[0] for n in notes if "not shown" in n]

    said = [n for n in one.notes if "not shown" in n]
    assert len(said) == 1 and said[0].startswith("2 of 6 subjects are")
    assert missing(one, two) == ["Figure 1: 2 of 6", "Figure 2: 1 of 6"]
    assert missing(one.title("Early"), two) == ["Early: 2 of 6", "Figure 2: 1 of 6"]
    assert missing(one, one) == ["2 of 6"]
    assert missing(one, two, letters="A") == ["A: 2 of 6", "B: 1 of 6"]
