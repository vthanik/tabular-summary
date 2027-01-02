"""A step says itself which data, which records and which sections it uses.

The numbers are counted by hand from the lists in ``table_data.py``, and the ones with
``id=`` from ``CHANGES``:

    Any event  S01 S02 S03 S04 | S05 S06 S07 S08
    Serious    S01 | S06
    Week 10    S01 S02 S03 | S05 S06 S07 S08
"""

from typing import Any

import pandas as pd
from table_data import (
    EVENTS,
    SEVERITY,
    VISITS,
    labels,
    only_page,
    row,
    rows,
    safety,
    stops,
)

import tabsummary as ts

ANY = "Any event"
TEAE = {"teae": "Y"}
SERIOUS = {"serious": "Y"}
CHANGES = pd.DataFrame(
    {
        "id": ["S01", "S01", "S02", "S05", "S05", "S05", "S06"],
        "number": [1, 2, 1, 1, 2, 3, 1],
        "reason": ["Event", "Visit", "Event", "Event", "Event", "Visit", "Visit"],
    }
)


def events(**words: Any) -> Any:
    return safety().table(EVENTS, **words)


# ---- the word holds for its step only


def test_where_holds_for_one_step() -> None:
    table = events().add_count(rows="Serious", where=SERIOUS).add_count(rows=ANY)
    assert only_page(table).rows == [
        ("Serious", ["1 (25.0)", "1 (20.0)"]), (ANY, ["4 (100)", "4 (80.0)"]),
    ]  # fmt: skip


def test_data_hold_for_one_step_and_the_next_one_has_those_of_the_table() -> None:
    week = {"visit": "Week 10"}
    table = events().add_count(rows="Visit at week 10", data=VISITS, where=week)
    page = only_page(table.add_count(rows=ANY))
    assert row(page, "Visit at week 10") == ["3 (75.0)", "4 (80.0)"]
    assert row(page, ANY) == ["4 (100)", "4 (80.0)"]


def test_data_bring_no_filter_of_the_table() -> None:
    """Without S04, whose event is not treatment-emergent. The visits count all."""
    table = events(where=TEAE).add_count(rows=ANY)
    page = only_page(table.add_count(rows="Any visit", data=VISITS))
    assert row(page, ANY) == ["3 (75.0)", "4 (80.0)"]
    assert row(page, "Any visit") == ["4 (100)", "5 (100)"]


def test_the_filter_column_in_other_data_asks_what_is_meant() -> None:
    table, other = events(where=TEAE), EVENTS.copy()
    stops(
        lambda: table.add_count(rows=ANY, data=other),
        r"add_count\(\)", "filter teae", r'where=\{"teae": "Y"\}', r"where=\{\}",
    )  # fmt: skip
    every = only_page(table.add_count(rows=ANY, data=other, where={}))
    assert row(every, ANY) == ["4 (100)", "4 (80.0)"]
    own = only_page(table.add_count(rows=ANY, data=other, where=TEAE))
    assert row(own, ANY) == ["3 (75.0)", "4 (80.0)"]


def test_the_rule_for_each_subject_replaces_that_of_the_same_column() -> None:
    """S01 has grades 1 2 3, S03 1 1, S05 2 1, S07 2 2. The table takes the highest."""
    table = events(per_subject={"grade": "highest"})
    table = table.add_count("grade", stats="n")
    low = table.add_count("grade", stats="n", per_subject={"grade": "lowest"})
    page = only_page(low.add_count("grade", stats="n"))
    highest = [["2", "1"], ["1", "2"], ["1", "1"]]
    lowest = [["3", "2"], ["1", "1"], ["0", "1"]]
    assert [cells for label, cells in page.rows if label in "123"] == [
        *highest, *lowest, *highest,
    ]  # fmt: skip


def test_a_step_can_choose_by_another_column_than_the_table() -> None:
    table = events(per_subject={"grade": "highest"}).add_count("grade", stats="n")
    page = only_page(table.add_count("sev", stats="n", per_subject={"sev": SEVERITY}))
    assert row(page, "MILD") == ["2", "1"] and row(page, "SEVERE") == ["1", "1"]


def test_sections_of_a_step() -> None:
    table = events().add_count(rows=ANY)
    table = table.add_count(rows="Related", where={"related": "RELATED"},
                            row_groups="class")  # fmt: skip
    page = only_page(table)
    # Allergy: S01 | S05 S08. Nervous system: S01 | S07.
    assert page.rows == [
        (ANY, ["4 (100)", "4 (80.0)"]),
        ("Allergy", ["", ""]), ("Related", ["1 (25.0)", "2 (40.0)"]),
        ("Nervous system", ["", ""]), ("Related", ["1 (25.0)", "1 (20.0)"]),
    ]  # fmt: skip


def test_a_step_without_the_sections_of_the_table() -> None:
    table = events(row_groups="class").add_count("term", stats="n")
    page = only_page(table.add_count(rows=ANY, stats="n", row_groups=[]))
    assert page.rows[-1] == (ANY, ["4", "4"]) and labels(page)[0] == "Allergy"


def test_other_data_without_the_sections_of_the_table_stop() -> None:
    table = events(row_groups="class")
    stops(lambda: table.add_count(rows="Any visit", data=VISITS), r"row_groups=\[\]")


def test_steps_with_the_same_sections_stand_in_them_together() -> None:
    """The heading of a section prints once, also if a step has data of its own."""
    other = EVENTS[EVENTS["serious"] == "Y"]
    table = events(row_groups="class").add_count(rows=ANY, stats="n")
    table = table.add_count(rows="Serious", data=other, stats="n")
    page = only_page(table.add_count(rows="Mild", where={"sev": "MILD"}, stats="n"))
    # Nervous system, mild: S03 | S05. Allergy, mild: S01 S02 S03 | S08.
    assert page.rows == [
        ("Allergy", ["", ""]), (ANY, ["3", "2"]), ("Serious", ["1", "0"]),
        ("Mild", ["3", "1"]),
        ("Nervous system", ["", ""]), (ANY, ["3", "3"]), ("Serious", ["0", "1"]),
        ("Mild", ["1", "1"]),
    ]  # fmt: skip


def test_statistics_rates_survival_and_models_have_the_words_too() -> None:
    week = {"param": "Weight", "visit": "Week 10"}
    table = safety().table()
    page = only_page(table.add_summary("value", data=VISITS, where=week, stats="mean"))
    assert page.rows[0][1] == ["70.0", "74.3"]  # 210 / 3 and 297 / 4
    time = {"count": "events", "time": "age", "time_unit": "days", "stats": "events"}
    page = only_page(table.add_rate(rows=ANY, data=EVENTS, where=SERIOUS, **time))
    assert page.rows[0][1] == ["1", "1"]
    died = EVENTS.drop_duplicates("id").assign(days=range(10, 110, 10)[:9])
    words: Any = {"time": "days", "time_unit": "days", "event": {"sev": "MILD"}}
    words |= {"stats": "events (%)", "where": {"id": "!=S02"}}
    page = only_page(table.add_survival(data=died, **words))
    # The first event is mild of S01 S03 | S08, and S02 is left out
    assert [cells[0][0] + cells[1][0] for _, cells in page.rows] == ["21"]


def test_a_model_of_some_subjects() -> None:
    table = (
        safety()
        .table()
        .add_model(
            "linear",
            value="weight",
            predictors="age",
            classes=[],
            where={"sex": "F"},
            stats="n",
        )
    )
    assert only_page(table).rows == [("age", ["5"])]  # S01 S02 S05 S06 S07


def test_finished_numbers_in_their_own_sections() -> None:
    own = pd.DataFrame({"label": "AUC", "arm": ["Placebo", "Drug"], "auc": [1, 2]})
    table = events(row_groups="class").add_count(rows=ANY, stats="n")
    words: Any = {"rows": "label", "columns": "arm", "stats": "{auc:.1f}"}
    stops(lambda: table.add_numbers(own, **words), "class")
    page = only_page(table.add_numbers(own, row_groups=[], **words))
    assert page.rows[-1] == ("AUC", ["1.0", "2.0"])


# ---- id=


def test_a_step_that_counts_events_has_their_number_beside_its_label() -> None:
    table = (
        safety().table().add_count("reason", label="Changes", data=CHANGES, id="number")
    )
    page = only_page(table)
    assert page.rows == [
        ("Changes", ["(N=3)", "(N=4)"]),
        ("Event", ["2 (66.7)", "2 (50.0)"]),
        ("Visit", ["1 (33.3)", "2 (50.0)"]),
    ]
    assert page.columns == [("Placebo\nN=4",), ("Drug\nN=5",)]


def test_where_chooses_the_events_that_are_100_percent() -> None:
    table = safety().table().add_count(
        label="Changes", data=CHANGES, count_rows=True, where={"reason": "Event"},
        rows={"First one": {"number": 1}},
    )  # fmt: skip
    assert only_page(table).rows == [
        ("Changes", ["(N=2)", "(N=2)"]), ("First one", ["2 (100)", "1 (50.0)"]),
    ]  # fmt: skip


def test_the_number_of_events_needs_a_label() -> None:
    table = safety().table()
    words: Any = {"data": CHANGES, "count_rows": True}
    stops(lambda: table.add_count("reason", **words), "id=", r'label="')
    stops(lambda: table.add_count("reason", label=False, **words), r'label="')


def test_several_steps_below_one_line_count_the_same_events() -> None:
    words: Any = {"data": CHANGES, "id": "number"}
    table = safety().table().add_count("reason", label=False, **words)
    table = table.add_summary("number", stats="n", **words)
    page = only_page(ts.concat({"Changes": table}))
    assert page.rows[0] == ("Changes", ["(N=3)", "(N=4)"])
    assert rows(page, "Changes") == [["(N=3)", "(N=4)"]]
    assert page.rows[-1][1] == ["3", "4"]
    other = table.add_count(rows=ANY, data=EVENTS)
    stops(lambda: ts.concat({"Changes": other}), "'Changes'", "id=", "two blocks")


# ---- where= comes before per_subject=


def test_the_choice_looks_only_at_the_records_that_where_leaves() -> None:
    """One subject: a mild headache and a severe nausea."""
    people = pd.DataFrame({"id": [1, 2]})
    felt = pd.DataFrame({
        "id": [1, 1], "term": ["Headache", "Nausea"], "sev": ["MILD", "SEVERE"]
    })  # fmt: skip
    rule: Any = {"sev": ["MILD", "SEVERE"]}
    study = ts.subject_data(people, id="id")
    table = study.table(felt, per_subject=rule)
    page = only_page(table.add_count("sev", where={"term": "Headache"}, stats="n"))
    assert page.rows == [("MILD", ["1"])]
    own = study.table(felt).add_count(
        "sev", where={"term": "Headache"}, stats="n", per_subject=rule
    )
    assert only_page(own).rows == page.rows


def test_a_serious_mild_event_beside_a_severe_one_that_is_not_serious() -> None:
    people = pd.DataFrame({"id": [1, 2]})
    felt = pd.DataFrame({
        "id": [1, 1], "serious": ["N", "Y"], "sev": ["SEVERE", "MILD"]
    })  # fmt: skip
    rule: Any = {"sev": ["MILD", "SEVERE"]}
    table = ts.subject_data(people, id="id").table(felt, per_subject=rule)
    page = only_page(table.add_count("sev", where=SERIOUS, stats="n"))
    assert page.rows == [("MILD", ["1"])]


def test_where_on_the_chosen_column_itself_comes_first_too() -> None:
    """S01 has grades 1 2 3. Of those below 3, the highest is 2."""
    table = events(per_subject={"grade": "highest"})
    page = only_page(table.add_count("grade", where={"grade": "<3"}, stats="n"))
    other = events(per_subject={"grade": "highest"}, where={"grade": "<3"})
    assert page.rows == only_page(other.add_count("grade", stats="n")).rows
    assert row(page, "2")[0] == str(
        int(row(only_page(table.add_count("grade", stats="n")), "2")[0]) + 1
    )
    # The condition of one row comes after the choice: S01 has grade 3.
    last = table.add_count(rows={"Grade 2": {"grade": 2}}, stats="n")
    assert only_page(last).rows == [("Grade 2", ["1", "2"])]


# ---- the same numbers, whoever says it


def test_the_same_data_are_read_once() -> None:
    table = events().add_count(rows=ANY, data=VISITS)
    table = table.add_count(rows=ANY).add_count("param", data=VISITS)
    records = [part.records for part in table._parts if part.steps]
    assert records[0] is records[2] and records[0] is not records[1]


def test_the_filter_of_a_step_is_the_filter_of_a_table() -> None:
    one = events().add_count("term", inside="class", where=SERIOUS)
    other = events(where=SERIOUS).add_count("term", inside="class")
    assert only_page(one).rows == only_page(other).rows
