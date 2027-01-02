"""The line of ``label=`` prints as the text of a block of ``ts.concat()`` does.

It goes over the columns of the table, and the empty lines below it stay.
"""

from collections.abc import Callable
from typing import Any

import pytest
from table_data import CLASSES, EVENTS, SEVERITY, pilot, pilot_safety, safety
from test_table_label import printed

import tabsummary as ts

LONG = "Events of the subjects who took the medicine at least once in the study"
DAYS: dict[str, Any] = {"count": "events", "time": "age", "time_unit": "days"}


def events(**words: Any) -> Any:
    words = {"levels": {"class": CLASSES}, "per_subject": {"sev": SEVERITY}, **words}
    return safety().table(EVENTS, **words)


STEPS: dict[str, Callable[[Any], Any]] = {
    "count": lambda text: events().add_count("term", label=text),
    "count inside": lambda text: events().add_count(
        "term", inside="class", label=text
    ),
    "count with a limit": lambda text: events().add_count(
        "sev", inside="term", label=text, at_least=2
    ),
    "summary": lambda text: safety().table().add_summary(
        "age", stats=["n", "mean"], label=text
    ),
    "rate inside": lambda text: events(per_subject=None).add_rate(
        "term", inside="class", label=text, **DAYS
    ),
}  # fmt: skip
"""Each step with the text of its label, or with ``label=False``."""
NAMED: dict[str, Callable[..., Any]] = {
    "rows": lambda **own: events().add_count(
        rows={"Any": {}, "Serious": {"serious": "Y"}}, **own
    ),
    "row and classes": lambda **own: events().add_count(
        "term", inside="class", rows="Any", **own
    ),
    "rate": lambda **own: events(per_subject=None).add_rate(rows="Any", **DAYS, **own),
}  # fmt: skip
"""Each step that prints no name of its own to replace, or keeps it below the label."""


def body(table: Any) -> list[str]:
    """The printed lines between the headings and the notes."""
    lines = str(table).splitlines()
    rules = [i for i, line in enumerate(lines) if line.startswith("───")]
    return [line.rstrip() for line in lines[rules[1] + 1 : rules[2]]]


@pytest.mark.parametrize("text", ["Short", LONG])
@pytest.mark.parametrize("name", STEPS)
def test_a_label_prints_as_the_text_of_a_block(name: str, text: str) -> None:
    made = STEPS[name]
    assert body(made(text)) == body(ts.concat({text: made(False)}))


@pytest.mark.parametrize("text", ["Short", LONG])
@pytest.mark.parametrize("name", NAMED)
def test_a_label_above_other_lines_prints_as_a_block(name: str, text: str) -> None:
    made = NAMED[name]
    assert body(made(label=text)) == body(ts.concat({text: made()}))


def test_empty_lines_between_the_classes_below_a_label() -> None:
    table = events().add_count(rows="Any")
    found = printed(table.add_count("term", inside="class", label="Events"))
    assert found == [
        "Any", "", "Events", "  Allergy", "    Itching", "    Rash", "",
        "  Nervous system", "    Dizziness", "    Headache",
    ]  # fmt: skip
    assert "" not in printed(
        events()
        .add_count("term", inside="class", label="Events")
        .blank_lines(visible=False)
    )


def test_a_long_line_makes_no_column_wider() -> None:
    def width(label: str) -> int:
        return len(body(events().add_count("term", label=label))[1])

    assert width(LONG) == width("Short")
    said = events(labels={"term": LONG}).add_count("term").add_count("sev")
    assert LONG in str(said).replace(", n (%)", "")


def test_a_row_with_numbers_breaks_in_its_column() -> None:
    assert LONG not in str(events().add_count(rows=LONG))
    table = safety().table().add_summary("age", stats=["n", "mean"], label=LONG)
    assert LONG in str(table)
    assert LONG not in str(table.add_comparison("p-value"))  # this stands beside it


# ---- a step with inside= and without a label

SEVERITY_TABLE = """\
                                 Table 14.3.1.4
                       Adverse events by maximum severity
                                Safety population
─────────────────────────────────────────────────────────────────────────────────
                              Placebo   Xanomeline Low Dose  Xanomeline High Dose
                               N=86            N=96                  N=72
                               n (%)           n (%)                n (%)
─────────────────────────────────────────────────────────────────────────────────
Any adverse event            65 (75.6)       84 (87.5)            68 (94.4)

Maximum severity
  Mild                       36 (41.9)       21 (21.9)            20 (27.8)
  Moderate                   24 (27.9)       47 (49.0)            40 (55.6)
  Severe                      5 ( 5.8)       16 (16.7)             8 (11.1)

Pruritus                      8 ( 9.3)       21 (21.9)            25 (34.7)
  Mild                        7 ( 8.1)        9 ( 9.4)            16 (22.2)
  Moderate                    1 ( 1.2)       11 (11.5)             9 (12.5)
  Severe                      0               1 ( 1.0)             0

Application site pruritus     6 ( 7.0)       23 (24.0)            21 (29.2)
  Mild                        5 ( 5.8)       13 (13.5)            10 (13.9)
  Moderate                    1 ( 1.2)        9 ( 9.4)            11 (15.3)
  Severe                      0               1 ( 1.0)             0

Erythema                      8 ( 9.3)       14 (14.6)            14 (19.4)
  Mild                        4 ( 4.7)        6 ( 6.3)            10 (13.9)
  Moderate                    4 ( 4.7)        8 ( 8.3)             4 ( 5.6)
  Severe                      0               0                    0

Application site erythema     3 ( 3.5)       13 (13.5)            14 (19.4)
  Mild                        3 ( 3.5)        4 ( 4.2)             9 (12.5)
  Moderate                    0               7 ( 7.3)             5 ( 6.9)
  Severe                      0               2 ( 2.1)             0

Rash                          5 ( 5.8)       13 (13.5)             8 (11.1)
  Mild                        2 ( 2.3)        9 ( 9.4)             5 ( 6.9)
  Moderate                    3 ( 3.5)        3 ( 3.1)             2 ( 2.8)
  Severe                      0               1 ( 1.0)             1 ( 1.4)

Application site irritation   3 ( 3.5)        9 ( 9.4)             9 (12.5)
  Mild                        1 ( 1.2)        3 ( 3.1)             3 ( 4.2)
  Moderate                    2 ( 2.3)        3 ( 3.1)             6 ( 8.3)
  Severe                      0               3 ( 3.1)             0

Dizziness                     2 ( 2.3)        9 ( 9.4)            10 (13.9)
  Mild                        2 ( 2.3)        6 ( 6.3)             6 ( 8.3)
  Moderate                    0               3 ( 3.1)             3 ( 4.2)
  Severe                      0               0                    1 ( 1.4)
─────────────────────────────────────────────────────────────────────────────────
Each subject is counted once, at the last value in this order: Mild, Moderate,
Severe.
Preferred term: rows with at least 12% in any group are shown.
Each subject is counted once in each row and can be in more than one row.
"""
"""As the page of this table had it before ``label=``."""


def test_the_severity_program_needs_no_word_to_hide_a_line() -> None:
    mild = {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}
    start = (
        pilot_safety()
        .table(
            pilot("adae"),
            where={"TRTEMFL": "Y"},
            per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
            levels={"AESEV": mild},
            labels={"AEDECOD": "Preferred term"},
        )
        .add_count(rows="Any adverse event")
        .add_count("AESEV", label="Maximum severity")
    )
    title = (
        "Table 14.3.1.4", "Adverse events by maximum severity", "Safety population",
    )  # fmt: skip
    words: Any = {"inside": "AEDECOD", "at_least": "12%", "sort": "frequency"}
    table = start.add_count("AESEV", **words).title(*title)
    hidden = start.add_count("AESEV", label=False, **words).title(*title)
    assert str(table) == str(hidden)
    found = [line.rstrip() for line in str(table).splitlines()]
    assert found == SEVERITY_TABLE.splitlines()


def test_classes_print_no_line_and_one_step_keeps_its_names_at_the_top() -> None:
    several = events().add_count("sex").add_count("term", inside="class")
    assert "class / term" not in str(several)
    assert printed(several)[3:6] == ["", "Allergy, n (%)", "  Itching"] or (
        printed(several)[3:6] == ["", "Allergy", "  Itching"]
    )
    alone = str(events().add_count("term", inside="class"))
    assert alone.splitlines()[2].startswith("class")
    assert alone.splitlines()[3].startswith("  term")
    rates = events(per_subject=None).add_rate("sev", **DAYS)
    rates = rates.add_rate("term", inside="class", **DAYS)
    assert "class / term" not in str(rates)
