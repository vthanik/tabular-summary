"""Small data for the tests of the tables, made by hand so that a person can count them.

Nine safety subjects and one screen failure (S10, without a treatment):

    Placebo  S01 F  S02 F  S03 M  S04 M           N = 4
    Drug     S05 F  S06 F  S07 F  S08 M  S09 M    N = 5

S09 has no adverse event. S08 has the same event twice. S01 has Rash with grade 1 and 3.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

import tabsummary as ts

InputError: type[Exception] = (
    getattr(ts, "InputError", None)
    or __import__("tabsummary._errors", fromlist=["InputError"]).InputError
)

SUBJECTS = pd.DataFrame(
    [
        # id, arm, planned, safe, eff, sex, age, weight, race, region, country, stage
        ("S01", "Placebo", "Placebo", "Y", "Y", "F", 60, 60.5, "White", "Europe",
         "Spain", "III"),
        ("S02", "Placebo", "Placebo", "Y", "N", "F", 65, 72.1, "White", "Europe",
         "Italy", "III"),
        ("S03", "Placebo", "Placebo", "Y", "N", "M", 70, 80.0, "Asian", "Asia",
         "Japan", "III"),
        ("S04", "Placebo", "Placebo", "Y", "Y", "M", 81, 65.3, "", "Asia",
         "Japan", "III"),
        ("S05", "Drug", "Drug", "Y", "Y", "F", 62, 90.1, "White", "Europe",
         "Spain", "III"),
        ("S06", "Drug", "Drug", "Y", "Y", "F", 71, 55.0, "White", "Asia",
         "Japan", "IV"),
        ("S07", "Drug", "Drug", "Y", "Y", "F", 68, 61.3, "Asian", "Europe",
         "Italy", "IV"),
        ("S08", "Drug", "Drug", "Y", "Y", "M", 55, 70.2, "White", "Europe",
         "Spain", "IV"),
        ("S09", "Drug", "Placebo", "Y", "Y", "M", 74, None, "Asian", "Asia",
         "Japan", "III"),
        ("S10", None, None, "N", "N", "F", 50, 50.0, "White", "Europe",
         "Spain", "III"),
    ],
    columns=["id", "arm", "planned", "safe", "eff", "sex", "age", "weight", "race",
             "region", "country", "stage"],
)  # fmt: skip

EVENTS = pd.DataFrame(
    [
        # id, class, term, grade, sev, serious, teae, related
        ("S01", "Allergy", "Rash", 1, "MILD", "N", "Y", "RELATED"),
        ("S01", "Allergy", "Rash", 3, "SEVERE", "Y", "Y", "RELATED"),
        ("S01", "Nervous system", "Headache", 2, "MODERATE", "N", "Y", "RELATED"),
        ("S02", "Allergy", "Itching", 1, "MILD", "N", "Y", "NOT RELATED"),
        ("S03", "Allergy", "Itching", 1, "MILD", "N", "Y", ""),
        ("S03", "Nervous system", "Headache", 1, "MILD", "N", "Y", "NOT RELATED"),
        ("S04", "Nervous system", "Dizziness", 2, "MODERATE", "N", "N", "NOT RELATED"),
        ("S05", "Allergy", "Rash", 2, "MODERATE", "N", "Y", "RELATED"),
        ("S05", "Nervous system", "Headache", 1, "MILD", "N", "Y", "NOT RELATED"),
        ("S06", "Nervous system", "Headache", 3, "SEVERE", "Y", "Y", "NOT RELATED"),
        ("S07", "Nervous system", "Headache", 2, "MODERATE", "N", "Y", "RELATED"),
        ("S07", "Nervous system", "Dizziness", 2, "MODERATE", "N", "Y", "NOT RELATED"),
        ("S08", "Allergy", "Rash", 1, "MILD", "N", "Y", "RELATED"),
        ("S08", "Allergy", "Rash", 1, "MILD", "N", "Y", "RELATED"),
        ("S10", "Nervous system", "Headache", 1, "MILD", "N", "Y", "RELATED"),
    ],
    columns=["id", "class", "term", "grade", "sev", "serious", "teae", "related"],
)
"""Subjects with each term (Placebo of 4, Drug of 5):

    Allergy         S01 S02 S03 | S05 S08        Rash      S01     | S05 S08
                                                 Itching   S02 S03 | nobody
    Nervous system  S01 S03 S04 | S05 S06 S07    Headache  S01 S03 | S05 S06 S07
                                                 Dizziness S04     | S07
"""

VISITS = pd.DataFrame(
    [
        *(
            (f"S0{i}", "Weight", "Week 2", 2, value)
            for i, value in enumerate([60, 64, 80, 82, 61, 70, 66, 90, 88], 1)
        ),
        # S04 and S09 did not come at week 10
        *(
            (f"S0{i}", "Weight", "Week 10", 10, value)
            for i, value in [
                (1, 62),
                (2, 65),
                (3, 83),
                (5, 60),
                (6, 72),
                (7, 71),
                (8, 94),
            ]
        ),
        *(
            (f"S0{i}", "Pulse", "Week 2", 2, value)
            for i, value in [(1, 70), (2, 74), (5, 80), (6, 84)]
        ),
    ],
    columns=["id", "param", "visit", "visit_n", "value"],
)

SHIFT = pd.DataFrame(
    {
        # The grade at the start and the worst one after it. S09 has no value.
        "id": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"],
        "base": [0, 0, 1, 0, 0, 0, 1, 0],
        "worst": [0, 1, 1, 2, 0, 1, 2, 0],
    }
)

GRADES = {"Grade 1": 1, "Grade 2": 2, "Grade 3 or higher": ">=3"}
SEVERITY = ["MILD", "MODERATE", "SEVERE"]
CLASSES = ["Allergy", "Nervous system"]
TERMS = ["Rash", "Itching", "Headache", "Dizziness"]


def safety(**words: Any) -> Any:
    """The nine safety subjects, Placebo first."""
    said = {"id": "id", "by": "arm", "where": {"safe": "Y"},
            "levels": {"arm": ["Placebo", "Drug"]}}  # fmt: skip
    return ts.subject_data(SUBJECTS, **{**said, **words})


# ---- the public CDISC pilot study


def _folder() -> Path:
    """docs/examples/data of the package, or what TABLE_DATA says."""
    if said := os.environ.get("TABLE_DATA"):
        return Path(said)
    here = Path(ts.__file__).resolve()
    for up in here.parents:
        if (found := up / "docs/examples/data").is_dir():
            return found
    raise FileNotFoundError("Set TABLE_DATA to the folder docs/examples/data.")


def pilot(name: str) -> pd.DataFrame:
    """One file of the example data, a new copy each time."""
    return pd.read_csv(_folder() / f"{name}.csv")


def pilot_safety(**words: Any) -> Any:
    said = {"id": "USUBJID", "by": "TRT01A", "where": {"SAFFL": "Y"}}
    return ts.subject_data(pilot("adsl"), **{**said, **words})


# ---- how a table is read


def only_page(table: Any) -> Any:
    pages = table.pages
    assert len(pages) == 1, [p.label for p in pages]
    return pages[0]


def heading(column: tuple[str, ...]) -> tuple[str, ...]:
    """The first line of each heading of a column, without N."""
    return tuple(part.split("\n")[0] for part in column)


def place(page: Any, *headings: str) -> int:
    """Where the one column stands that has all these headings."""
    found = [i for i, c in enumerate(page.columns) if set(headings) <= set(heading(c))]
    assert len(found) == 1, f"{headings} in {page.columns}"
    return found[0]


def n_of(page: Any) -> dict[Any, int]:
    """N of each column that has one: ``{"Placebo": 4}``, two headings as a pair."""
    found = {}
    for column in page.columns:
        numbers = re.findall(r"^N=(\d+)$", "\n".join(column), re.M)
        if numbers:
            assert len(numbers) == 1, f"N twice above one column: {column}"
            names = tuple(h for h in heading(column) if not h.startswith("N="))
            found[names[0] if len(names) == 1 else names] = int(numbers[0])
    return found


ENDING = re.compile(
    r"^(.+), (n|%|n \(%\)|n/N \(%\)|events|missing|mean.*|median.*|min, max)$", re.I
)


def bare(label: str) -> str:
    """The name of a row without its statistic: "Age (years), mean (SD)"."""
    found = ENDING.match(label.strip())
    return found[1] if found else label.strip()


def labels(page: Any) -> list[str]:
    return [bare(label) for label, _ in page.rows]


def rows(page: Any, label: str) -> list[list[str]]:
    """The cells of all rows with this label, capitals do not matter."""
    return [c for text, c in page.rows if bare(text).lower() == label.lower()]


def row(page: Any, label: str) -> list[str]:
    """The cells of the one row with this label."""
    found = rows(page, label)
    assert len(found) == 1, f"{label!r}: {len(found)} rows in {labels(page)}"
    return found[0]


def cell(page: Any, label: str, *headings: str) -> str:
    return row(page, label)[place(page, *headings)]


def full_rows(page: Any) -> list[list[str]]:
    """The cells of the rows that are no heading and no section."""
    return [cells for _, cells in page.rows if any(text.strip() for text in cells)]


def order(page: Any, *names: str) -> list[str]:
    """These labels in the order in which they stand on the page."""
    return [label for label in labels(page) if label in names]


def everything(page: Any) -> str:
    """All text of a page."""
    lines = [page.label or "", *page.notes]
    lines += ["\n".join(column) for column in page.columns]
    lines += [" ".join([label, *cells]) for label, cells in page.rows]
    return "\n".join(lines)


def content(table: Any) -> list[Any]:
    """All that can be compared of two tables."""
    return [
        (p.label, list(p.columns), [(a, list(b)) for a, b in p.rows], list(p.notes))
        for p in table.pages
    ]


def numbers(text: str) -> list[float]:
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text)]


def stops(make: Callable[[], Any], *words: str) -> None:
    """The call, or the first look at the table, stops and says all these words."""
    with pytest.raises(InputError) as found:
        _ = make().pages
    said = str(found.value)
    for word in words:
        assert re.search(word, said, re.I), f"{word!r} is not in: {said}"


def n_percent(count: int, denominator: int) -> str:
    """``7 (13.2)`` in decimal arithmetic, a half goes up."""
    if count == 0:
        return "0"
    if count == denominator:
        return f"{count} (100)"
    exact = Decimal(100 * int(count)) / Decimal(int(denominator))
    return f"{count} ({exact.quantize(Decimal('0.1'), ROUND_HALF_UP)})"


RULES = ("column_n", "with_value", "with_record", "row_total")
ORDERS = ("frequency", "events", "alphabetical", "start")


def share_of(of: Any) -> dict[str, Any]:
    """What 100 % is: a rule, or else the name of a variable."""
    return {"denominator": of} if of is None or of in RULES else {"denominator_by": of}


def ordered(by: Any) -> dict[str, Any]:
    """The order of the rows: a rule, or else a name."""
    return {"sort": by} if by is None or by in ORDERS else {"sort_by": by}
