"""``table.frame``: the finished table as a data frame, with the texts that print."""

from __future__ import annotations

from typing import Any

import pandas as pd
import polars as pl
import pytest
import tabreport as tr

import tabsummary as ts

PEOPLE = pd.DataFrame(
    {
        "id": range(6),
        "arm": [*"AAABBB"],
        "sex": [*"FMFMMF"],
        "site": [1, 1, 2, 2, 1, 2],
        "age": [50, 61, 70, 44, 58, 66],
    }
)


def table(data: Any = PEOPLE, **words: Any) -> Any:
    study = ts.subject_data(data, id="id", by="arm")
    return study.table(**words).add_count("sex").add_summary("age", stats="mean (sd)")


def test_the_frame_has_the_texts_of_the_printed_table() -> None:
    assert table().frame.to_numpy().tolist() == [
        ["sex, n (%)", "", ""],
        ["F", "2 (66.7)", "1 (33.3)"],
        ["M", "1 (33.3)", "2 (66.7)"],
        ["age, mean (SD)", "60.3 (10.02)", "56.0 (11.14)"],
    ]
    assert [*table().frame.columns] == ["", "A (N=3)", "B (N=3)"]


@pytest.mark.parametrize(
    "made",
    [
        table(pages="site"),
        table(row_groups="site", layout="tabular"),
        table(stats_in_columns=True),
        table().add_comparison("p-value").title("One").row_labels(header="Row"),
        table().precision(".0f").replace_text({"F": "Women"}),
        ts.concat({"Women": table(), "Men": table()}),
    ],
)
def test_it_is_the_frame_of_the_report(made: Any) -> None:
    pd.testing.assert_frame_equal(made.frame, tr.Report(made).frame)
    assert len(made.frame)


def test_polars_gives_polars() -> None:
    found = table(pl.from_pandas(PEOPLE)).frame
    assert isinstance(found, pl.DataFrame)
    assert found.rows() == [tuple(r) for r in table().frame.to_numpy().tolist()]


def test_a_change_of_the_frame_does_not_change_the_table() -> None:
    made = table()
    found = made.frame
    found.iloc[1, 1] = "99"
    assert found.iloc[1, 1] == "99"
    assert made.frame.iloc[1, 1] == "2 (66.7)"


def test_a_table_without_rows_says_what_to_add() -> None:
    with pytest.raises(ts.InputError, match="no rows yet"):
        _ = ts.subject_data(PEOPLE, id="id", by="arm").table().frame
