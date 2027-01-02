"""Sections with one row each: the row stands beside the name of its section.

It may lose its own name only if that is the same everywhere. Else the numbers of one
term stand below the name of another one.
"""

import pandas as pd

import tabsummary as ts

PEOPLE = pd.DataFrame(
    {"id": [1, 2, 3, 4, 5], "arm": list("AAABB"), "sex": list("FFMFM")}
)


def table(terms, only=(1, 2, 3, 4, 5), **words):
    events = pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "term": terms,
            "severity": ["mild", "mild", "severe", "severe", "mild"],
        }
    )
    study = ts.subject_data(PEOPLE, id="id", by="arm")
    made = study.table(events[events["id"].isin(only)], row_groups="severity", **words)
    return repr(made.add_count("term"))


def lines(text):
    return [" ".join(line.split()) for line in text.splitlines()]


def test_sections_with_different_rows_print_the_names_of_the_rows():
    found = lines(table(["Rash", "Rash", "Itch", "Itch", "Rash"]))
    assert found[found.index("mild") + 1] == "Rash 2 (66.7) 1 (50.0)"
    assert found[found.index("severe") + 1] == "Itch 1 (33.3) 1 (50.0)"


def test_pages_with_different_rows_print_the_names_of_the_rows():
    found = lines(table(["Rash", "Rash", "Itch", "Rash", "Itch"], pages="sex"))
    women, men = found[: found.index("sex: M")], found[found.index("sex: M") :]
    assert women[women.index("mild") + 1] == "Rash 2 (100) 0"
    assert women[women.index("severe") + 1] == "Rash 0 1 (100)"
    assert men[men.index("mild") + 1] == "Itch 0 1 (100)"
    assert men[men.index("severe") + 1] == "Itch 1 (100) 0"


def test_the_same_row_everywhere_stands_beside_the_section():
    found = lines(table(["Rash"] * 5))
    assert "mild 2 (66.7) 1 (50.0)" in found
    assert "severe 1 (33.3) 1 (50.0)" in found


def test_a_page_without_data_does_not_change_the_others():
    found = lines(table(["Rash"] * 5, pages="sex", only=[3, 5]))
    assert "No data" in found
    assert "mild 0 1 (100)" in found
    assert found.count("Rash N=1 N=1") == 1
