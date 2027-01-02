"""In the theme "fda" the title is one bold line above the figure."""

import pandas as pd
import pytest
import tabreport as tr

import tabsummary as ts
from tabsummary.plot._measure import plain

AGES = pd.DataFrame(
    {"id": range(12), "arm": ["Drug", "Placebo"] * 6, "age": range(40, 52)}
)


@pytest.fixture
def box():
    return ts.plot.boxplot(AGES, "age", by="arm").title("Figure 2", "Age", "Safety")


def titles(figure):
    return [t for t in figure._layout_of().texts if t.part == "title"]


def test_the_title_is_one_bold_line_above_the_figure(box):
    found = titles(box.theme("fda"))
    assert [plain(t.line) for t in found] == ["Figure 2. Age", "Safety"]
    assert all(t.font.bold and t.x == found[0].x for t in found)
    rest = [t for t in box.theme("fda")._layout_of().texts if t.part != "title"]
    assert min(t.y for t in found) > max(t.y for t in rest)
    assert [plain(t.line) for t in titles(box.theme("fda").theme("clinical"))] == [
        "Figure 2", "Age", "Safety",
    ]  # fmt: skip


def test_only_a_number_stands_on_the_line_of_the_title(box):
    """"Age" and "Safety population" are two lines, and no number and its title."""
    bare = box.title("Age", "Safety population").theme("fda")
    assert [plain(t.line) for t in titles(bare)] == ["Age", "Safety population"]
    (page,) = tr.Report(bare)._ready()[0].pages()
    assert len(page.titles) == 2


def test_another_theme_takes_the_place_of_the_theme_of_the_study():
    study = ts.subject_data(AGES, id="id", by="arm").theme("fda")
    figure = study.plot.boxplot("age").title("Figure 1", "Age").theme("clinical")
    assert [plain(t.line) for t in titles(figure)] == ["Figure 1", "Age"]
    (page,) = tr.Report(figure)._ready()[0].pages()
    assert page.page.font != "Arial" and len(page.titles) == 2


def test_a_page_with_the_figure_has_the_same_title(box):
    (page,) = tr.Report(box.theme("fda"))._ready()[0].pages()
    assert ["".join(p.text for p in one.text) for one in page.titles] == [
        "Figure 2. Age",
        "Safety",
    ]
    assert page.titles[0].look.align == "left" and page.page.font == "Arial"


def test_a_study_gives_the_look_to_its_tables_and_figures():
    study = ts.subject_data(AGES, id="id", by="arm").theme("fda")
    table = study.table().add_summary("age", stats="mean").title("Table 1", "Age")
    assert str(table).splitlines()[0] == "Table 1. Age"
    figure = study.plot("boxplot", "age") if callable(study.plot) else None
    figure = figure or study.plot.boxplot("age")
    assert plain(titles(figure.title("Figure 1", "Age"))[0].line) == "Figure 1. Age"


def test_the_median_has_the_words_of_the_guide():
    study = ts.subject_data(AGES, id="id", by="arm").theme("fda")
    table = study.table().add_summary("age", stats=["mean (sd)", "median (min, max)"])
    assert "Median (min, max)" in str(table) and "(Min, Max)" not in str(table)
