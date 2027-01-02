"""Faults that people found when they read the printed tables.

The data are those of ``table_data.py``: Placebo S01 to S04, Drug S05 to S09.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd
import pytest
from table_data import EVENTS, SUBJECTS, VISITS, only_page, row, rows, safety

import tabsummary as ts

tr = pytest.importorskip("tabreport")


def report_pages(table: Any) -> list[Any]:
    return [page for one in tr.Report(table)._ready() for page in one.pages()]


def heads_of(page: Any) -> list[list[str]]:
    """The rows of headings that a page prints, without empty cells."""
    rows = [row for row in page.header if row.kind != "section"]
    return [[cell.plain for cell in row.cells if cell.plain] for row in rows]


def heads(table: Any) -> list[list[str]]:
    return heads_of(report_pages(table)[0])


def age() -> Any:
    return safety().table().add_summary("age", stats="mean (sd)")


# ---- the headings


def test_without_n_the_statistic_stays_in_the_heading() -> None:
    plain = [["Placebo\nMean (SD)", "Drug\nMean (SD)"]]
    assert heads(age().column_headers(n=False)) == plain
    both = str(tr.Report([age(), age()]).column_headers(n=False))
    assert "N=" not in both and both.count("Mean (SD)") == 4
    count = safety().table().add_count("sex").column_headers(n=False)
    assert heads(count) == [["sex", "Placebo\nn (%)", "Drug\nn (%)"]]


def test_another_text_for_n_keeps_the_statistic_in_the_heading() -> None:
    new = [["Placebo\nn = 4\nMean (SD)", "Drug\nn = 5\nMean (SD)"]]
    assert heads(age().column_headers(n_text="n = {n}")) == new
    both = str(tr.Report([age(), age()]).column_headers(n_text="n = {n}"))
    assert both.count("n = 4") == 2 and "N=" not in both
    assert both.count("Mean (SD)") == 4


def test_a_report_finds_a_row_by_every_name_that_the_table_knows() -> None:
    table = safety().table().add_summary("age", stats="mean (sd)")
    table = table.add_count(rows="Any event")
    for name in ("Any event", "Any event, n (%)"):
        in_table = table.cells(rows=name, bold=True)
        in_report = tr.Report(table).cells(rows=name, bold=True)
        assert in_report._repr_html_() == tr.Report(in_table)._repr_html_()
        assert "bold" in in_report._repr_html_()
    with pytest.raises(Exception, match=r"no row 'Any evnt'.*Any event"):
        str(tr.Report(table).cells(rows="Any evnt", bold=True))


def test_a_treatment_and_a_grade_can_have_the_same_name() -> None:
    arms = {"Placebo": "Low", "Drug": "High"}
    study = ts.subject_data(
        SUBJECTS.assign(arm=SUBJECTS["arm"].map(arms)),
        id="id", by="arm", where={"safe": "Y"},
    )  # fmt: skip
    grade = {"L": "Low", "H": "High"}
    shift = pd.DataFrame(
        {
            "id": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09"],
            "base": [grade[x] for x in "LLHHLLLHH"],
            "worst": [grade[x] for x in "LHHHLLHLH"],
        }
    )
    table = study.table(shift, columns="worst", pages="arm", denominator_by="base")
    text = str(tr.Report(table.add_count("base").add_denominator()))
    high, low = text.split("arm: Low")
    assert "arm: High (N=5)" in high and "(N=4)" in low
    assert cells(high, "High") == ["2", "1 (50.0)", "1 (50.0)"]
    assert cells(high, "Low") == ["3", "1 (33.3)", "2 (66.7)"]
    assert cells(low, "High") == ["2", "2 (100)", "0"]
    assert cells(low, "Low") == ["2", "1 (50.0)", "1 (50.0)"]
    assert "N=" not in high.split("(N=5)")[1]


def cells(text: str, label: str) -> list[str]:
    """The cells of the one row with this label, in a text of the report."""
    (line,) = (x for x in text.splitlines() if re.match(rf" *{label} +\d", x))
    return re.split(r" {2,}", re.sub(r"\( +", "(", line.strip()))[1:]


# ---- what 100 % is


def test_a_heading_says_n_of_n_where_the_cells_do() -> None:
    # Race: 2 of 3 with a race on Placebo, and 3 of 5 on Drug
    table = (
        safety().table().add_count("race", denominator="with_value", stats="n/N (%)")
    )
    page = only_page(table)
    assert row(page, "White") == ["2/3 (66.7)", "3/5 (60.0)"]
    assert heads(table) == [["race", "Placebo\nN=4\nn/N (%)", "Drug\nN=5\nn/N (%)"]]
    plain = heads(safety().table().add_count("race"))
    assert plain == [["race", "Placebo\nN=4\nn (%)", "Drug\nN=5\nn (%)"]]


def test_a_label_says_n_of_n_where_the_cells_do() -> None:
    table = safety().table(denominator="with_value")
    both = table.add_count("race", stats=["n/N (%)", "% (ci)"])
    texts = [label for label, _ in only_page(both).rows]
    assert "n/N (%)" in texts and "n (%)" not in texts
    mixed = table.add_summary("age", stats="median").add_count("race", stats="n/N (%)")
    assert "race, n/N (%)" in [label for label, _ in only_page(mixed).rows]
    aside = safety().table(
        columns="arm", stats_in_columns=True, denominator="with_value"
    )
    assert heads(aside.add_count("race", stats="n/N (%)"))[1] == [
        "race",
        "n/N (%)",
        "n/N (%)",
    ]
    # The subjects at risk change no cell of any row, and the note names them.
    men = safety().table(EVENTS).add_count("term", at_risk={"Rash": {"sex": "M"}})
    assert heads(men)[0][1] == "Placebo\nN=4\nn (%)"


def test_subgroups_keep_their_rows_if_100_percent_is_not_n() -> None:
    table = safety().table(subgroups="sex", denominator="with_record")
    page = only_page(table.add_count(rows={"Old": {"age": ">=70"}}))
    assert [label for label, _ in page.rows].count("Old") == 3


def test_the_note_about_percentages_names_its_rows() -> None:
    named = safety().table(labels={"region": "Region of the site"})
    known = named.add_count("race", denominator="with_value")
    said = "100 % is the subjects with a value."
    assert only_page(known).notes == [f"Percentages: {said}"]
    other = known.add_count("sex")
    assert only_page(other).notes == [f"race: {said}"]
    two = other.add_count("region", denominator="with_value")
    assert only_page(two).notes == [f"race and Region of the site: {said}"]
    many = two.add_count("country", denominator="with_value")
    assert only_page(many).notes == [
        "Where 100 % is not N, it is the subjects with a value."
    ]
    two = safety().table().add_count("race", denominator="with_value")
    table = ts.concat({"First": safety().table().add_count("sex"), "Second": two})
    assert only_page(table).notes == [f"Second: {said}"]


# ---- notes


@pytest.mark.parametrize("label", [None, "Highest grade", "Worst toxicity", "Grade"])
@pytest.mark.parametrize("word", ["highest", "lowest"])
def test_the_note_about_one_value_does_not_depend_on_the_label(
    label: str | None, word: str
) -> None:
    labels = {"grade": label} if label else None
    table = safety().table(EVENTS, per_subject={"grade": word}, labels=labels)
    notes = only_page(table.add_count("grade")).notes
    assert notes == [f"Each subject is counted at the {word} level."]


def test_notes_that_contradict_each_other_name_their_block() -> None:
    terms = safety().table(EVENTS).add_count("term")
    worst = safety().table(EVENTS, per_subject={"grade": "highest"})
    table = ts.concat({"Terms": terms, "Grade": worst.add_count("grade")})
    assert only_page(table).notes == [
        "Terms: each subject is counted once in each row and can be in more than one "
        "row.",
        "Grade: each subject is counted at the highest level.",
    ]
    # One note, or two about the same rows, need no name.
    any_ = safety().table(EVENTS).add_count(rows="Any event")
    one = ts.concat({"Terms": terms, "Any": any_})
    assert only_page(one).notes == [
        "Each subject is counted once in each row and can be in more than one row."
    ]


def test_the_choice_of_one_step_names_this_step() -> None:
    made = safety().table(EVENTS, labels={"grade": "Highest grade"})
    worst: dict[str, Any] = {"per_subject": {"grade": "highest"}}
    said = "each subject is counted at the highest level."
    alone = made.add_count("grade", **worst)
    assert only_page(alone).notes == [f"E{said[1:]}"]
    after = alone.add_count(rows="Any event")
    assert only_page(after).notes == [f"Highest grade: {said}"]
    label = made.add_count(rows="Any event").add_count("grade", label="Worst", **worst)
    assert only_page(label).notes == [f"Worst: {said}"]
    # A choice of the table holds for every step.
    table = safety().table(EVENTS, **worst).add_count(rows="Any").add_count("grade")
    assert only_page(table).notes == [f"E{said[1:]}"]


def test_the_note_about_n_uses_the_label() -> None:
    wards = EVENTS.assign(ward=EVENTS["id"].isin(["S01", "S05"]).map(str))
    table = safety().table(wards, row_groups="ward", labels={"ward": "Main ward"})
    assert (
        "N is not split by Main ward: the subject data have no such variable, so "
        "nobody knows the value of subjects without a record."
    ) in only_page(table.add_count("term")).notes


# ---- a statistic and a label stand in one place


def weights(**words: Any) -> Any:
    return safety().table(
        VISITS, row_groups=["param", "visit"],
        labels={"value": "Result", "param": "Test", "visit": "Visit"}, **words,
    )  # fmt: skip


def test_variables_beside_each_other_print_their_statistic_once() -> None:
    words = {"columns": "arm", "variables_in_columns": True}
    people = safety().table(**words).add_summary("age", "weight", stats="mean (sd)")
    said = str(tr.Report(people))
    assert said.count("Mean (SD)") == 1
    assert [label for label, _ in only_page(people).rows] == ["Mean (SD)"]
    visits = weights(**words).add_summary("value", stats="mean (sd)")
    top = heads(visits)
    assert top[-1] == ["Test\n  Visit", "Result\nMean (SD)", "Result\nMean (SD)"]
    both = weights(**words).add_summary("value", stats=["n", "mean (sd)"])
    assert heads(both)[-1] == ["Test\n  Visit", "Result", "Result"]


def test_the_label_of_a_variable_stands_over_its_numbers_and_not_over_the_visits() -> (
    None
):
    wide: Any = {"layout": "tabular"}
    table = weights().add_summary("value", stats="mean (sd)")
    below = ["Placebo\nN=4\nMean (SD)", "Drug\nN=5\nMean (SD)"]
    assert heads(table) == [["Result\n  Test\n  Visit", *below]]
    aside = weights(**wide).add_summary("value", stats="mean (sd)")
    assert heads(aside) == [["Result"], ["Test", "Visit", *below]]
    tested = aside.add_comparison("p-value")
    assert heads(tested) == [["Result"], ["Test", "Visit", *below, "p-value"]]
    # Here the label stands over the statistics.
    lists = weights(**wide).add_summary("value", stats=["n", "mean"])
    top = ["Test", "Visit", "Result", "Placebo\nN=4", "Drug\nN=5"]
    assert heads(lists) == [top]


def test_a_label_over_the_numbers_keeps_n_of_each_page() -> None:
    table = weights(pages="sex", stats_in_columns=True, layout="tabular")
    table = table.add_summary("value", stats=["n", "mean"])
    women, men = map(heads_of, report_pages(table))
    assert women[0] == men[0] == ["Result"]
    assert women[1] == ["Placebo\nN=2", "Drug\nN=3"]
    assert men[1] == ["Placebo\nN=2", "Drug\nN=2"]


def uncoded(**words: Any) -> Any:
    """Nobody has a term in the class Allergy: S01 to S03 | S05, S08."""
    events = EVENTS.copy()
    events.loc[events["class"] == "Allergy", "term"] = None
    return safety().table(events, **words).add_count("term", inside="class")


def names_of(table: Any) -> list[str]:
    return [text.strip() for text, _ in only_page(table).rows]


def test_a_missing_value_that_the_levels_name_prints_below_every_class() -> None:
    terms = ["Dizziness", "Headache"]
    named = {"term": {**{x: x for x in terms}, "Not coded": None}}
    table = uncoded(levels=named)
    below = [["3 (75.0)", "2 (40.0)"], ["0", "0"]]
    assert rows(only_page(table), "Not coded") == below
    # Nobody asked for a row of missing terms here, and a class without a term has none.
    assert "Missing" not in names_of(uncoded())
    assert "Missing" not in names_of(uncoded(levels={"term": terms}))
