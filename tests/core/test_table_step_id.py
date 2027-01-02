"""``id=`` in a step: it counts events, in a table that counts subjects.

The numbers are counted by hand. Drug has the subjects 1 to 4 and the events e1 to e5,
Placebo has the subjects 5 to 7 and the event e6. Subject 9 is not in the study data.
"""

from typing import Any

import pandas as pd
import polars as pl
import pytest

import tabsummary as ts

PEOPLE = pd.DataFrame(
    {
        "id": [1, 2, 3, 4, 5, 6, 7, 8],
        "arm": ["Drug"] * 4 + ["Placebo"] * 3 + ["Drug"],
        "safe": ["Y"] * 7 + ["N"],
        "sex": ["F", "F", "M", "M", "F", "M", "M", "M"],
    }
)
EVENTS = pd.DataFrame(
    {
        "id": [1, 1, 1, 2, 3, 5, 8],
        "event": ["e1", "e2", "e3", "e4", "e5", "e6", "e7"],
        "related": ["Y", "Y", "N", "Y", "Y", "N", "Y"],
        "grade": [1, 2, 1, 1, 3, 1, 1],
        "days": [2, 4, 6, 8, 10, 3, 99],
        "emergent": ["Y", "Y", "Y", "Y", "N", "Y", "Y"],
    }
)


def study(**words: Any) -> Any:
    own = {"id": "id", "by": "arm", "where": {"safe": "Y"}, **words}
    return ts.subject_data(PEOPLE, **own)


OWN: dict[str, Any] = {"data": EVENTS, "id": "event", "label": "Events"}
RELATED = {"Related": {"related": "Y"}}


def both(events: Any = EVENTS) -> Any:
    """One row of the subjects. The steps of the tests add the events."""
    return study().table(events).add_count(rows="Any event")


def rows(table: Any, page: int = 0) -> dict[str, list[str]]:
    return dict(table.pages[page].rows)


def test_events_have_a_100_percent_of_its_own() -> None:
    table = both().add_count(rows=RELATED, **OWN)
    found = rows(table)
    assert found["Any event"] == ["3 (75.0)", "1 (33.3)"]  # of 4 and 3 subjects
    assert found["Related"] == ["4 (80.0)", "0"]  # of 5 and 1 events
    assert found["Events"] == ["(N=5)", "(N=1)"]
    assert table.pages[0].columns == [("Drug\nN=4",), ("Placebo\nN=3",)]


def test_a_mean_uses_each_event_once() -> None:
    table = both().add_summary("days", stats=["n", "mean"], **OWN)
    found = rows(table)
    assert found["n"] == ["5", "1"]
    assert found["Mean"] == ["6.0", "3.0"]  # (2 + 4 + 6 + 8 + 10) / 5


def test_the_values_of_a_variable_add_up_to_all_events() -> None:
    found = rows(both().add_count("grade", **OWN))
    assert [found[x] for x in "123"] == [
        ["3 (60.0)", "1 (100)"], ["1 (20.0)", "0"], ["1 (20.0)", "0"],
    ]  # fmt: skip


def test_where_chooses_the_events_that_are_100_percent() -> None:
    table = both().add_count(rows=RELATED, where={"emergent": "Y"}, **OWN)
    assert rows(table)["Events"] == ["(N=4)", "(N=1)"]
    assert rows(table)["Related"] == ["3 (75.0)", "0"]


def test_each_row_can_be_one_event() -> None:
    table = both().add_count("grade", data=EVENTS, count_rows=True, label="Events")
    assert rows(table)["Events"] == ["(N=5)", "(N=1)"]


def test_the_step_can_use_the_data_of_the_table() -> None:
    table = study().table(EVENTS).add_count(rows="Any event")
    table = table.add_count("grade", id="event", label="Events")
    assert rows(table)["Events"] == ["(N=5)", "(N=1)"]


def test_the_step_can_stand_alone() -> None:
    table = study().table(EVENTS).add_count("grade", id="event", label="Events")
    assert table.pages[0].columns == [("Drug\nN=4",), ("Placebo\nN=3",)]
    assert rows(table)["Events"] == ["(N=5)", "(N=1)"]


def test_the_next_step_counts_subjects_again() -> None:
    table = both().add_count("grade", **OWN).add_count(rows="Any")
    assert rows(table)["Any"] == ["3 (75.0)", "1 (33.3)"]


def test_a_group_without_events_has_zero() -> None:
    none = EVENTS[EVENTS["id"] != 5]
    table = both(none).add_count(rows=RELATED, id="event", label="Events")
    assert rows(table)["Events"] == ["(N=5)", "(N=0)"]
    assert rows(table)["Related"] == ["4 (80.0)", "0"]


def test_pages_sections_and_the_total() -> None:
    table = study().table(EVENTS, pages="sex", total="All").add_count(rows="Any")
    table = table.add_count("related", id="event", label="Events")
    women = rows(table)
    assert women["Events"] == ["(N=4)", "(N=1)", "(N=5)"]  # e1 to e4, e6
    assert women["Y"] == ["3 (75.0)", "0", "3 (60.0)"]
    inside = both().add_count("related", row_groups="emergent", **OWN).pages[0].rows
    assert ("Y", ["(N=4)", "(N=1)"]) in inside  # the emergent events
    assert ("Y", ["3 (75.0)", "0"]) in inside


def test_columns_of_a_grade_do_not_change_what_is_100_percent() -> None:
    table = study().table(
        EVENTS, columns=["arm", "grade"], per_subject={"grade": "highest"}
    )
    table = table.add_count(rows="Any")
    found = rows(table.add_count(rows="All events", id="event", label="Events"))
    assert found["All events"][:3] == ["3 (60.0)", "1 (20.0)", "1 (20.0)"]


def test_the_treatment_on_the_pages() -> None:
    table = study().table(EVENTS, pages="arm").add_count(rows="Any")
    table = table.add_count("related", id="event", label="Events")
    assert table.pages[0].label == "arm: Drug (N=4)"
    assert rows(table)["Events"] == ["(N=5)"]


def test_the_report_prints_n_of_the_part() -> None:
    lines = str(both().add_count("grade", **OWN)).splitlines()
    assert [x.split() for x in lines if x.startswith("Events")] == [
        ["Events", "(N=5)", "(N=1)"]
    ]


def test_polars_beside_pandas() -> None:
    table = both(pl.from_pandas(EVENTS))
    table = table.add_count("related", id="event", label="Events")
    assert rows(table)["Y"] == ["4 (80.0)", "0"]


def test_an_order_of_the_treatments_comes_from_the_subject_data() -> None:
    people = PEOPLE.assign(number=[2] * 4 + [1] * 3 + [2])
    own = ts.subject_data(people, id="id", by="arm")
    table = own.table(EVENTS, levels={"arm": "number"})
    table = table.add_count("related", id="event", label="Events")
    assert [one[0].split("\n")[0] for one in table.pages[0].columns] == [
        "Placebo", "Drug",
    ]  # fmt: skip
    assert rows(table)["Events"] == ["(N=1)", "(N=6)"]


def test_explain_shows_the_events() -> None:
    table = both().add_count(rows=RELATED, **OWN)
    found = table.explain("Related", "Drug")
    assert list(found.records["event"]) == ["e1", "e2", "e4", "e5"]
    assert "Counts 4 records" in found.text
    assert "100 % is 5 records" in found.text


def test_an_id_of_two_subjects_stops() -> None:
    twice = EVENTS.assign(event=[1, 1, 2, 1, 1, 1, 1])
    with pytest.raises(
        ts.InputError, match=r"event 1 belongs to 4 subjects.*count_rows=True"
    ):
        both(twice).add_count("grade", id="event", label="Events")


def test_a_comparison_of_events_stops() -> None:
    table = both().add_count("related", **OWN).add_comparison("p-value")
    with pytest.raises(ts.InputError, match="below 'Events' do not count subjects"):
        str(table)


def test_a_table_without_an_id_of_the_subjects_stops() -> None:
    table = ts.table(EVENTS, one_row_per_subject=True).add_count("grade")
    with pytest.raises(ts.InputError, match="id="):
        table.add_count("grade", **OWN)


def test_two_files_that_disagree_stop() -> None:
    other = EVENTS.assign(arm="Placebo")
    with pytest.raises(ts.InputError, match="arm"):
        str(both(other).add_count("related", id="event", label="Events"))
