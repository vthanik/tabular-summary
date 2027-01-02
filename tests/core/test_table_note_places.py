"""A note is true for its place: the section, the page and the columns.

The numbers are counted with pandas in the adverse events of the pilot study.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pytest
from table_data import only_page, pilot, pilot_safety, row

import tabsummary as ts

ADSL, ADAE = pilot("adsl"), pilot("adae")
TEAE = ADAE[(ADAE["TRTEMFL"] == "Y") & ADAE["USUBJID"].isin(
    ADSL.loc[ADSL["SAFFL"] == "Y", "USUBJID"])]  # fmt: skip
SOC = [
    "General disorders and administration site conditions",
    "Skin and subcutaneous tissue disorders",
]
SHORT = {name: name.split()[0] for name in SOC}
TWO = {"AEBODSYS": SOC}
SAID = "100 % is the subjects with a"
RECORD, KNOWN = "with_record", "with_value"


def events(**words: Any) -> Any:
    """The adverse events of two classes, with short names."""
    data = TEAE[TEAE["AEBODSYS"].isin(SOC)].replace({"AEBODSYS": SHORT})
    return pilot_safety().table(data, **words)


def shares(table: Any) -> list[str]:
    return [note for note in table.pages[0].notes if "100 %" in note]


# ---- 100 % in the sections


@pytest.mark.parametrize(
    ("words", "step", "want"),
    [
        (
            {"denominator": RECORD}, {"row_groups": "AEBODSYS"},
            "record of the same Class",
        ),
        ({"denominator": RECORD, "row_groups": "AEBODSYS"}, {},
         "record of the same Class"),
        ({"denominator": RECORD, "row_groups": "SEX"}, {}, "record of the same SEX"),
        ({"denominator": RECORD, "row_groups": ["SEX", "AEBODSYS"]}, {},
         "record of the same SEX and Class"),
        ({"denominator": RECORD, "row_groups": "AEBODSYS"},
         {"where": {"AESEV": ["MILD", "MODERATE"]}},
         "record of the same Class (AESEV: MILD or MODERATE)"),
        ({"denominator": KNOWN, "row_groups": "AEBODSYS"}, {},
         "value in the same Class"),
        ({"denominator_by": "AEBODSYS", "row_groups": "AEBODSYS"}, {},
         "record of the same Class"),
        ({"denominator": RECORD, "pages": "AEBODSYS"}, {}, "record"),
        ({"denominator": RECORD, "pages": "SEX", "row_groups": "AEBODSYS"}, {},
         "record of the same Class"),
        ({"denominator": RECORD, "subgroups": "SEX"}, {}, "record"),
        ({"denominator": RECORD, "row_groups": "AEBODSYS", "subgroups": "SEX"}, {},
         "record of the same Class"),
        ({"denominator": RECORD}, {}, "record"),
    ],
    ids=str,
)  # fmt: skip
def test_the_note_on_100_percent_names_the_sections(
    words: dict[str, Any], step: dict[str, Any], want: str
) -> None:
    table = events(labels={"AEBODSYS": "Class"}, **words).add_count("AESEV", **step)
    assert shares(table) == [f"Percentages: {SAID} {want}."]


def test_the_100_percent_is_what_the_note_says() -> None:
    table = events(denominator=RECORD, row_groups="AEBODSYS")
    page = only_page(table.add_count(rows="Any", stats="n/N"))
    arm = ADSL.set_index("USUBJID")["TRT01A"]
    for name in SOC:
        own = TEAE[TEAE["AEBODSYS"] == name].drop_duplicates("USUBJID")
        count = own["USUBJID"].map(arm).value_counts()
        want = [f"{count[x]}/{count[x]}" for x in (
            "Placebo", "Xanomeline Low Dose", "Xanomeline High Dose",
        )]
        assert row(page, SHORT[name]) == want


def test_a_row_of_a_condition_names_the_section_too() -> None:
    table = events(denominator=KNOWN, row_groups="AEBODSYS")
    one = table.add_count(rows={"Severe": {"AESEV": "SEVERE"}})
    value = f"{SAID} value of AESEV in the same AEBODSYS."
    assert shares(one) == [f"Percentages: {value}"]
    some = {k: {k: "Y"} for k in ("AESER", "AEACN", "AEREL")}
    data = TEAE.assign(AEACN="Y", AEREL="Y")
    wide = pilot_safety().table(data, denominator=KNOWN, row_groups="AEBODSYS")
    four = wide.add_count(rows={**some, "Severe": {"AESEV": "SEVERE"}})
    assert shares(four) == [f"Percentages: {SAID} value in the same AEBODSYS."]


def test_a_filter_that_the_section_says_already_is_not_repeated() -> None:
    table = pilot_safety().table(TEAE, denominator=RECORD)
    one = table.add_count("AESEV", row_groups="AEBODSYS", where=TWO)
    assert shares(one) == [f"Percentages: {SAID} record of the same AEBODSYS."]
    rule = {**TWO, "AESEV": "SEVERE"}
    rows = {"Severe": rule}
    known = table.add_count(rows=rows, row_groups="AEBODSYS", denominator=KNOWN)
    value = "value of AESEV in the same AEBODSYS"
    assert shares(known) == [f"Percentages: {SAID} {value}."]


def test_a_section_that_joins_classes_keeps_the_filter() -> None:
    """In the section of both classes the filter says which one is meant."""
    first, _ = SHORT.values()
    levels = {"AEBODSYS": {first: first, "Both": list(SHORT.values())}}
    table = events(denominator=RECORD, levels=levels)
    only = table.add_count("AESEV", row_groups="AEBODSYS", where={"AEBODSYS": first})
    same = f"record of the same AEBODSYS (AEBODSYS: {first})"
    assert shares(only) == [f"Percentages: {SAID} {same}."]


def test_several_rows_in_sections_have_one_name_beside_other_rows() -> None:
    table = events(
        denominator=RECORD, labels={"AEBODSYS": "Class"}, row_groups="AEBODSYS"
    )
    rows = {"Any": {}, "Severe": {"AESEV": "SEVERE"}}
    made = table.add_count(rows=rows).add_count(label="All", rows=rows, row_groups=[])
    assert shares(made) == [
        f"Each Class: {SAID} record of the same Class.", f"All: {SAID} record."
    ]  # fmt: skip


def test_a_variable_of_the_rows_stays_in_its_section() -> None:
    table = events(denominator_by="AEBODSYS", row_groups="AESEV")
    made = table.add_count("AEDECOD", inside="AEBODSYS")
    same = "record of the same AESEV and AEBODSYS"
    assert shares(made) == [f"Percentages: {SAID} {same}."]


def test_a_variable_of_the_columns_is_named() -> None:
    once = {"AEBODSYS": "each", "AESEV": ORDER}
    table = events(columns=["TRT01A", "AEBODSYS"], denominator=RECORD, per_subject=once)
    same = "record of the same AEBODSYS"
    assert shares(table.add_count("AESEV")) == [f"Percentages: {SAID} {same}."]


ORDER = ["MILD", "MODERATE", "SEVERE"]


def test_a_section_that_per_subject_chooses_does_not_divide_the_100_percent() -> None:
    words = {
        "denominator": RECORD,
        "row_groups": "AESEV",
        "per_subject": {"AESEV": ORDER},
    }
    table = events(count_stats="n/N (%)", **words).add_count(rows="Any")
    assert shares(table) == [f"Percentages: {SAID} record."]
    data = TEAE[TEAE["AEBODSYS"].isin(SOC)].drop_duplicates("USUBJID")
    arms = data["USUBJID"].map(ADSL.set_index("USUBJID")["TRT01A"]).value_counts()
    found = [int(x.split("/")[1].split()[0]) for x in row(only_page(table), "MILD")]
    assert found == [arms[x] for x in (
        "Placebo", "Xanomeline Low Dose", "Xanomeline High Dose",
    )]


def test_explain_names_the_section_of_an_n() -> None:
    table = pilot_safety().table(TEAE, row_groups="SEX").add_count(rows="Any")
    said = str(table.explain("F", "Placebo"))
    women = ((ADSL["SEX"] == "F") & (ADSL["SAFFL"] == "Y")
             & (ADSL["TRT01A"] == "Placebo")).sum()  # fmt: skip
    assert f"100 % is {women} subjects: all subjects of this column, page and " in said
    assert "row group" in said


# ---- who is not at risk

PRURITUS = {"AEDECOD": ["Pruritus", "Application site pruritus"]}
MEN = {"Pruritus": {"SEX": "M"}}


def women(**rule: str) -> int:
    """Women with pruritus."""
    found = TEAE[TEAE["AEDECOD"] == "Pruritus"].merge(
        ADSL[["USUBJID", "SEX", "AGEGR1"]], on="USUBJID", suffixes=("_x", "")
    )
    found = found[found["SEX"] == "F"]
    for name, value in rule.items():
        found = found[found[name] == value]
    return int(found["USUBJID"].nunique())


def itching(at_risk: Any = MEN, **words: Any) -> Any:
    table = pilot_safety().table(ADAE, where={"TRTEMFL": "Y"}, **words)
    return table.add_count("AEDECOD", where=PRURITUS, at_risk=at_risk)


def risks(page: Any) -> list[str]:
    return [note for note in page.notes if "at risk" in note]


BASE = "Pruritus: 100 % is the subjects at risk (SEX: M)."


def test_each_page_has_its_own_number_of_subjects_not_at_risk() -> None:
    table = itching(pages="AGEGR1")
    for page in table.pages:
        count = women(AGEGR1=page.label.removeprefix("AGEGR1: "))
        who = f"Pruritus: {count} subjects with it are not at risk"
        assert risks(page) == [BASE, f"{who} and are not counted."]
    assert len(table.pages) == 2


@pytest.mark.parametrize("word", ["row_groups", "subgroups"])
def test_the_sections_of_a_page_have_one_number_together(word: str) -> None:
    page = only_page(itching(**{word: "AGEGR1"}))
    who = f"Pruritus: {women()} subjects with it are not at risk"
    assert risks(page) == [BASE, f"{who} and are not counted."]


def test_a_page_without_the_row_says_why() -> None:
    of_women, of_men = itching(pages="SEX").pages
    who = f"Pruritus: {women()} subjects with it are not at risk (SEX: M)"
    assert risks(of_women) == [f"{who} and are not counted."]
    assert risks(of_men) == [BASE]


def test_one_condition_for_all_rows_has_the_number_of_the_page_too() -> None:
    found = TEAE[TEAE["AEDECOD"].isin(PRURITUS["AEDECOD"])].merge(
        ADSL[["USUBJID", "SEX", "AGEGR1"]], on="USUBJID", suffixes=("_x", "")
    )
    found = found[found["SEX"] == "F"].groupby("AGEGR1")["USUBJID"].nunique()
    for page in itching({"SEX": "M"}, pages="AGEGR1").pages:
        count = found[page.label.removeprefix("AGEGR1: ")]
        assert risks(page)[1:] == [
            f"{count} subjects with one of these rows are not at risk (SEX: M) and are "
            "not counted."
        ]


def test_a_note_without_percentages_says_nothing_about_100_percent() -> None:
    table = pilot_safety().table(TEAE)
    made = table.add_count("AEDECOD", where=PRURITUS, at_risk=MEN, stats="n")
    assert risks(only_page(made)) == [
        "Pruritus: only the subjects at risk are counted (SEX: M).",
        f"Pruritus: {women()} subjects with it are not at risk and are not counted.",
    ]


# ---- other notes with a number

PEOPLE = pd.DataFrame(
    {"id": range(1, 9), "arm": [*"AABBAABB"], "sex": [*"FFFFMMMM"],
     "ill": ["Y", None, "N", None, "Y", "N", None, "Y"],
     "days": [10, None, 10, 10, 10, None, None, 10]}
)  # fmt: skip


def on_pages(table: Any, word: str) -> list[list[str]]:
    return [[n for n in page.notes if word in n] for page in table.pages]


def test_missing_yes_no_values_are_those_of_the_page() -> None:
    table = ts.table(PEOPLE, id="id", columns="arm", pages="sex")
    assert on_pages(table.add_count(rows=["ill"]), "not counted as yes") == [
        ["A missing value is not counted as yes: ill (2 subjects)."],
        ["A missing value is not counted as yes: ill (1 subject)."],
    ]


def test_subjects_without_a_time_are_those_of_the_page() -> None:
    found = pd.DataFrame({"id": [1, 2, 6, 7, 8], "term": "Rash"})
    people = ts.subject_data(PEOPLE, id="id", by="arm")
    table = people.table(found, pages="sex").add_rate(
        rows="Any",
        time="days",
        time_unit="days",
        per="100 years",
        stats="rate",
        count="events",
    )
    assert on_pages(table, "Excluded from the rates") == [
        ["Excluded from the rates: 1 subject with missing days."],
        ["Excluded from the rates: 2 subjects with missing days."],
    ]


def test_a_grade_that_is_missing_too_is_counted_on_its_page() -> None:
    grades = pd.DataFrame(
        {"id": [1, 1, 2, 5, 5, 6, 6], "grade": [1, np.nan, 2, 3, np.nan, 1, np.nan]}
    )
    people = ts.subject_data(PEOPLE, id="id", by="arm")
    table = people.table(grades, pages="sex", per_subject={"grade": "highest"})
    assert on_pages(table.add_count("grade"), "missing value of") == [
        ["1 subject also has a record with a missing value of grade."],
        ["2 subjects also have a record with a missing value of grade."],
    ]
