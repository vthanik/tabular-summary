"""A p-value of some of the treatments says which ones, in its label and its note."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pytest
from table_data import only_page

import tabsummary as ts

ARMS = ["Placebo", "Low", "Mid", "High"]
RNG = np.random.default_rng(8)
PEOPLE = pd.DataFrame({
    "id": range(120), "arm": np.repeat(ARMS, 30), "sex": [*"FM"] * 60,
    "ill": RNG.choice(["Y", "N"], 120), "score": RNG.normal(20, 4, 120),
    "days": RNG.exponential(90, 120).round() + 1, "died": RNG.choice([0, 1], 120),
})  # fmt: skip
DOSES = {"arm": {**{arm: arm for arm in ARMS}, "Any dose": ARMS[1:]}}


def table(arms: int = 4, **words: Any) -> Any:
    people = PEOPLE[PEOPLE["arm"].isin(ARMS[:arms])]
    words = {"levels": {"arm": ARMS[:arms]}, **words}
    made = ts.table(people, id="id", columns="arm", **words)
    return made.add_count(rows={"Ill": {"ill": "Y"}})


def said(made: Any) -> tuple[list[str], list[str]]:
    """The labels of the new columns, and the notes on the test."""
    page = only_page(made)
    flat = [" ".join(" ".join(one).split()) for one in page.columns]
    labels = [one for one in flat if "N=" not in one]
    return labels, [note for note in page.notes if note.startswith("p-value")]


PAIR = "High against Placebo"


@pytest.mark.parametrize(
    ("words", "whom"),
    [
        ({"reference": "Placebo", "groups": ["High"]}, PAIR),
        ({"reference": "Placebo", "groups": "High"}, PAIR),
        ({"groups": ["High", "Low"]}, "Low and High"),
        ({"groups": ["High", "Low", "Mid"]}, "Low, Mid and High"),
    ],
    ids=str,
)
def test_some_of_the_treatments_are_named(words: dict[str, Any], whom: str) -> None:
    labels, notes = said(table().add_comparison("p-value", **words))
    assert labels == [f"{whom} p-value"]
    assert notes == [f"p-value, {whom}: chi-square test."]


def test_the_pair_stands_above_its_p_value_beside_a_difference_too() -> None:
    made = table().add_comparison(
        "difference", "p-value", reference="Placebo", groups="High"
    )
    assert said(made)[0] == ["High minus Placebo", f"{PAIR} p-value"]


def test_a_joined_class_is_named() -> None:
    made = table(levels=DOSES)
    labels, notes = said(
        made.add_comparison("p-value", reference="Placebo", groups=["Any dose"])
    )
    assert labels == ["Any dose against Placebo p-value"]
    assert notes == ["p-value, Any dose against Placebo: chi-square test."]


@pytest.mark.parametrize(
    ("arms", "words"),
    [(2, {"reference": "Placebo"}), (2, {}), (4, {}), (4, {"groups": ARMS})],
    ids=str,
)
def test_all_treatments_need_no_name(arms: int, words: dict[str, Any]) -> None:
    labels, notes = said(table(arms).add_comparison("p-value", **words))
    assert (labels, notes) == (["p-value"], ["p-value: chi-square test."])


def test_several_pairs_are_named_above_the_columns_only() -> None:
    labels, notes = said(table(3).add_comparison("p-value", reference="Placebo"))
    assert labels == [f"{x} against Placebo p-value" for x in ("Low", "Mid")]
    assert notes == ["p-value: chi-square test."]


def test_the_note_names_the_pair_and_the_rows() -> None:
    made = table().add_summary("score", stats="mean")
    notes = said(made.add_comparison("p-value", reference="Placebo", groups="High"))[1]
    assert notes == [
        f"p-value, {PAIR}: chi-square test for Ill.",
        f"p-value, {PAIR}: Welch t test for score.",
    ]


def test_the_pair_in_the_note_on_the_subgroups() -> None:
    made = table(subgroups="sex").add_comparison(
        "p-value", reference="Placebo", groups="High", tests="chi-square or fisher"
    )
    assert said(made)[1][0].startswith(f"p-value, {PAIR}: ")


def test_the_note_names_the_pair_below_an_own_label_too() -> None:
    made = table().add_comparison("p-value", reference="Placebo", groups="High")
    made = made.column_headers({"p-value": "P"})
    text = str(made)
    assert "p-value\n" not in text
    assert f"p-value, {PAIR}: chi-square test." in text


def test_a_test_of_some_curves_names_them() -> None:
    made = ts.table(PEOPLE, id="id", columns="arm", levels={"arm": ARMS}).add_survival(
        time="days", event={"died": 1}, time_unit="days", stats="median"
    )
    page = only_page(made.add_comparison("p-value", groups=["High", "Low"]))
    notes = [note for note in page.notes if note.startswith("p-value")]
    assert notes == ["p-value, Low and High: log-rank test."]
