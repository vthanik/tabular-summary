"""The rules of a call and the names of the data never share a word.

All numbers are counted by hand from `PEOPLE` and `EVENTS` below.
"""

from __future__ import annotations

import inspect
from typing import Any, get_args

import pandas as pd
import pytest
from table_data import InputError, heading, labels, only_page, row, rows

import tabsummary as ts
from tabsummary import _package_words as words

PEOPLE = pd.DataFrame({
    "id": [1, 2, 3, 4], "arm": ["A", "A", "B", "B"], "age": [50, 60, 70, 80],
    "sex": ["F", "M", "M", None],
})  # fmt: skip
EVENTS = pd.DataFrame({
    "id": [1, 1, 2, 3], "arm": ["A", "A", "A", "B"], "visit": ["1", "1", "1", "1"],
    "term": ["Ache", "Rash", "Rash", "Rash"],
})  # fmt: skip


def people(**more: Any) -> Any:
    return ts.table(PEOPLE, **{"id": "id", "columns": "arm", **more})


def events(**more: Any) -> Any:
    return ts.subject_data(PEOPLE, id="id", by="arm").table(EVENTS, **more)


def heads(table: Any) -> list[str]:
    return [heading(c)[-1] for c in only_page(table).columns]


def stops(call: Any) -> str:
    with pytest.raises(InputError) as found:
        str(call())
    return str(found.value)


# ---- the rules themselves


def test_what_an_editor_offers_is_what_the_package_knows() -> None:
    for offered, known in (
        (words.Denominator, words.DENOMINATORS),
        (words.FigureDenominator, words.FIGURE_DENOMINATORS),
        (words.SortRule, words.SORT_RULES),
        (words.PeriodRule, (words.Word.START, words.Word.ALPHABETICAL)),
    ):
        assert [*get_args(offered)] == [one.value[0] for one in known]


def test_the_package_has_no_object_for_a_rule() -> None:
    gone = ["ALPHABET", "EVENTS", "FREQUENCY", "N", "NON_MISSING", "ROW", "START",
            "WITH_RECORD"]  # fmt: skip
    assert not [name for name in gone if hasattr(ts, name) or name in ts.__all__]


@pytest.mark.parametrize(
    "call",
    [
        ts.table, ts.Table.add_count, ts.SubjectData.table, ts.plot.bars, ts.plot.radar,
        ts.Table.add_rate, ts.plot.dots, ts.plot.butterfly, ts.plot.heatmap,
        ts.plot.waterfall, ts.plot.swimmer, ts.plot.timeline,
    ],
)  # fmt: skip
def test_each_rule_has_a_name_beside_it(call: Any) -> None:
    """Both are empty, so both together can always stop."""
    found = inspect.signature(call).parameters
    for word in ("denominator", "sort"):
        assert (word in found) == (f"{word}_by" in found), word
        if word in found:
            assert found[word].default is None is found[f"{word}_by"].default


# ---- what each of them does


def test_statistics_beside_each_other() -> None:
    table = people(columns="arm", stats_in_columns=True).add_summary(
        "age", stats=["n", "mean"]
    )
    assert heads(table) == ["n", "Mean", "n", "Mean"]
    assert row(only_page(table), "age") == ["2", "55.0", "2", "75.0"]
    alone = people(columns=None, stats_in_columns=True)
    assert heads(alone.add_summary("age", stats=["n", "mean"])) == [
        "n", "Mean",
    ]  # fmt: skip


def test_variables_beside_each_other() -> None:
    table = ts.table(PEOPLE, one_row_per_subject=True, variables_in_columns=True)
    assert heads(table.add_summary("age", "id", stats="mean")) == ["age", "id"]


def test_the_most_frequent_first() -> None:
    table = events().add_count("term", sort="frequency")
    assert labels(only_page(table))[-2:] == ["Rash", "Ache"]


@pytest.mark.parametrize(
    ("rule", "cells"),
    [("column_n", ["1 (50.0)", "0"]), ("with_value", ["1 (50.0)", "0"]),
     ("row_total", ["1 (100)", "0 (0.0)"]), ("with_record", ["1 (50.0)", "0"])],
)  # fmt: skip
def test_what_100_percent_is(rule: Any, cells: list[str]) -> None:
    for table in (
        people(denominator=rule).add_count("sex"),
        people().add_count("sex", denominator=rule),
        people(denominator_by="age").add_count("sex", denominator=rule),
    ):
        assert row(only_page(table), "F")[0] == cells[0]


def test_numbers_that_are_ready() -> None:
    assert ts.table(stats_in_columns=True) is not None
    assert "only stats_in_columns= and layout=" in stops(
        lambda: ts.table(columns="arm")
    )


# ---- who a row is


def test_each_row_is_a_subject() -> None:
    table = ts.table(PEOPLE, one_row_per_subject=True, columns="arm").add_count("sex")
    assert row(only_page(table), "M") == ["1 (50.0)", "1 (50.0)"]
    assert not only_page(table).notes
    study = ts.subject_data(PEOPLE, one_row_per_subject=True, by="arm")
    assert str(study.table().add_count("sex")) == str(table)
    said = stops(lambda: study.table(EVENTS))
    assert "the subject data have one_row_per_subject=True" in said


def test_each_row_is_an_event() -> None:
    """A has 3 events: 2 times Rash and 1 Ache. B has one Rash."""
    table = ts.table(EVENTS, count_rows=True, columns="arm").add_count("term")
    page = only_page(table)
    assert all(f"N={n}" in str(page.columns) for n in (3, 1))
    assert row(page, "Rash") == ["2 (66.7)", "1 (100)"]
    assert row(page, "Ache") == ["1 (33.3)", "0"]
    assert page.notes == ["Counts are records, not persons."]
    assert "Counts 2 records" in table.explain("Rash", "A").text


def test_a_step_counts_the_events() -> None:
    """The table counts persons: 2 in each arm. Only the step counts the events."""
    table = events(denominator="column_n").add_count("term")
    table = table.add_count("term", count_rows=True, data=EVENTS, label="Events")
    page = only_page(table)
    assert rows(page, "Rash") == [
        ["2 (100)", "1 (50.0)"], ["2 (66.7)", "1 (100)"],
    ]  # fmt: skip


def test_a_step_describes_the_events() -> None:
    """The days 1, 2 and 6 in A, 8 in B. Subject 1 has two of them."""
    data = EVENTS.assign(day=[1, 2, 6, 8])
    table = events().add_summary("day", stats=["n", "mean"], count_rows=True, data=data)
    page = only_page(events().add_count(
        "term", count_rows=True, data=data, label="Events"
    ))  # fmt: skip
    # N above the columns counts persons
    assert page.notes == ["Events: N is the number of records, not of persons."]
    page = only_page(events().add_summary(
        "day", stats=["n", "mean"], count_rows=True, data=data, label="Days"
    ))  # fmt: skip
    assert row(page, "n") == ["3", "1"] and row(page, "Mean") == ["3.0", "8.0"]
    assert "count_rows=" in stops(lambda: table) and "label=" in stops(lambda: table)


@pytest.mark.parametrize(
    "said",
    [
        {"id": "id", "count_rows": True},
        {"id": "id", "one_row_per_subject": True},
        {"one_row_per_subject": True, "count_rows": True},
        {"id": "id", "weight": "age"},
        {"count_rows": True, "weight": "age"},
        {"one_row_per_subject": True, "weight": "age"},
    ],
    ids=str,
)
def test_two_answers_about_the_row_stop(said: dict[str, Any]) -> None:
    text = stops(lambda: ts.table(PEOPLE, **said))
    assert "who a row is" in text and all(f"{word}=" in text for word in said)


def test_no_answer_about_the_row_shows_the_three_ways() -> None:
    said = stops(lambda: ts.table(PEOPLE, columns="arm"))
    assert all(
        w in said for w in ("id=", "one_row_per_subject=True", "count_rows=True")
    )
    said = stops(lambda: ts.subject_data(PEOPLE, by="arm"))
    assert "id=" in said and "one_row_per_subject=True" in said


@pytest.mark.parametrize("word", ["one_row_per_subject", "count_rows"])
@pytest.mark.parametrize("said", ["yes", 1, None])
def test_only_true_and_false_are_an_answer(word: str, said: Any) -> None:
    for call in (
        lambda: ts.table(PEOPLE, **{word: said}),
        lambda: events().add_count("term", data=EVENTS, label="E", count_rows=said),
        lambda: events().add_summary("id", data=EVENTS, label="E", count_rows=said),
    ):
        assert "write True or leave it out" in stops(call)


@pytest.mark.parametrize("step", ["add_count", "add_summary"])
def test_a_step_that_counts_rows_needs_to_know_which(step: str) -> None:
    table = ts.subject_data(PEOPLE, id="id", by="arm").table()
    said = stops(lambda: getattr(table, step)("age", count_rows=True))
    assert said == f"{step}(): count_rows= needs data= with the events."
    call = getattr(events(), step)
    both = {"id": "id", "count_rows": True}
    assert "Write only one of them" in stops(lambda: call("term", data=EVENTS, **both))


# ---- a rule that is written wrong


@pytest.mark.parametrize(
    ("said", "right"),
    [
        ({"denominator": "N"}, 'denominator="column_n"'),
        ({"denominator": "column"}, 'denominator="column_n"'),
        ({"denominator": "row"}, 'denominator="row_total"'),
        ({"denominator": "non-missing"}, 'denominator="with_value"'),
        ({"denominator": "with a record"}, 'denominator="with_record"'),
        ({"sort": "subjects"}, 'sort="frequency"'),
        ({"sort": "event"}, 'sort="events"'),
        ({"sort": "alphabet"}, 'sort="alphabetical"'),
        ({"sort": "a-z"}, 'sort="alphabetical"'),
    ],
    ids=str,
)
def test_another_text_shows_the_right_one(said: dict[str, str], right: str) -> None:
    ((word, text),) = said.items()
    found = stops(lambda: people().add_count("sex", **said))
    assert f"{text!r} is no rule. Did you mean {right}?" in found
    assert f'write {word}_by="{text}"' in found
    found = stops(lambda: people().add_count("sex", **{f"{word}_by": text}))
    assert f"Write {right} for this rule." in found


def test_a_name_in_the_place_of_a_rule() -> None:
    said = stops(lambda: people(denominator="sex"))
    assert 'The rules are "column_n", "with_value", "with_record", "row_total".' in said
    assert "If 'sex' is a variable, write denominator_by=\"sex\"." in said
    said = stops(lambda: people().add_count("sex", sort="A"))
    assert "If 'A' is a treatment, write sort_by=\"A\"." in said


def test_the_variables_that_divide_the_rows_do_not_name_the_row_itself() -> None:
    """``denominator_by="term"`` would stop, so no message proposes it."""
    data = EVENTS.assign(visit="Day 1")
    table = ts.subject_data(PEOPLE, id="id", by="arm").table(data)
    said = stops(lambda: table.add_count("term", denominator_by="visit"))
    assert said.endswith("Variables that do: arm.")


def test_a_rule_in_the_wrong_place() -> None:
    for call in (
        lambda: people(denominator="start"),
        lambda: people(denominator="events"),
        lambda: people().add_count("sex", sort="start"),
        lambda: people().add_count("sex", sort="row_total"),
    ):
        assert "has no meaning here. The rules are" in stops(call)


@pytest.mark.parametrize("said", [True, 5, ["column_n"], {"sex": "column_n"}])
def test_something_else_than_a_text(said: Any) -> None:
    for word in ("denominator", "denominator_by", "sort", "sort_by"):
        text = stops(lambda w=word: people().add_count("sex", **{w: said}))
        assert text.startswith(f"{word}=: write ") and repr(said) in text


@pytest.mark.parametrize("word", ["denominator", "sort"])
def test_a_rule_and_a_name_together_stop(word: str) -> None:
    rule = {"denominator": "column_n", "sort": "frequency"}[word]
    said = {word: rule, f"{word}_by": "A"}
    text = stops(lambda: people().add_count("sex", **said))
    assert f"{word}= is a rule, and {word}_by= the name of" in text
    assert "Write only one of them." in text


@pytest.mark.parametrize(
    ("columns", "right"),
    [
        (["arm", "statistics"], "stats_in_columns=True"),
        ("STATS", "stats_in_columns=True"),
        ("variables", "variables_in_columns=True"),
    ],
)
def test_statistics_are_no_variable_of_columns(columns: Any, right: str) -> None:
    for call in (lambda: people(columns=columns), lambda: ts.table(columns=columns)):
        assert right in stops(call)


# ---- a variable of the data with such a name


def test_a_variable_with_the_name_of_a_word_is_the_variable() -> None:
    data = PEOPLE.rename(columns={"arm": "statistics"})
    table = ts.table(data, id="id", columns="statistics", stats_in_columns=True)
    made = table.add_summary("age", stats=["n", "mean"])
    assert row(only_page(made), "age") == ["2", "55.0", "2", "75.0"]
    data = PEOPLE.rename(columns={"arm": "variables"})
    made = ts.table(data, id="id", columns="variables").add_summary("age", stats="mean")
    assert row(only_page(made), "age") == ["55.0", "75.0"]


def test_a_variable_named_row_is_the_id() -> None:
    data = PEOPLE.assign(row=[1, 1, 2, 2]).drop(columns=["sex", "age", "id"])
    both = pd.concat([data, data])
    assert (
        only_page(ts.table(both, id="row", columns="arm").add_count("arm")) is not None
    )
    assert "N=1" in str(ts.table(both, id="row", columns="arm").add_count("arm"))
    assert "N=4" in str(
        ts.table(both, one_row_per_subject=True, columns="arm").add_count("arm")
    )


def test_a_variable_named_row_can_be_100_percent() -> None:
    data = PEOPLE.assign(row=["x", "x", "x", "y"])
    table = ts.table(data, id="id", columns=["arm", "row"], denominator_by="row")
    assert "subjects with the same row" in str(table.add_count("sex"))


@pytest.mark.parametrize("name", ["frequency", "events", "alphabetical"])
def test_a_treatment_with_the_name_of_a_rule(name: str) -> None:
    """The arm has only the Rash, and the other one only the Ache."""
    swap = {"arm": {"B": name}}
    study = ts.subject_data(PEOPLE.replace(swap), id="id", by="arm")
    table = study.table(EVENTS.replace(swap).iloc[[0, 3]])
    made = only_page(table.add_count("term", sort_by=name))
    assert labels(made)[-2:] == ["Rash", "Ache"]
    made = only_page(table.add_count("term", sort=name))
    assert labels(made)[-2:] == ["Ache", "Rash"]


@pytest.mark.parametrize("name", ["column_n", "row_total", "with_value"])
def test_a_variable_with_the_name_of_a_rule(name: str) -> None:
    """3 of 4 have x, among them one of the women: 1 of 1, and 1 of the 2 in arm A."""
    data = PEOPLE.assign(**{name: ["x", "x", "x", "y"]})
    table = ts.table(data, id="id", columns=["arm", name], denominator_by=name)
    assert f"subjects with the same {name}" in str(table.add_count("sex"))
