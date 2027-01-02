"""``weight="count"``: the same table as from data whose rows pandas repeated."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import polars as pl
import pyarrow as pa
import pytest
from table_data import only_page, stops

import tabsummary as ts

RNG = np.random.default_rng(8)
COUNTS = pd.DataFrame(
    [
        (arm, sex, answer, age)
        for arm in "AB" for sex in "FM" for answer in ("Yes", "No") for age in (40, 65)
    ],
    columns=["arm", "sex", "answer", "age"],
)  # fmt: skip
COUNTS["count"] = RNG.integers(0, 9, len(COUNTS))
LONG = COUNTS.loc[COUNTS.index.repeat(COUNTS["count"])].drop(columns="count")
LONG = LONG.reset_index(drop=True)


def made(data: Any, **words: Any) -> Any:
    if "weight" not in words:
        words["one_row_per_subject"] = True
    return ts.table(data, columns="arm", **words)


def steps(table: Any) -> Any:
    return (
        table.add_count("answer", "sex", stats="n/N (%)")
        .add_summary("age", stats=["n", "mean (sd)", "median", "mean (ci)"])
        .add_count(rows={"Old women": {"sex": "F", "age": ">60"}}, stats="% (ci)")
        .add_comparison("difference (ci)", "p-value", reference="A")
    )


def rows(table: Any) -> Any:
    return only_page(table).rows


def test_every_number_is_that_of_the_repeated_rows() -> None:
    assert rows(steps(made(COUNTS, weight="count"))) == rows(steps(made(LONG)))
    shown = only_page(made(COUNTS, weight="count").add_count("sex"))
    size = [COUNTS[COUNTS.arm == arm]["count"].sum() for arm in "AB"]
    assert all(f"N={n}" in str(shown.columns) for n in size)


def test_by_hand() -> None:
    data = pd.DataFrame({"arm": list("AABB"), "sex": list("FMFM"), "n": [3, 1, 2, 6]})
    shown = rows(made(data, weight="n").add_count("sex"))
    assert [cells for _, cells in shown] == [
        ["3 (75.0)", "2 (25.0)"],
        ["1 (25.0)", "6 (75.0)"],
    ]


@pytest.mark.parametrize("kind", [pl.from_pandas, pa.Table.from_pandas])
def test_other_data_frames(kind: Any) -> None:
    table = made(kind(COUNTS), weight="count")
    assert rows(steps(table)) == rows(steps(made(LONG)))


def test_a_value_with_a_count_of_0_keeps_its_row_and_column() -> None:
    data = pd.DataFrame(
        {
            "arm": ["A", "A", "A", "B", "C"],
            "answer": ["Yes", "No", "Perhaps", "Yes", "No"],
            "count": [5, 1, 0, 4, 0],
        }
    )
    page = only_page(made(data, weight="count").add_count("answer", stats="n"))
    assert page.rows == [
        ("No", ["1", "0", "0"]),
        ("Perhaps", ["0", "0", "0"]),
        ("Yes", ["5", "4", "0"]),
    ]
    by_size = made(data, weight="count").add_count(
        "answer", stats="n", sort="frequency"
    )
    assert [label for label, _ in rows(by_size)] == ["Yes", "No", "Perhaps"]


def test_sorting_goes_on_below_a_class() -> None:
    data = pd.DataFrame(
        {
            "arm": ["A"] * 4,
            "class": ["Skin"] * 4,
            "term": ["Acne", "Boil", "Rash", "Wart"],
            "count": [1, 0, 7, 3],
        }
    )
    table = made(data, weight="count").add_count(
        "term", inside="class", sort="frequency", stats="n"
    )
    shown = [label.strip() for label, _ in rows(table)]
    assert shown == ["Skin", "Rash", "Wart", "Acne"]


def test_a_term_with_a_count_of_0_below_a_class_stands_in_the_note() -> None:
    data = pd.DataFrame(
        {
            "class": ["Skin", "Skin", "Heart", "Heart"],
            "term": ["Acne", "Boil", "Block", "Flutter"],
            "count": [1, 0, 7, 3],
        }
    )
    table = ts.table(data, weight="count")
    shown = rows(table.add_count("term", inside="class", stats="n"))
    assert [(label.strip(), *cells) for label, cells in shown] == [
        ("Heart", "10"), ("Block", "7"), ("Flutter", "3"),
        ("Skin", "1"), ("Acne", "1"),
    ]  # fmt: skip
    notes = " ".join(only_page(table.add_count("term", inside="class")).notes)
    assert "Only rows with a count of 0 have term Boil." in notes


def test_the_note_is_there_in_joined_tables_and_on_each_page() -> None:
    table = made(COUNTS, weight="count")
    for one in (table.add_count("sex"), made(COUNTS, weight="count", pages="sex")):
        pages = one.add_count("answer").pages
        assert all("are counted already" in " ".join(page.notes) for page in pages)


def test_a_number_with_a_count_of_0_keeps_its_row_and_column_too() -> None:
    data = pd.DataFrame({"grade": [1, 2, 3], "age": [41, 52, 63], "count": [4, 2, 0]})
    table = ts.table(data, weight="count")
    page = only_page(table.add_count("grade"))
    assert page.rows == [("1", ["4 (66.7)"]), ("2", ["2 (33.3)"]), ("3", ["0"])]
    assert any("Only rows with a count of 0 have grade 3." in x for x in page.notes)
    page = only_page(made(data.rename(columns={"grade": "arm"}), weight="count")
                     .add_count(rows="All", stats="n"))  # fmt: skip
    assert page.rows == [("All", ["4", "2", "0"])]
    # It is still a number: .add_all() calculates with the age, and counts no value.
    ages = pd.DataFrame({"age": [41, 52, 63, 70], "count": [4, 2, 1, 0]})
    assert "Mean (SD)" in str(ts.table(ages, weight="count").add_all())


def test_the_note_names_no_values_of_a_measurement() -> None:
    data = pd.DataFrame(
        {
            "sex": ["F", "M", "F"],
            "age": [41, 52, 63],
            "count": [4, 2, 0],
            "x": [1, 2, 3],
        }
    )
    table = ts.table(data, weight="count")
    page = only_page(table.add_count("sex").add_summary("age"))
    assert page.notes[0].endswith("3 rows stand for 6 subjects (count).")
    page = only_page(table.add_count("sex").add_summary("age").add_count("x"))
    assert page.notes[0].endswith("Only rows with a count of 0 have x 3.")


@pytest.mark.parametrize("kind", [lambda x: x, pl.from_pandas, pa.Table.from_pandas])
@pytest.mark.parametrize(
    "where",
    [
        {"sex": "F"},
        {"age": ">=50"},
        {"age": ">=50, <70"},
        {"age": [40]},
        {"answer": "!=No"},
        {"sex": ["F", "M"], "answer": "Yes"},
    ],
)
def test_where_shows_the_line_that_filters_the_data(kind: Any, where: Any) -> None:
    data = kind(COUNTS)
    with pytest.raises(ts.InputError) as found:
        made(data, weight="count", where=where).add_count("sex")
    said = str(found.value)
    assert "filter the data frame first" in said and "subject_data" not in said
    line = said.partition(": data = ")[2].partition(". ")[0]
    words = {"data": data, "pl": pl, "pc": pa.compute}
    clean = LONG
    for name, want in where.items():
        rule = {"!=No": clean[name] != "No", ">=50": clean.age >= 50,
                ">=50, <70": (clean.age >= 50) & (clean.age < 70)}  # fmt: skip
        own = want if isinstance(want, list) else [want]
        clean = clean[rule[want] if str(want) in rule else clean[name].isin(own)]
    shown = made(eval(line, words), weight="count").add_count("sex", stats="n/N")
    assert [x for x in rows(shown) if x[1] != ["0/0", "0/0"]]
    want = made(clean).add_count("sex", stats="n/N")
    assert [x for x in rows(shown) if x in rows(want)] == rows(want)


def test_where_without_a_short_line_says_it_in_words() -> None:
    days = COUNTS.assign(day=pd.Timestamp("2024-01-31"))
    days.loc[0, "day"] = pd.Timestamp("2024-02-01")
    stops(
        lambda: made(days, weight="count", where={"day": "<2024-02-01"}),
        "filter the data frame first", "where= in add_count",
    )  # fmt: skip


def test_too_many_persons_stop() -> None:
    data = pd.DataFrame({"arm": ["A", "B"], "cured": ["Y", "N"], "count": 30_000_000})
    stops(
        lambda: made(data, weight="count").add_count("cured"),
        "weight=: count stands for 60,000,000 persons",
        "add_numbers",
    )


def test_the_note() -> None:
    table = made(COUNTS, weight="count", labels={"count": "Patients"})
    total = COUNTS["count"].sum()
    assert (
        f"The data are counted already: 16 rows stand for {total} subjects (Patients)."
    ) in only_page(table.add_count("sex")).notes[0]


def test_codes_for_missing_come_first() -> None:
    short = made(COUNTS, weight="count", na_values={"sex": ["M"]}).add_count("sex")
    clean = LONG.assign(sex=LONG.sex.replace("M", None))
    assert rows(short) == rows(made(clean).add_count("sex"))
    gone = int((LONG.sex == "M").sum())
    assert f"sex: {gone} values count as missing (M)." in only_page(short).notes


@pytest.mark.parametrize(
    ("count", "words"),
    [
        ([1, 2.5], ["holds 2.5", "whole number"]),
        ([1, -2], ["holds -2", "whole number"]),
        ([1, None], ["is empty in 1 row", "or 0"]),
        (["1", "2"], ["holds '1'"]),
        ([True, False], ["holds True"]),
    ],
)
def test_other_weights_stop(count: Any, words: list[str]) -> None:
    data = pd.DataFrame({"arm": ["A", "B"], "count": count})
    stops(lambda: made(data, weight="count"), "weight=", *words)


def test_it_needs_rows_that_are_no_subjects() -> None:
    data = COUNTS.assign(id=range(len(COUNTS)))
    stops(
        lambda: ts.table(data, id="id", columns="arm", weight="count"),
        "weight=", "id=",
    )  # fmt: skip
    stops(lambda: made(COUNTS, weight="counts"), "weight=", "Did you mean 'count'")
    stops(lambda: ts.table(weight="count"), "weight=")


def test_the_column_is_used_up() -> None:
    stops(
        lambda: made(COUNTS, weight="count").add_summary("count"),
        "count", "weight=",
    )  # fmt: skip
    shown = made(COUNTS, weight="count").add_all()
    assert not any("count" in label for label, _ in rows(shown))
