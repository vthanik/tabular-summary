"""``at_least=`` takes the terms, and a class without such a term goes with them."""

from __future__ import annotations

from typing import Any

import pandas as pd
from table_data import only_page

import tabsummary as ts

PEOPLE = pd.DataFrame({"id": range(10), "arm": ["Drug", "Placebo"] * 5})
# "Skin" has 3 of 5 subjects with the drug, each with a term of its own.
EVENTS = pd.DataFrame(
    {
        "id": [0, 2, 4] * 3,
        "organ": ["Skin"] * 3 + ["Heart"] * 6,
        "term": ["Rash", "Itching", "Blister"] + ["Fast"] * 3 + ["Slow"] * 3,
    }
)
LABELS = {"organ": "Organ class", "term": "Term"}
RULE = "Term: rows with at least 50% in any group are shown."
HIDDEN = "Organ class: not shown without such a row."


def counted(at_least: Any, events: pd.DataFrame = EVENTS) -> Any:
    people = ts.subject_data(PEOPLE, id="id", by="arm", labels=LABELS)
    return people.table(events).add_count("term", inside="organ", at_least=at_least)


def test_the_note_says_that_a_class_is_not_shown() -> None:
    """It stands directly behind the note that it speaks of."""
    table = counted("50%")
    assert "Skin" not in str(table).split("Term: rows")[0]
    notes = only_page(table).notes
    assert notes[notes.index(RULE) + 1] == HIDDEN


def test_no_note_if_every_class_is_shown() -> None:
    for table in (counted("10%"), counted("50%", EVENTS[EVENTS["organ"] == "Heart"])):
        assert HIDDEN not in only_page(table).notes
