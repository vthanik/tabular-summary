"""``.add_denominator()``: the number that is 100 %, in a column of its own.

All numbers are counted by hand from the small data in `table_data`. Start of the grade:
0 for S01, S02, S04 | S05, S06, S08, and 1 for S03 | S07.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import pytest
from table_data import (
    EVENTS,
    SEVERITY,
    SHIFT,
    VISITS,
    InputError,
    cell,
    content,
    heading,
    only_page,
    row,
    safety,
    share_of,
    stops,
)

import tabsummary as ts


def shift(**words: Any) -> Any:
    said = {"columns": "worst", "pages": "arm", "denominator_by": "base", **words}
    return safety().table(SHIFT, **said).add_count("base")


def names(table: Any) -> list[tuple[str, ...]]:
    """The names above each column, without empty ones."""
    return [
        tuple(x for x in heading(c) if x and not x.startswith("N="))
        for c in only_page(table).columns
    ]


# ---- what it prints


def test_without_the_step_no_column_says_what_100_percent_is() -> None:
    first, second = shift().pages
    assert [heading(c)[-1] for c in first.columns] == ["0", "1", "2"]
    assert row(first, "0") == ["1 (33.3)", "1 (33.3)", "1 (33.3)"]
    assert row(second, "0") == ["2 (66.7)", "1 (33.3)", "0"]
    assert any("100 % is the subjects with" in one for one in first.notes)


def test_the_column_has_the_number_that_is_100_percent() -> None:
    first, second = shift().add_denominator().pages
    assert [heading(c)[-1] for c in first.columns] == ["N", "0", "1", "2"]
    assert row(first, "0") == ["3", "1 (33.3)", "1 (33.3)", "1 (33.3)"]
    assert row(first, "1") == ["1", "0", "1 (100)", "0"]
    assert row(second, "0") == ["3", "2 (66.7)", "1 (33.3)", "0"]
    assert row(second, "1") == ["1", "0", "0", "1 (100)"]


def test_the_note_stays_and_the_other_cells_too() -> None:
    bare, made = (only_page(t) for t in (_beside(), _beside().add_denominator()))
    assert made.notes == bare.notes
    kept = [i for i, c in enumerate(made.columns) if heading(c)[-1] != "N"]
    assert [[c[i] for i in kept] for _, c in made.rows] == [c for _, c in bare.rows]


def _beside() -> Any:
    return shift(columns=["arm", "worst"], pages=None)


def test_another_label() -> None:
    page = shift().add_denominator(label="Patients").pages[0]
    assert cell(page, "0", "Patients") == "3"
    assert content(shift().add_denominator("Patients")) == content(
        shift().add_denominator(label="Patients")
    )


def test_the_step_can_stand_anywhere() -> None:
    early = safety().table(SHIFT, columns="worst", pages="arm", denominator_by="base")
    early = early.add_denominator().add_count("base")
    assert content(early) == content(shift().add_denominator())


# ---- treatments beside each other


def test_each_treatment_has_its_own_number() -> None:
    table = _beside().add_denominator()
    assert names(table) == [
        (arm, x) for arm in ("Placebo", "Drug") for x in ("N", "0", "1", "2")
    ]
    assert row(only_page(table), "0") == [
        "3", "1 (33.3)", "1 (33.3)", "1 (33.3)", "3", "2 (66.7)", "1 (33.3)", "0",
    ]  # fmt: skip


def test_subjects_with_a_record() -> None:
    """S09 has no adverse event. Rash: S01 | S05 S08."""
    table = safety().table(EVENTS, denominator="with_record").add_count("term")
    page = only_page(table.add_denominator())
    assert names(table.add_denominator()) == [
        ("Placebo", "N"), ("Placebo",), ("Drug", "N"), ("Drug",),
    ]  # fmt: skip
    assert row(page, "Rash") == ["4", "1 (25.0)", "4", "2 (50.0)"]


def test_subjects_with_a_value() -> None:
    """S04 has no race."""
    table = safety().table(denominator="with_value").add_count("race")
    page = only_page(table.add_denominator())
    assert row(page, "White") == ["3", "2 (66.7)", "5", "3 (60.0)"]
    assert "N=4" in str(table.add_denominator())  # N of the treatment stays


def test_each_visit_has_its_own_number() -> None:
    """S04 and S09 did not come at week 10."""
    weight = {"param": "Weight"}
    table = safety().table(VISITS, columns=["arm", "visit"], where=weight,
                           per_subject={"visit": "each"})  # fmt: skip
    table = table.add_count(
        rows={"Above 65": {"value": ">65"}}, denominator="with_value"
    )
    page = only_page(table.add_denominator())
    assert row(page, "Above 65") == [
        "4", "2 (50.0)", "3", "1 (33.3)", "5", "4 (80.0)", "4", "3 (75.0)",
    ]  # fmt: skip


def test_the_total_of_a_row() -> None:
    """Five women, two of them with Placebo."""
    table = safety().table(denominator="row_total").add_count("sex").add_denominator()
    assert names(table) == [("N",), ("Placebo",), ("Drug",)]
    assert row(only_page(table), "F") == ["5", "2 (40.0)", "3 (60.0)"]
    assert row(only_page(table), "M") == ["4", "2 (50.0)", "2 (50.0)"]
    assert "N=9" not in str(table)


def test_the_total_of_a_row_in_each_treatment() -> None:
    table = safety().table(columns=["arm", "sex"], denominator="row_total")
    page = only_page(table.add_count("region").add_denominator())
    # Europe: S01 S02 | S05 S07 S08, and S07 is a woman
    assert row(page, "Europe") == ["2", "2 (100)", "0", "3", "2 (66.7)", "1 (33.3)"]


def test_the_treatment_is_100_percent_for_its_women_and_men() -> None:
    table = safety().table(columns=["arm", "sex"], denominator_by="arm")
    page = only_page(table.add_count("region").add_denominator())
    assert row(page, "Europe") == ["4", "2 (50.0)", "0", "5", "2 (40.0)", "1 (20.0)"]


def test_the_treatment_of_the_section_has_one_number_for_all_columns() -> None:
    """Women and men share the 100 % of their treatment."""
    table = safety().table(columns="sex", row_groups="arm", denominator_by="arm")
    table = table.add_count("region").add_denominator()
    assert [x[-1] for x in names(table)] == ["N", "F", "M"]
    found = [cells for _, cells in only_page(table).rows if cells[0]]
    assert ["4", "2 (50.0)", "0"] in found and ["5", "2 (40.0)", "1 (20.0)"] in found


def test_a_statistic_in_each_column() -> None:
    table = safety().table(
        EVENTS, columns="arm", stats_in_columns=True, denominator="with_record"
    )
    table = table.add_count("term", stats=["n", "%"]).add_denominator()
    assert names(table) == [
        (arm, x) for arm in ("Placebo", "Drug") for x in ("N", "n", "%")
    ]
    assert row(only_page(table), "Rash") == ["4", "1", "25.0", "4", "2", "50.0"]


def test_a_table_without_treatments() -> None:
    table = ts.table(EVENTS, id="id", columns="grade", denominator_by="class")
    table = table.add_count("class", per_subject={"grade": "highest"})
    # Allergy: S01 (3), S02 (1), S03 (1), S05 (2), S08 (1)
    page = only_page(table.add_denominator())
    assert row(page, "Allergy") == ["5", "3 (60.0)", "1 (20.0)", "1 (20.0)"]


def test_only_subjects_at_risk() -> None:
    """Only the two women of Placebo and the three of Drug can have a rash."""
    table = (
        safety()
        .table(EVENTS)
        .add_count("term", at_risk={"Rash": {"sex": "F"}}, where={"class": "Allergy"})
    )
    page = only_page(table.add_denominator())
    assert row(page, "Rash") == ["2", "1 (50.0)", "3", "1 (33.3)"]
    assert row(page, "Itching") == ["4", "2 (50.0)", "5", "0"]


# ---- rows without a percentage


def test_rows_without_a_percentage_have_an_empty_cell() -> None:
    table = safety().table(denominator="with_value").add_summary("age", stats="mean")
    table = table.add_count("race").add_count(rows="Everybody", stats="n")
    page = only_page(table.add_denominator())
    assert row(page, "age") == ["", "69.0", "", "66.0"]
    assert row(page, "Everybody") == ["", "4", "", "5"]
    assert row(page, "Asian") == ["3", "1 (33.3)", "5", "2 (40.0)"]


def test_rows_with_100_percent_of_all_have_their_number_too() -> None:
    table = safety().table(EVENTS).add_count(rows="Any event")
    table = table.add_count("term", denominator="with_record")
    page = only_page(table.add_denominator())
    assert row(page, "Any event") == ["4", "4 (100)", "5", "4 (80.0)"]
    assert row(page, "Rash") == ["4", "1 (25.0)", "4", "2 (50.0)"]


def test_statistics_below_each_other_say_it_once() -> None:
    table = (
        safety()
        .table(denominator="with_value")
        .add_count("race", stats=["n", "% (ci)"])
    )
    page = only_page(table.add_denominator())
    found = [c[0] for _, c in page.rows if any(c)]
    assert found == ["", "3"] * 2


# ---- the same number as in the cells


COLUMNS: list[Any] = [
    "arm", "sex", ["arm", "sex"], ["sex", "arm"], ["arm", "sev"], ["sev", "arm"], "sev",
    ["arm", "sev", "sex"], ["arm", "sex", "sev"], ["region", "arm"],
]  # fmt: skip
BASES = [
    "with_record", "with_value", "row_total", "class", "sex", "arm", "sev", "region",
]  # fmt: skip
WORDS: list[dict[str, Any]] = [
    {}, {"total": True}, {"row_groups": "region"}, {"row_groups": "arm"},
    {"row_groups": "class"},
]  # fmt: skip


def _made(columns: Any, of: Any, words: Any) -> Any:
    """The table, or nothing if the package says that this 100 % has no meaning."""
    try:
        table = safety().table(
            EVENTS,
            columns=columns,
            **share_of(of),
            per_subject={"sev": SEVERITY},
            **words,
        )
        row_of = "term" if words.get("row_groups") == "class" else "class"
        table = table.add_count(row_of, stats="n/N (%)", label=False)
        table = table.add_count(rows="Any", stats="n/N (%)")
        _ = table.pages
    except InputError:
        return None
    return table


@pytest.mark.parametrize("words", WORDS, ids=str)
def test_it_is_the_n_of_every_cell_beside_it(words: Any) -> None:
    """``n/N (%)`` prints the number in each cell, so both must agree."""
    tables = 0
    for columns in COLUMNS:
        for of in BASES:
            if (table := _made(columns, of, words)) is not None:
                _same_number(only_page(table.add_denominator(label="100 %")))
                tables += 1
    assert tables > 8


def _same_number(page: Any) -> None:
    cells_with_n = 0
    for _, cells in page.rows:
        whole = ""
        for column, text in zip(page.columns, cells, strict=True):
            if heading(column)[-1] == "100 %":
                whole = text
            elif "/" in text:
                assert text.split("/")[1].split(" ")[0] == whole, str(page)
                cells_with_n += 1
    assert cells_with_n > 1


# ---- names of columns


def test_a_value_n_of_the_data() -> None:
    """ "N" for normal is a value too."""
    data = SHIFT.assign(worst=["N", "H", "H", "N", "N", "H", "N", "N"])
    table = safety().table(data, columns="worst", pages="arm", denominator_by="base")
    table = table.add_count("base")
    first = table.add_denominator().pages[0]
    assert [heading(c)[-1] for c in first.columns] == ["100 % (N)", "H", "N"]
    stops(lambda: table.add_denominator(label="H"), "add_denominator", "another label")


def test_explain_and_the_look_find_it() -> None:
    table = safety().table(EVENTS, denominator="with_record").add_count("term")
    table = table.add_denominator()
    text = str(table.explain("Rash", "Placebo > N"))
    assert "4 subjects" in text and "with a record" in text
    assert "1 (25.0)" in str(table.explain("Rash", "Placebo"))
    assert "New" in str(table.column_headers({"Placebo > N": "New"}))


def test_a_comparison_finds_its_treatments() -> None:
    table = safety().table(EVENTS, denominator="with_record").add_count("term")
    bare = table.add_comparison("difference (ci)", reference="Placebo")
    made = table.add_denominator().add_comparison(
        "difference (ci)", reference="Placebo"
    )
    own = [cells[-1] for _, cells in only_page(made).rows]
    assert own == [cells[-1] for _, cells in only_page(bare).rows]


def test_the_empty_values_stand_before_it() -> None:
    table = safety().table(denominator="with_value").add_count("race")
    page = only_page(table.add_denominator().add_missing())
    assert heading(page.columns[0])[-1] == "Missing"
    assert row(page, "White")[1:3] == ["3", "2 (66.7)"]


# ---- where it stops


def test_100_percent_is_n_already() -> None:
    table = safety().table().add_count("sex")
    stops(table.add_denominator, r"add_denominator\(\)", r"N=4", "Leave it out")


def test_no_row_has_a_percentage() -> None:
    table = safety().table().add_summary("age")
    stops(table.add_denominator, r"add_denominator\(\)", "no percentage")
    one = safety().table(denominator_by="sex").add_count("sex", stats="n")
    stops(one.add_denominator, "no percentage")


def test_only_once() -> None:
    table = shift().add_denominator()
    stops(table.add_denominator, "already")


@pytest.mark.parametrize("label", ["", " ", 5, True])
def test_the_label_is_text(label: Any) -> None:
    stops(lambda: shift().add_denominator(label=label), 'label="Patients"')


def test_finished_numbers_have_none() -> None:
    frame = pd.DataFrame({"label": ["a"], "mean": [1.5]})
    table = ts.table().add_numbers(frame, rows="label", stats="{mean}")
    stops(table.add_denominator, r"add_denominator\(\)")


def test_it_belongs_to_the_whole_table() -> None:
    one = shift()
    stops(lambda: ts.concat({"A": one.add_denominator()}), r"has \.add_denominator\(\)")
    made = ts.concat({"A": one, "B": one}).add_denominator()
    assert [c[0] for _, c in made.pages[0].rows if any(c)] == ["3", "1"] * 2
