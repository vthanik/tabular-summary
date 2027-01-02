"""``.column_headers({"odds ratio (ci)": "OR (95% CI)"})`` after ``.add_model()``."""

from __future__ import annotations

from typing import Any

import pandas as pd
import pytest
from table_data import only_page, stops
from test_table_comparison_column_labels import above
from test_table_model import BETTER, SAID, SCORES, linear, plain

import tabsummary as ts

BOTH = ["crude", "adjusted"]


def logistic(**said: Any) -> Any:
    return plain().add_model("logistic", **{**BETTER, **said})


@pytest.mark.parametrize(
    ("table", "word"),
    [
        (linear(), "difference (ci)"),
        (linear(), "estimate (ci)"),
        (logistic(), "odds ratio (ci)"),
        (logistic(stats=["odds ratio (ci)"]), "odds ratio (ci)"),
        (logistic(stats=["events", "estimate"]), "estimate"),
    ],
)
def test_the_word_of_the_step_names_its_column(table: Any, word: str) -> None:
    assert ["New"] in above(table.column_headers({word: "New"}))
    assert "New" in str(table.column_headers({word: "New"}))


def test_the_other_columns_keep_their_labels() -> None:
    new = {"difference (ci)": "Change", "p-value": "P", "n": "Subjects"}
    table = linear().column_headers(new)
    assert above(table) == [["Subjects"], ["Change"], ["P"]]


def test_models_beside_each_other_keep_their_names() -> None:
    table = linear(estimates=BOTH, stats="estimate (ci)")
    table = table.column_headers({"difference (ci)": "Change"})
    groups, words = str(table).splitlines()[1:4:2]
    assert (groups.split(), words.split()) == (["Crude", "Adjusted"], ["Change"] * 2)


def test_two_steps_with_other_words_for_the_same_column() -> None:
    table = logistic(stats="odds ratio (ci)").add_model(
        "logistic", **BETTER, stats="estimate (ci)"
    )
    for word in ("odds ratio (ci)", "estimate (ci)"):
        assert above(table.column_headers({word: "OR"})) == [["OR"]]


def test_the_word_also_names_the_column_in_the_numbers() -> None:
    table = linear().column_headers({"difference (ci)": "Change"})
    assert "difference = 3.7" in str(table.explain("Drug", "Change"))


def test_a_word_of_another_model_stops() -> None:
    with pytest.raises(ts.InputError, match="odds ratio"):
        str(plain().add_model("linear", **SAID).column_headers({"odds ratio (ci)": ""}))


# ---- the label above a group of models


def test_the_label_above_the_columns_of_a_model() -> None:
    table = linear(estimates=BOTH, stats=["n", "estimate (ci)"])
    new = {"Crude": "Unadjusted", "estimate (ci)": "Change"}
    for said in ({"Crude": "Unadjusted"}, new):
        groups, words = str(table.column_headers(said)).splitlines()[1:4:2]
        assert groups.split() == ["Unadjusted", "Adjusted"]
    assert words.split() == ["n", "Change"] * 2
    assert "difference = 3.7" in str(
        table.column_headers(new).explain("Drug", "Unadjusted > Change")
    )


def test_the_notes_say_the_new_label_too() -> None:
    """Drug 1 has no weight: the crude model of arm has 9 subjects, the other 8."""
    table = plain().add_model(
        "linear", value="score", predictors=["arm", "weight"], classes=[],
        reference={"arm": "Placebo"}, estimates=BOTH, stats="estimate",
    )  # fmt: skip
    (note,) = [n for n in only_page(table).notes if "same subjects" in n]
    assert "Crude 8 to 9, Adjusted 8" in note
    found = " ".join(str(table.column_headers({"Crude": "Unadjusted"})).split())
    assert "Unadjusted 8 to 9, Adjusted 8" in found and "Crude" not in found


def test_a_model_that_the_user_named() -> None:
    table = plain().add_model(
        "linear", value="score", predictors={"One": ["arm"], "Two": ["arm", "sex"]},
        reference={"arm": "Placebo", "sex": "F"}, stats="estimate",
    )  # fmt: skip
    groups = str(table.column_headers({"Two": "With sex"})).splitlines()[1]
    assert groups.split() == ["One", "With", "sex"]


def test_a_label_above_other_columns() -> None:
    """Not only models: a treatment above its statistics keeps its N."""
    table = ts.table(SCORES, id="id", columns="arm", stats_in_columns=True)
    table = table.add_summary("score", stats=["mean", "sd"])
    lines = str(table.column_headers({"Drug": "New drug"})).splitlines()
    assert lines[1].split() == ["New", "drug", "Placebo"]
    assert lines[2].split() == ["N=5", "N=4"]


def test_the_word_marks_the_column_of_each_model() -> None:
    table = linear(estimates=BOTH, stats=["n", "estimate (ci)"])
    made = str(table.add_footnote("See there.", columns="estimate (ci)"))
    assert made.count("\u1d43") == 3
    assert str(table.cells(columns="estimate (ci)", bold=True))


def beside(**words: Any) -> Any:
    people = pd.DataFrame(
        {"id": range(6), "arm": [*"PPLLHH"], "age": [50, 60, 55, 65, 52, 62]}
    )
    levels = {"arm": {"Placebo": "P", "Low": "L", "High": "H"}}
    table = ts.table(people, id="id", columns="arm", levels=levels, **words)
    return table.add_summary("age", stats=["n", "mean"])


def heads(made: Any) -> list[str]:
    """The header lines that print, without lines and space."""
    lines = str(made).split("\n")[1:]
    lines = lines[: next(i for i, x in enumerate(lines) if x.startswith("─"))]
    return [" ".join(x.split()) for x in lines if x.strip(" ─")]


def test_one_header_above_headers_over_columns() -> None:
    """Low and High each stand above two columns, and one header above both."""
    table = beside(stats_in_columns=True)
    new = {"Active": {"Low": "54 mg", "High": "81 mg"}}
    want = ["Placebo", "N=2 Active", "54 mg 81 mg", "N=2 N=2", "n Mean " * 3]
    want[-1] = want[-1].strip()
    assert heads(table.column_headers(new)) == want
    names = ["Low", "High"]
    same = ["54 mg 81 mg" if x == "Low High" else x for x in (
        heads(table.column_headers({"Active": names}))
    )]  # fmt: skip
    assert same == want
    # The same words without statistics in columns.
    assert heads(beside().column_headers(new))[:2] == ["Active", "Placebo 54 mg 81 mg"]


def test_the_headers_below_it_keep_their_columns() -> None:
    table = beside(stats_in_columns=True)
    made = table.column_headers({"Active": {"Low": "54 mg", "High": "81 mg"}})
    found = made.explain("age", "High > Mean").text.split("\n")
    assert found[0] == "age | Active > 81 mg > Mean: 57.0"
    assert found[1:] == table.explain("age", "High > Mean").text.split("\n")[1:]
    stops(
        lambda: str(table.column_headers({"Active": {"Low": "Drug", "High": "Drug"}})),
        "two headers beside each other are 'Drug'",
    )
    stops(lambda: str(table.column_headers({"Active": {"Lo": "54 mg"}})), "'Lo'")


NEW = {"Active": {"Low": "54 mg", "High": "81 mg"}}
ACTIVE = {"Active": ["Low", "High"]}


@pytest.mark.parametrize(
    "calls",
    [
        ({"Low": "54 mg", "High": "81 mg"}, ACTIVE),
        (ACTIVE, {"Low": "54 mg", "High": "81 mg"}),
        (ACTIVE, {"Low": "54 mg"}, {"High": "81 mg"}),
        ({"Low": "54 mg"}, ACTIVE, {"High": "81 mg"}),
        ({"Low": "Dose 1"}, {"Low": "54 mg"}, NEW),
        ({"Low": "54 mg"}, {"Active": {"Low": "54 mg", "High": "81 mg"}}),
        ({"Act": ["Low", "High"]}, {"High": "81 mg"}, {"Low": "54 mg"}, ACTIVE),
    ],
)
def test_calls_for_headers_add_up(calls: Any) -> None:
    """No call takes back a text or a column of an earlier one, in any order."""
    table = made = beside(stats_in_columns=True)
    for said in calls:
        made = made.column_headers(said)
    assert heads(made) == heads(table.column_headers(NEW))
    found = made.explain("age", "High > Mean").text.split("\n")
    assert found[0] == "age | Active > 81 mg > Mean: 57.0"


@pytest.mark.parametrize(
    "first",
    [
        {"Active": ["F > Low", "F > High"]},
        {"Active": {"F > Low": "Low", "F > High": "High"}},
    ],
)
def test_a_new_text_takes_no_column_out_of_another_header(first: Any) -> None:
    """Two women on Low and High stand below "Active", and "F" keeps only Placebo."""
    people = pd.DataFrame(
        {"id": range(6), "arm": [*"PLHPLH"], "sex": [*"FFFMMM"], "age": range(50, 56)}
    )
    levels = {"arm": {"Placebo": "P", "Low": "L", "High": "H"}}
    table = ts.table(people, id="id", columns=["sex", "arm"], levels=levels)
    table = table.add_summary("age", stats="mean").column_headers(first)
    before = str(table).split("\n")
    after = str(table.column_headers({"F": "Women"})).split("\n")
    assert before[1].split() == ["F", "Active", "M"]
    assert after[1].split() == ["Women", "Active", "M"]
    assert [x.split() for x in after[3:]] == [x.split() for x in before[3:]]


def test_a_part_of_a_name_says_what_is_wrong() -> None:
    table = beside(stats_in_columns=True)
    hint = "Did you mean 'High'?"
    stops(lambda: str(table.column_headers({"A": {"Low": "x", "Hihg": "y"}})), hint)
    stops(
        lambda: str(table.column_headers({"A": ["Low", "High > n"]})),
        "'Low' stands above several columns, and 'High > n' is one column",
    )
    stops(lambda: str(table.column_headers({"A": ["Low", "Hihg"]})), hint)
    empty = {"Active": {"Low": "", "High": "81 mg"}}
    stops(lambda: str(table.column_headers(empty)), "the header 'Low' needs a text")


def test_a_header_above_headers_that_stand_above_others() -> None:
    people = pd.DataFrame(
        {"id": range(4), "arm": [*"PLPL"], "sex": [*"FFMM"], "age": range(50, 54)}
    )
    table = ts.table(people, id="id", columns=["sex", "arm"], stats_in_columns=True)
    table = table.add_summary("age", stats=["n", "mean"])
    made = heads(table.column_headers({"Everybody": {"F": "Women", "M": "Men"}}))
    assert made[0] == "Everybody"
    assert made[1] == "Women Men"
    assert made[-1] == " ".join(["n Mean"] * 4)
    assert [x.split()[:4] for x in made[2:3]] == [["L", "P", "L", "P"]]
