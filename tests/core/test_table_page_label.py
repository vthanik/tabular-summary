"""N and the name of a column when the treatment stands on the pages.

The numbers are counted by hand from the eight subjects below.
"""

from typing import Any

import pandas as pd
import pytest
import tabreport as tr

import tabsummary as ts

PEOPLE = pd.DataFrame(
    {
        "id": [1, 2, 3, 4, 5, 6, 7, 8],
        "arm": ["Drug"] * 5 + ["Placebo"] * 3,
        "sex": ["F", "F", "M", "M", "M", "F", "M", "M"],
        "age": [61, 65, 70, 54, 58, 49, 66, 72],
    }
)
EVENTS = pd.DataFrame(
    {
        "id": [1, 1, 2, 6],
        "term": ["Rash", "Rash", "Ache", "Rash"],
        "grade": [1, 2, 1, 1],
    }
)


GRADES = {
    "columns": "grade",
    "per_subject": {"grade": "highest"},
    "levels": {"grade": {"Grade 1": 1, "Grade 2": 2}},
}


def study(**words: Any) -> Any:
    return ts.subject_data(PEOPLE, id="id", by="arm", **words)


def by_grade(**words: Any) -> Any:
    own = {"pages": "arm", "labels": {"arm": "Treatment"}, **words}
    return study().table(EVENTS, **GRADES, **own).add_count("term")


def test_n_stands_in_the_label_of_the_page() -> None:
    drug, placebo = by_grade().pages
    assert drug.label == "Treatment: Drug (N=5)"
    assert placebo.label == "Treatment: Placebo (N=3)"
    assert drug.columns == [("Grade 1",), ("Grade 2",)]


def test_the_report_prints_the_same_label() -> None:
    lines = [one.strip() for one in str(by_grade()).splitlines()]
    assert "Treatment: Drug (N=5)" in lines
    assert "Treatment: Placebo (N=3)" in lines
    assert not [one for one in lines if one.startswith("(N=")]
    assert str(tr.Report(by_grade())) == str(by_grade())


def test_the_name_of_the_column_prints_only_if_it_was_written() -> None:
    assert by_grade().pages[0].columns[0] == ("Grade 1",)
    named = by_grade(labels={"arm": "Treatment", "grade": "Worst grade"})
    assert named.pages[0].columns[0] == ("Worst grade", "Grade 1")
    empty = by_grade(labels={"arm": "Treatment", "grade": ""})
    assert empty.pages[0].columns[0] == ("Grade 1",)


def test_the_note_has_no_name_that_nobody_wrote() -> None:
    assert by_grade().pages[0].notes[0] == (
        "Each subject is counted at the highest level."
    )


def test_n_counts_the_combination_of_two_page_columns() -> None:
    labels = [one.label for one in by_grade(pages=["arm", "sex"]).pages]
    assert labels[0] == "Treatment: Drug, sex: F (N=2)"
    assert labels[-1] == "Treatment: Placebo, sex: M (N=2)"


def test_a_page_that_the_title_names_keeps_its_n() -> None:
    page = by_grade().title("Events, {arm}").pages[0]
    assert page.label == "N=5"
    lines = [one.strip() for one in str(by_grade().title("Events, {arm}")).splitlines()]
    assert "N=5" in lines


def test_the_treatment_on_the_pages_and_one_column() -> None:
    page = study().table(EVENTS, pages="arm").add_count("term").pages[0]
    assert page.label == "arm: Drug (N=5)"
    assert page.columns == [("",)]


def test_n_stays_in_the_headings_if_the_columns_change_it() -> None:
    page = study().table(EVENTS, pages="sex").add_count("term").pages[0]
    assert page.label == "sex: F"
    assert page.columns == [("Drug\nN=2",), ("Placebo\nN=1",)]


def test_n_stays_above_the_columns_without_pages() -> None:
    table = study().table(EVENTS, **GRADES).add_count("term")
    assert table.pages[0].label is None
    assert table.pages[0].columns[0] == ("N=8", "Grade 1")


def test_a_page_of_the_records_does_not_change_n() -> None:
    table = study().table(EVENTS, pages="term", **GRADES)
    page = table.add_count(rows="Any").pages[0]
    assert page.label == "term: Ache"
    assert page.columns[0][0] == "N=8"


def test_n_can_be_hidden_and_written_in_another_way() -> None:
    assert "N=" not in str(by_grade().column_headers(n=False))
    text = str(by_grade().column_headers(n_text="{n} subjects"))
    assert "Treatment: Drug (5 subjects)" in text


def test_a_cell_is_found_by_the_label_without_n() -> None:
    for page in ("Treatment: Drug", "Treatment: Drug (N=5)"):
        text = by_grade().explain(f"{page} > Rash", "Grade 2").text
        assert text.startswith("Treatment: Drug > Rash | Grade 2: 1 (20.0)")
    assert set(by_grade().numbers["page"]) == {
        "Treatment: Drug",
        "Treatment: Placebo",
    }


@pytest.mark.parametrize("ending", ["html", "rtf", "docx", "xlsx", "pdf"])
def test_every_file_can_be_written(ending: str, tmp_path: Any) -> None:
    by_grade().save(tmp_path / f"grades.{ending}")
    assert (tmp_path / f"grades.{ending}").stat().st_size


# ---- other headings that nobody asked for


def test_no_total_n_above_statistics_if_each_section_has_its_n() -> None:
    table = study().table(row_groups="arm", stats_in_columns=True)
    page = table.add_count("sex", stats=["n", "%"]).pages[0]
    assert page.columns == [("n",), ("%",)]
    assert next(one for one in page.rows if one[0] == "Drug")[1][0] == "(N=5)"
    assert "All subjects" not in str(table.add_count("sex", stats=["n", "%"]))


def test_the_total_n_stays_if_nothing_else_says_it() -> None:
    page = ts.table(PEOPLE, id="id", stats_in_columns=True).add_count(
        "sex", stats=["n", "%"]
    )
    assert page.pages[0].columns[0] == ("N=8", "n")
    # One step has the treatment as its section, and the other one has not.
    table = study().table(columns=False, stats_in_columns=True)
    table = table.add_count(rows="Any", stats=["n", "%"])
    table = table.add_count("sex", stats=["n", "%"], row_groups="arm", label="Arms")
    assert table.pages[0].columns[0] == ("N=8", "n")


def test_sections_without_a_heading() -> None:
    table = study().table(EVENTS).add_count(rows="Any event")
    table = table.add_count(rows="Subjects", row_groups="term")
    assert [label for label, _ in table.pages[0].rows][:2] == ["Any event", "Ache"]
    text = str(table).splitlines()
    assert next(x for x in text if "Ache" in x).startswith("Ache")
    with pytest.raises(ts.InputError, match="N stands beside a line"):
        str(study().table(EVENTS).add_count(rows="Events", count_rows=True))


def test_the_words_of_a_statistic_print_once() -> None:
    table = study().table(EVENTS).add_count(rows="Any event")
    table = table.add_count(rows="Number of events", stats="events")
    table = table.add_count(rows="All of them", stats="events")
    rows = [label for label, _ in table.pages[0].rows]
    assert rows == ["Any event, n (%)", "Number of events", "All of them, events"]


def test_a_statistic_without_the_name_of_its_variable() -> None:
    table = study().table(labels={"age": ""}).add_count("sex")
    rows = [label for label, _ in table.add_summary("age", stats="mean").pages[0].rows]
    assert rows[-1] == "Mean"


def test_a_section_with_one_row_without_a_name_is_one_line() -> None:
    people = ts.subject_data(PEOPLE, id="id")
    each = {"grade": "each"}
    table = people.table(
        EVENTS, row_groups="term", labels={"grade": ""}, per_subject=each
    )
    named = table.add_summary("grade", stats={"Mean": "{mean:.1f}"})
    assert named.pages[0].rows == [("Ache", ["1.0"]), ("Rash", ["1.3"])]
    assert "Mean" in str(named)  # as the heading, because all cells are means
    both = named.add_count(rows="Any").pages[0].rows
    assert [label for label, _ in both] == [
        "Ache", "Mean", "Any, n (%)", "Rash", "Mean", "Any, n (%)"
    ]  # fmt: skip


def test_n_is_the_heading_where_no_heading_has_a_text() -> None:
    table = ts.table(PEOPLE, id="id").add_count("sex")
    assert "All subjects" not in str(table) and "N=8" in str(table)
    renamed = table.column_headers({"All subjects": "Enrolled"})
    assert "Enrolled" in str(renamed) and "N=8" in str(renamed)
    assert "N=8" not in str(table.column_headers(n=False))
    many = ts.table(PEOPLE, id="id", stats_in_columns=True)
    many = many.add_count("sex", stats=["n", "%"])
    assert "N=8" in str(many) and "(N=8)" not in str(many)
    assert "N=8" not in str(many.column_headers(n=False))
    assert "8 persons" in str(many.column_headers(n_text="{n} persons"))
