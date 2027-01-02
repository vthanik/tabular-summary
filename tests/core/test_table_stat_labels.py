"""``.stat_labels()``: how the names of the statistics print.

By hand from ``table_data.py``: women 2 of 4 and 3 of 5, men 2 and 2; mean age
69.0 and 66.0, median 67.5 and 68.0. Rash: 1 of 4 and 2 of 5.
"""

from __future__ import annotations

from typing import Any

import pytest
import tabreport as tr
from table_data import EVENTS, SUBJECTS, VISITS, content, safety, stops

import tabsummary as ts

WOMEN, MEN = ["2 (50.0)", "3 (60.0)"], ["2 (50.0)", "2 (40.0)"]
NO = {"visible": False}


def printed(table: Any) -> list[list[str]]:
    """The texts of the rows, as they print."""
    frame = tr.Report(table).frame
    return [[str(x).strip() for x in row] for row in frame.to_numpy().tolist()]


def both(**words: Any) -> Any:
    """A table with two kinds of statistics, so each row says its own."""
    table = safety().table(**words)
    return table.add_count("sex").add_summary("age", stats="mean")


def listed() -> Any:
    table = safety().table().add_count("sex")
    return table.add_summary("age", stats=["mean", "median"])


# ---- visible=False


def test_a_name_behind_another_one_goes() -> None:
    assert printed(both())[0][0] == "sex, n (%)"
    assert printed(both().stat_labels(**NO)) == [
        ["sex", "", ""], ["F", *WOMEN], ["M", *MEN], ["age, mean", "69.0", "66.0"],
    ]  # fmt: skip


NOTE = "{} where no other statistic is named."


def test_the_same_statistic_everywhere_goes_without_a_note() -> None:
    table = safety().table().add_count("sex", label="Sex").add_count("stage")
    text = str(table.stat_labels(**NO))
    assert "n (%)" not in text and "named" not in text


def test_two_different_statistics_never_look_the_same() -> None:
    """69.0 (SD) and 69.0 (SE) printed below each other, without a word."""
    table = safety().table().add_summary("age", stats="mean (sd)")
    table = table.add_summary("weight", stats="mean (se)")
    table = table.add_summary("weight", stats="median", label="Middle")
    shown = table.stat_labels(**NO)
    assert [row[0] for row in printed(shown)] == [
        "age", "weight, mean (SE)", "Middle, median",
    ]  # fmt: skip
    assert NOTE.format("Mean (SD)") in " ".join(str(shown).split())


def test_the_most_frequent_statistic_goes() -> None:
    """One row has a mean, and two rows have n (%)."""
    table = safety().table().add_summary("age", stats="mean").add_count("sex")
    shown = table.stat_labels(**NO)
    assert [row[0] for row in printed(shown)] == ["age, mean", "sex", "F", "M"]
    assert " ".join(str(shown).split()).count(NOTE.format("n (%)")) == 1


def test_on_two_pages_the_note_stands_once() -> None:
    table = safety().table(pages="sex").add_count("stage", label="Stage")
    shown = str(table.add_summary("age", stats="mean").stat_labels(**NO))
    assert shown.count("age, mean") == 2
    assert " ".join(shown.split()).count(NOTE.format("n (%)")) == 1


@pytest.mark.parametrize("stats", ["Average: {mean:.1f}", {"Average": "mean"}])
def test_a_text_of_the_user_stays(stats: Any) -> None:
    table = safety().table().add_count("sex").add_summary("age", stats=stats)
    assert "Average" in str(table.stat_labels(**NO))
    alone = safety().table().add_summary("age", stats=stats)
    assert "Average" in str(alone.stat_labels(**NO))


def test_a_row_that_has_only_this_name_keeps_it() -> None:
    assert printed(listed().stat_labels(**NO))[3:] == [
        ["age", "", ""], ["Mean", "69.0", "66.0"], ["Median", "67.5", "68.0"],
    ]  # fmt: skip


def test_below_a_treatment_it_goes() -> None:
    table = safety().table().add_count("sex")
    assert "n (%)" in str(table)
    assert "n (%)" not in str(table.stat_labels(**NO))
    assert "N=4" in str(table.stat_labels(**NO))


def test_above_columns_with_statistics_it_stays() -> None:
    table = safety().table(columns="arm", stats_in_columns=True)
    table = table.add_summary("age", stats=["mean", "median"])
    assert str(table.stat_labels(**NO)) == str(table)


def test_two_rows_of_one_variable_keep_their_names() -> None:
    table = safety().table().add_summary("age", stats="mean")
    table = table.add_summary("age", stats="median").stat_labels(**NO)
    assert [row[0] for row in printed(table)] == ["age, mean", "age, median"]


def test_the_row_of_a_visit_names_only_the_variable() -> None:
    table = safety().table(VISITS, where={"param": "Weight"}, row_groups="visit")
    table = table.add_summary("value", stats="mean")
    assert "mean" in str(table).lower()
    assert "mean" not in str(table.stat_labels(**NO)).lower()


def test_the_line_of_concat_loses_it_too() -> None:
    study = safety()
    table = ts.concat(
        {
            "Events": study.table(EVENTS).add_count("term", label=False),
            "": study.table().add_summary("age", stats="mean"),
        }
    )
    assert printed(table)[0][0] == "Events, n (%)"
    assert printed(table.stat_labels(**NO))[0][0] == "Events"


# ---- other names


@pytest.mark.parametrize("name", ["n (%)", "N (%)", "n (percent)"])
def test_another_text_everywhere(name: str) -> None:
    new = {name: "No. (%)"}
    assert printed(both().stat_labels(new))[0][0] == "sex, No. (%)"
    below = str(safety().table().add_count("sex").stat_labels(new))
    assert "No. (%)" in below and "n (%)" not in below


def test_another_text_for_a_row_and_above_a_column() -> None:
    new = {"mean": "Average", "Median": "Middle"}
    names = [row[0] for row in printed(listed().stat_labels(new))]
    assert names[3:] == ["age", "Average", "Middle"]
    table = safety().table(columns="arm", stats_in_columns=True)
    table = table.add_summary("age", stats=["mean", "median"]).stat_labels(new)
    assert "Average" in str(table) and "Mean" not in str(table)


def test_the_level_of_an_interval_is_part_of_the_name() -> None:
    table = safety().table().add_count("sex")
    table = table.add_summary("age", stats=["mean (ci)"])
    new = table.stat_labels({"mean (ci)": "Mean and its interval"})
    assert printed(new)[4][0] == "Mean and its interval"


def test_a_statistic_inside_a_longer_name() -> None:
    table = safety().table().add_survival(
        event={"eff": "Y"}, time="age", time_unit="months",
        stats=["events (%)", "median"],
    )  # fmt: skip
    names = [row[0] for row in printed(table.stat_labels({"n (%)": "No. (%)"}))]
    assert names[0] == "Events, No. (%)"


def test_an_abbreviation_that_no_longer_stands_there_has_no_note() -> None:
    table = safety().table().add_count("sex").add_summary("age", stats=["mean (sd)"])
    table = table.theme(tr.Theme().add_footnote({"SD": "standard deviation"}))
    assert "SD, standard deviation" in str(table)
    new = table.stat_labels({"mean (sd)": "Mean (standard deviation)"})
    assert "SD," not in str(new)


# ---- with the other steps


def test_the_steps_find_the_rows_by_all_their_names() -> None:
    for words in (NO, {"names": {"n (%)": "No. (%)"}}):
        table = both().stat_labels(**words)
        for name in ("sex", "sex, n (%)", "age, mean"):
            assert str(table.cells(rows=name, bold=True))
    table = listed()
    assert "?" in str(table.cells(rows="age > Median", columns="Drug", text="?"))
    assert str(table.explain("age > Mean", "Drug")).startswith("age > Mean")


def test_no_number_changes() -> None:
    table = both()
    new = table.stat_labels(**NO)
    assert [r for _, r in new.pages[0].rows] == [r for _, r in table.pages[0].rows]
    assert content(table) == content(both())
    values = table.numbers["value"].tolist()
    assert table.stat_labels(**NO).numbers["value"].tolist() == values


def test_in_a_theme_it_is_for_all_tables() -> None:
    ours = tr.Theme().stat_labels({"kurtosis": "K"}, visible=False)
    assert printed(both().theme(ours))[0][0] == "sex"
    assert printed(tr.Report(both()).theme(ours))[0][0] == "sex"
    assert printed(tr.Report([both()]).theme(ours))[0][0] == "sex"
    shown = both().theme(ours).stat_labels(visible=True)
    assert printed(shown)[0][0] == "sex, n (%)"


def test_a_statistic_that_the_table_does_not_have_stops() -> None:
    """The message holds the name as the user wrote it, and one in the same style."""
    for name in ("median", "min, max"):
        said = f"(?-i:no statistic '{name}')"
        stops(lambda n=name: both().stat_labels({n: "X"}), said)
    stops(lambda: both().stat_labels({"mena": "Middle"}), "Did you mean 'mean'")
    stops(lambda: both().stat_labels({"Mena": "Middle"}), "Did you mean 'Mean'")
    table = safety().table().add_summary("age", stats=["mean (sd)", "median"])
    stops(
        lambda: table.stat_labels({"mean": "Average"}),
        r"no statistic 'mean'\. Did you mean 'mean \(sd\)'",
    )
    assert "Average" in str(table.stat_labels({"mean (sd)": "Average"}))


def test_a_text_that_prints_nowhere_stops() -> None:
    """The theme of the study hid the name, and the new text was lost."""
    hidden = tr.Theme().stat_labels(visible=False)
    new = {"n (%)": "No. (%)"}
    plain = safety().theme(hidden).table().add_count("sex")
    stops(lambda: plain.stat_labels(new), "%.' prints nowhere", "visible=True")
    assert "No. (%)" in str(plain.stat_labels(new, visible=True))
    assert "No. (%)" not in str(safety().table().add_count("sex").theme(
        hidden.stat_labels(new)))  # fmt: skip


def test_polars_takes_the_names() -> None:
    import polars as pl

    frame = pl.from_pandas(SUBJECTS[SUBJECTS["safe"] == "Y"])
    people = ts.subject_data(frame, id="id", by="arm")
    table = people.table().add_count("sex").add_summary("age", stats="mean")
    assert printed(table.stat_labels(**NO))[0][0] == "sex"
    assert printed(table)[0][0] == "sex, n (%)"


def test_the_label_of_a_comparison_belongs_to_the_columns() -> None:
    table = both().add_comparison("difference (ci)", reference="Placebo")
    new = {"difference (ci)": "Difference"}
    stops(lambda: table.stat_labels(new), r"\.column_headers\(\)")
