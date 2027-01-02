"""One word, label, for every text that names something."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd
import pytest
import tabreport as tr
from table_data import EVENTS, SUBJECTS

import tabsummary as ts
from tabsummary import InputError

SAFETY = ts.subject_data(SUBJECTS, id="id", by="arm", where={"safe": "Y"})


def ages() -> Any:
    return SAFETY.table().add_summary("age", stats="mean")


def visits(**words: Any) -> Any:
    table = SAFETY.table(EVENTS, row_groups="class", **words)
    return table.add_count("term").add_count("sev")


def said(make: Any) -> str:
    with pytest.raises((InputError, AttributeError)) as found:
        repr(make())
    return str(found.value)


@pytest.mark.parametrize(
    ("make", "right"),
    [
        (lambda: ages().column_headings({"Drug": "D"}), ".column_headers()"),
        (lambda: visits().section_headings("column"), ".row_groups()"),
        (lambda: visits().row_group_labels(), ".row_groups()"),
        (lambda: ages().stub(), ".row_labels()"),
        (lambda: ages().stubhead("Age"), ".row_labels(header="),
        (lambda: ages().cols_label(), ".column_headers()"),
        (lambda: ages().tab_spanner(), ".column_headers()"),
        (lambda: ages().header(), ".column_headers()"),
        (lambda: ages().row_labels(heading="Age"), ".row_labels(header="),
        (lambda: ages().column_headers(headings={"Drug": "D"}), "headers="),
        (lambda: visits().row_groups(place="column"), 'layout="tabular"'),
        (lambda: visits().row_groups(own_column=True), 'layout="tabular"'),
        (lambda: visits().stat_labels(own_column=True), 'layout="tabular"'),
        (lambda: ages().no_data(column_headings=False), "column_headers="),
        (lambda: ages().borders("below headings"), "below column headers"),
        (lambda: ages().add_missing(heading="Empty"), 'label="Empty"'),
    ],
)
def test_the_old_word_stops_and_shows_the_new_one(make: Any, right: str) -> None:
    assert right in said(make)


def test_the_text_above_the_row_labels_is_a_column_label() -> None:
    text = repr(ages().row_labels(header="Characteristic"))
    assert "Characteristic" in text


def test_the_text_above_the_first_column_is_its_header() -> None:
    table = SAFETY.table(layout="tabular").add_summary("age", stats="mean")
    table = table.add_count("sex")
    first = table.row_labels(header="Characteristic")
    heads = [one.split() for one in repr(first).splitlines()[:4]]
    assert ["Characteristic", "Mean"] not in heads  # no text above the last column
    assert any(one[:1] == ["Characteristic"] for one in heads)
    last = [
        [x.split() for x in repr(one).splitlines()[-4:-1]] for one in (first, table)
    ]
    assert last[0] == last[1]


@pytest.mark.parametrize("layout", ["tabular", {"class": "tabular"}])
def test_row_groups_get_a_column_of_their_own(layout: Any) -> None:
    lines = repr(visits(layout=layout)).splitlines()
    assert any(one.startswith("Allergy") and "term" in one for one in lines)
    assert not any(
        one.startswith("Allergy") and "term" in one
        for one in repr(visits()).splitlines()
    )


def test_a_row_group_of_one_row_has_its_numbers_beside_it() -> None:
    def made(**words: Any) -> Any:
        table = SAFETY.table(EVENTS, row_groups="class", **words)
        return table.add_count(rows="Any event")

    assert "Allergy" in repr(made())
    rows = [one.split() for one in repr(made(layout="tabular")).splitlines()]
    assert any(one[:1] == ["Allergy"] and len(one) > 2 for one in rows)


def test_the_column_of_empty_values_has_a_label() -> None:
    people = SUBJECTS[SUBJECTS["safe"] == "Y"]
    table = ts.table(people, id="id", columns="arm").add_summary("age", stats="mean")
    assert "Is null" in repr(table.add_missing(label="Is null"))
    assert "label of the column" in said(lambda: table.add_missing(label=""))
    message = said(lambda: table.add_missing("Drug"))
    assert "another label" in message


def test_explain_reads_the_new_label() -> None:
    table = ages().column_headers({"Drug": "New drug"})
    assert str(table.explain("age", "New drug")).startswith("age | New drug")
    assert "Write the column header too" in said(lambda: table.explain("age"))


@pytest.mark.parametrize(
    "make",
    [
        lambda: ages().explain("age", 5),
        lambda: ages().explain("age"),
        lambda: SAFETY.table(total=5),
        lambda: SAFETY.table(EVENTS).add_count("term", stats="N"),
        lambda: ts.subject_data(SUBJECTS, id="id", by=["arm", "nothing"]),
    ],
)
def test_no_message_says_heading(make: Any) -> None:
    assert "heading" not in said(make)


def test_no_help_text_says_heading() -> None:
    names = [n for n in dir(ts.Table) if not n.startswith("_")]
    helps = {f"Table.{n}": getattr(ts.Table, n).__doc__ or "" for n in names}
    helps |= {n: getattr(ts, n).__doc__ or "" for n in ts.__all__}
    helps["SubjectData.table"] = ts.SubjectData.table.__doc__ or ""
    assert [k for k, v in helps.items() if "heading" in v.lower()] == []


def changes() -> Any:
    """Two row groups in columns: "Change" stands over all values."""
    days = pd.DataFrame(
        {
            "id": [*range(8)] * 2,
            "test": ["ALT", "ALT", "AST", "AST"] * 4,
            "visit": ["Week 1"] * 8 + ["Week 2"] * 8,
            "change": range(16),
        }
    )
    people = pd.DataFrame({"id": range(8), "arm": ["Drug", "Placebo"] * 4})
    return (
        ts.subject_data(people, id="id", by="arm", labels={"change": "Change"})
        .table(
            days,
            columns="arm",
            stats_in_columns=True,
            row_groups=["test", "visit"],
            layout="tabular",
        )
        .add_summary("change", stats=["n", "mean"])
        .add_comparison("difference (ci)", reference="Placebo")
    )


def over(table: Any) -> list[list[tuple[str, int]]]:
    """The text and the width of each header, line by line."""
    lines = tr.Report(table)._ready()[0].pages()[0].header
    return [
        [("".join(p.text for p in cell.text), cell.columns) for cell in line.cells]
        for line in lines
    ]


def test_a_new_name_for_a_treatment_stays_below_the_header_over_all_columns():
    own = {"Drug": "My drug", "difference (ci)": "Difference"}
    for table in (changes(), changes().column_headers(own)):
        assert over(table)[0] == [("", 2), ("Change", 4), ("", 1)]


def test_the_header_over_all_values_gets_a_new_name() -> None:
    table = changes().column_headers({"Change": "Change from baseline"})
    assert over(table)[0] == [("", 2), ("Change from baseline", 4), ("", 1)]
    assert over(table)[1:] == over(changes())[1:]


@pytest.mark.parametrize(
    ("calls", "top"),
    [
        ([{"Both": ["Drug", "Placebo"]}], "Change"),
        ([{"Change": "New", "Both": ["Drug", "Placebo"]}], "New"),
        ([{"Change": "New"}, {"Both": ["Drug", "Placebo"]}], "New"),
        ([{"Both": ["Drug", "Placebo"]}, {"Change": "New"}], "New"),
        ([{"Change": {"Both": ["Drug", "Placebo"]}}], "Change"),
    ],
)
def test_a_header_over_treatments_stands_below_the_header_over_all_values(
    calls: list[Any], top: str
) -> None:
    table = changes()
    for one in calls:
        table = table.column_headers(one)
    first, second, third, *_ = over(table)
    assert first[:2] == [("", 2), (top, 4)]
    assert ("Both", 4) in second
    arms = [text.split("\n")[0] for text, n in third if text and n == 2]
    assert arms == ["Drug", "Placebo"]


def test_a_treatment_below_several_headers_gets_its_new_name_in_each() -> None:
    table = SAFETY.table(
        EVENTS, columns=["sev", "arm"], per_subject={"sev": "each"}
    ).add_count("term")
    plain = [text for text, _ in over(table)[1]]
    new = [text for text, _ in over(table.column_headers({"Drug": "My\ndrug"}))[1]]
    assert sum(text.startswith("Drug") for text in plain) > 1
    assert new == [re.sub("^Drug", "My\ndrug", text) for text in plain]
    assert over(table)[0] == over(table.column_headers({"Drug": "My\ndrug"}))[0]
