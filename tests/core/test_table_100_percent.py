"""What 100 % is, with a condition of the row, and with one or two splits.

All expected numbers are counted with pandas, or by hand from ``table_data.py``.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd
import pytest
from scipy import stats
from table_data import (
    EVENTS,
    SUBJECTS,
    TERMS,
    n_percent,
    only_page,
    pilot,
    pilot_safety,
    row,
    rows,
    safety,
    share_of,
    stops,
)

import tabsummary as ts

ARMS = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]


def of(count: int, denominator: int) -> str:
    """``4/72 (5.6)``, as a cell prints "n/N (%)"."""
    if not denominator:
        return "0/0 (-)"
    if not count:
        return f"0/{denominator}"
    return n_percent(count, denominator).replace(" ", f"/{denominator} ", 1)


# ---- "row": the total over the treatments, or within each of them


def test_the_total_of_a_row_is_that_of_all_treatments_if_nothing_else_splits() -> None:
    people = pilot("adsl")
    people = people[people["SAFFL"] == "Y"]
    page = only_page(
        pilot_safety()
        .table(total=True)
        .add_count("SEX", denominator="row_total", stats="n/N (%)")
    )
    for sex in "FM":
        own = people[people["SEX"] == sex]
        want = [of(int((own["TRT01A"] == arm).sum()), len(own)) for arm in ARMS]
        assert row(page, sex) == [*want, of(len(own), len(own))]
    assert row(page, "F")[0] == "53/143 (37.1)"
    said = "Percentages: 100 % is the total of the row over all values of TRT01A."
    assert said in page.notes


def test_both_ways_to_say_who_is_counted_give_the_same_total_of_a_row() -> None:
    whole = ts.table(SUBJECTS[SUBJECTS["safe"] == "Y"], id="id", columns="arm")
    one = only_page(whole.add_count("sex", denominator="row_total", stats="n/N (%)"))
    other = only_page(
        safety().table().add_count("sex", denominator="row_total", stats="n/N (%)")
    )
    assert row(one, "F") == row(other, "F")[::-1]  # Drug comes first there
    assert row(other, "F") == ["2/5 (40.0)", "3/5 (60.0)"]


def test_the_total_of_a_row_is_within_the_treatment_if_a_grade_splits_it() -> None:
    table = safety().table(
        EVENTS, columns=["arm", "grade"], per_subject={"grade": "highest"}
    )
    table = table.add_count("term", denominator="row_total", stats="n/N (%)")
    page = only_page(table)
    # Headache: S01 has grade 2 and S03 grade 1
    assert row(page, "Headache")[:3] == ["1/2 (50.0)", "1/2 (50.0)", "0/2"]
    assert "100 % is the total of the row within each arm." in page.notes[-1]
    said = table.explain("Headache", "Placebo > 1").text
    assert "100 % is 2 subjects: the total of the row within each arm." in said


def test_explain_says_over_what_a_row_adds_up() -> None:
    said = (
        safety()
        .table()
        .add_count("sex", denominator="row_total")
        .explain("F", "Drug")
        .text
    )
    assert "5 subjects: the total of the row over all values of arm." in said


def test_two_columns_of_treatments_add_up_within_the_outer_one() -> None:
    two = ts.subject_data(SUBJECTS, id="id", by=["arm", "sex"], where={"safe": "Y"})
    page = only_page(
        two.table().add_count("region", denominator="row_total", stats="n/N (%)")
    )
    # Drug, Europe: S05 S07 are women and S08 is a man
    assert row(page, "Europe")[:2] == ["2/3 (66.7)", "1/3 (33.3)"]


def test_a_row_total_of_all_treatments_has_no_difference() -> None:
    table = safety().table().add_count("sex", denominator="row_total")
    stops(
        lambda: table.add_comparison("difference (ci)", reference="Placebo"),
        "row",
        "p-val",
    )
    p = stats.chi2_contingency([[2, 2], [3, 2]], correction=False).pvalue
    assert row(only_page(table.add_comparison("p-value")), "sex")[-1] == f"{p:.3f}"


# ---- the condition of a row


def alt() -> pd.DataFrame:
    data = pilot("adlb")
    people = pilot("adsl")
    data = data[data["PARAMCD"] == "ALT"]
    return data.merge(
        people.loc[people["SAFFL"] == "Y", ["USUBJID", "TRT01A", "SEX"]], on="USUBJID"
    )


def subjects(data: pd.DataFrame) -> int:
    return int(data["USUBJID"].nunique())


@pytest.mark.parametrize("base", ["AVISIT", "with_record"])
@pytest.mark.parametrize("place", ["row_groups", "columns"])
def test_the_condition_of_a_row_does_not_filter_its_100_percent(
    base: str, place: str
) -> None:
    where: dict[str, Any] = {"row_groups": "AVISIT"}
    if place == "columns":
        where = {"columns": ["TRT01A", "AVISIT"], "per_subject": {"AVISIT": "each"}}
    visits = ["Week 8", "Week 16", "Week 24"]
    table = pilot_safety().table(
        pilot("adlb"), where={"PARAMCD": "ALT"}, **share_of(base),
        levels={"AVISIT": visits}, **where,
    )  # fmt: skip
    page = only_page(
        table.add_count(rows={"High": {"ANRIND": "HIGH"}}, stats="n/N (%)")
    )
    data = alt()

    def want(arm: str, visit: str) -> str:
        here = data[(data["TRT01A"] == arm) & (data["AVISIT"] == visit)]
        return of(subjects(here[here["ANRIND"] == "HIGH"]), subjects(here))

    if place == "row_groups":
        assert [cells for _, cells in page.rows] == [
            [want(arm, visit) for arm in ARMS] for visit in visits
        ]
    else:
        assert page.rows[0][1] == [want(arm, visit) for arm in ARMS for visit in visits]
    assert want("Placebo", "Week 8").startswith("4/72 (5.6)")


def test_a_row_condition_and_every_other_base() -> None:
    """Serious events in the terms: S01 has Rash and S06 has Headache."""
    table = safety().table(EVENTS)

    def cells(term: str, base: str) -> list[str]:
        page = only_page(
            table.add_count(
                "term",
                inside="class",
                where={"serious": "Y"},
                **share_of(base),
                stats="n/N (%)",
            )
        )
        return row(page, term)

    assert cells("Rash", "column_n") == ["1/4 (25.0)", "0/5"]
    # with a serious event of this class: S01 | nobody, and nobody | S06
    assert cells("Rash", "class") == ["1/1 (100)", "0/0 (-)"]
    assert cells("Headache", "class") == ["0/0 (-)", "1/1 (100)"]
    assert cells("Allergy", "class") == ["1/1 (100)", "0/0 (-)"]
    # with a record that meets where=, a serious one: S01 | S06
    assert cells("Headache", "with_record") == ["0/1", "1/1 (100)"]
    # the row itself is what adds up: only its serious events
    assert cells("Headache", "row_total") == ["0/1", "1/1 (100)"]


def test_non_missing_are_those_with_a_value_among_what_the_row_counts() -> None:
    table = safety().table(EVENTS)
    table = table.add_count(
        "related", where={"serious": "N"}, denominator="with_value", stats="n/N (%)"
    )
    page = only_page(table)
    # not serious, with a known relation: S01 S02 S03 S04 | S05 S07 S08
    assert row(page, "NOT RELATED") == ["3/4 (75.0)", "2/3 (66.7)"]
    assert "the subjects with a value (serious: N)" in " ".join(page.notes)


def test_a_test_with_several_visits_is_100_percent_at_all_of_them() -> None:
    data = pilot("adlb")
    data = data[data["PARAMCD"].isin(["ALT", "CREAT"])]
    table = pilot_safety().table(
        data, row_groups=["PARAMCD", "AVISIT"], denominator_by="PARAMCD",
        levels={"AVISIT": ["Week 8", "Week 24"]}, count_stats="n/N (%)",
    )  # fmt: skip
    page = only_page(table.add_count(rows={"High": {"ANRIND": "HIGH"}}))
    people = pilot("adsl").query("SAFFL == 'Y'")[["USUBJID", "TRT01A"]]
    data = data.merge(people, on="USUBJID")
    want = []
    for test in ("ALT", "CREAT"):
        for visit in ("Week 8", "Week 24"):
            cells = []
            for arm in ARMS:
                whole = data[(data["PARAMCD"] == test) & (data["TRT01A"] == arm)]
                high = whole[(whole["AVISIT"] == visit) & (whole["ANRIND"] == "HIGH")]
                cells.append(of(subjects(high), subjects(whole)))
            want.append(cells)
    assert [cells for _, cells in page.rows if any(cells)] == want


def test_the_note_names_all_sections_of_the_100_percent() -> None:
    table = pilot_safety().table(
        pilot("adlb"), row_groups=["PARAMCD", "AVISIT"], denominator_by="AVISIT"
    )
    page = only_page(table.add_count(rows={"High": {"ANRIND": "HIGH"}}))
    said = "the subjects with a record of the same PARAMCD and AVISIT."
    assert said in page.notes[-1]


def test_a_comparison_has_the_100_percent_of_the_cells() -> None:
    """At week 8: 4 of 72 with Placebo against 3 of 52 with the high dose, or so."""
    table = pilot_safety().table(
        pilot("adlb"),
        where={"PARAMCD": "ALT"},
        row_groups="AVISIT",
        denominator_by="AVISIT",
    )
    table = table.add_count(rows={"High": {"ANRIND": "HIGH"}})
    table = table.add_comparison("difference", "p-value", reference="Placebo")
    data = alt()
    here = data[data["AVISIT"] == "Week 8"]
    n, whole = {}, {}
    for arm in ARMS:
        own = here[here["TRT01A"] == arm]
        n[arm], whole[arm] = subjects(own[own["ANRIND"] == "HIGH"]), subjects(own)
    cells = next(cells for label, cells in only_page(table).rows if label == "Week 8")
    high = "Xanomeline High Dose"
    said = 100 * (n[high] / whole[high] - n["Placebo"] / whole["Placebo"])
    assert f"{said:.1f}" in cells
    counts = [[n[arm], whole[arm] - n[arm]] for arm in (high, "Placebo")]
    p = stats.chi2_contingency(counts, correction=False).pvalue
    assert f"{p:.3f}" in cells


# ---- the row itself


def test_a_row_cannot_be_its_own_100_percent() -> None:
    births = pilot("births")
    table = ts.table(births, id="mother", columns="low_weight", denominator_by="race")
    stops(lambda: table.add_count("race"), "race is the row itself", '"row_total"')
    stops(
        lambda: safety().table(EVENTS).add_count(
            "term", inside="class", denominator_by="term"
        ),
        "term is the row itself", "leave denominator_by= out",
    )  # fmt: skip


def test_a_row_is_100_percent_for_its_columns_or_its_condition() -> None:
    """The shift from a grade, and the serious events of a term."""
    table = safety().table(EVENTS).add_count(
        "term", where={"serious": "Y"}, denominator_by="term", stats="n/N (%)"
    )  # fmt: skip
    assert row(only_page(table), "Headache") == ["0/2", "1/3 (33.3)"]
    grades = safety().table(EVENTS, columns=["arm", "grade"], denominator_by="term",
                            per_subject={"grade": "highest"})  # fmt: skip
    page = only_page(grades.add_count("term"))
    assert "1 (50.0)" in rows(page, "Headache")[0]
    # without a percentage nothing can be wrong
    only_page(
        safety().table(EVENTS, denominator_by="term").add_count("term", stats="n")
    )
    assert {*TERMS} == {*EVENTS["term"]}


# ---- a cell prints as it is written


@pytest.mark.parametrize(
    "of, said",
    [
        ("with_record", "100 % is the subjects with a record."),
        ("row_total", "100 % is the total of the row"),
        ("class", "100 % is the subjects with a record of the same class"),
        ("with_value", "100 % is the subjects with a value."),
    ],
)
def test_n_and_percent_never_print_another_number(of: str, said: str) -> None:
    table = safety().table(EVENTS)
    words: Any = {"inside": "class", **share_of(of)}
    plain = only_page(table.add_count("term", **words))
    assert said in " ".join(plain.notes)
    assert not any("/" in cell for _, cells in plain.rows for cell in cells)
    whole = only_page(table.add_count("term", stats="n/N (%)", **words))
    assert said in " ".join(whole.notes)
    for (_, short), (_, long) in zip(plain.rows, whole.rows, strict=True):
        assert short == [re.sub(r"/\d+", "", cell) for cell in long]


def test_subjects_at_risk_change_no_cell_and_a_note_names_them() -> None:
    """Men: S03 S04 | S08 S09. Of them S08 has a rash."""
    table = safety().table(EVENTS).add_count("term", at_risk={"Rash": {"sex": "M"}})
    page = only_page(table)
    assert row(page, "Rash") == ["0", "1 (50.0)"]
    assert "Rash: 100 % is the subjects at risk (sex: M)." in page.notes


def test_steps_with_another_100_percent_print_as_written_too() -> None:
    """S04 has no race, so 100 % is 3 subjects of Placebo."""
    table = safety().table().add_count("sex")
    page = only_page(table.add_count("race", denominator="with_value"))
    assert row(page, "F") == ["2 (50.0)", "3 (60.0)"]
    assert row(page, "Asian") == ["1 (33.3)", "2 (40.0)"]
    assert page.notes == ["race: 100 % is the subjects with a value."]


# ---- one note for steps that differ only in where=

RECORD = "with_record"
ONE = "100 % is the subjects with a record for the label above the rows."


def shares(table: Any) -> list[str]:
    """The notes on 100 %."""
    return [note for note in only_page(table).notes if "100 %" in note]


def each_class(*classes: str, **words: Any) -> Any:
    """A step for each class of terms, with the class as its label."""
    table = safety().table(EVENTS, denominator=RECORD)
    for name in classes:
        where = {"class": name}
        table = table.add_count("term", label=f"{name} events", where=where, **words)
    return table


def test_one_note_for_steps_with_another_where() -> None:
    table = each_class("Allergy", "Nervous system")
    page = only_page(table)
    assert shares(table) == [f"Percentages: {ONE}"]
    allergy = EVENTS[EVENTS["class"] == "Allergy"].merge(SUBJECTS, on="id")
    some = allergy.groupby("arm")["id"].nunique()
    rash = allergy[allergy["term"] == "Rash"].groupby("arm")["id"].nunique()
    want = [n_percent(int(rash.get(x, 0)), int(some[x])) for x in ("Placebo", "Drug")]
    assert row(page, "Rash") == want
    assert "(class: Allergy)" in table.explain("Rash", "Drug").text


def test_one_note_also_for_blocks_and_beside_rows_of_all_subjects() -> None:
    def block(name: str) -> Any:
        return safety().table(EVENTS, denominator=RECORD).add_count(
            "term", where={"class": name}
        )  # fmt: skip

    both = ts.concat({name: block(name) for name in ("Allergy", "Nervous system")})
    assert shares(both) == [f"Percentages: {ONE}"]
    start = safety().table(EVENTS).add_count(rows="Any event")
    for name in ("Allergy", "Nervous system"):
        start = start.add_count(
            "term", label=name, where={"class": name}, denominator=RECORD
        )
    assert shares(start) == [f"Allergy and Nervous system: {ONE}"]


def test_one_step_or_a_step_without_a_label_keeps_its_codes() -> None:
    codes = "100 % is the subjects with a record (class: Allergy)."
    assert shares(each_class("Allergy")) == [f"Percentages: {codes}"]
    every = each_class("Allergy").add_count("sev", label="Grade")
    assert shares(every) == [
        f"Allergy events: {codes}", "Grade: 100 % is the subjects with a record.",
    ]  # fmt: skip
    plain = each_class("Allergy").add_count("term", where={"class": "Nervous system"})
    notes = " ".join(shares(plain))
    assert codes in notes and "(class: Nervous system)" in notes
    same = each_class("Allergy").add_count(
        "term", label="Allergy events", where={"class": "Nervous system"}
    )
    notes = " ".join(shares(same))
    assert codes in notes and "(class: Nervous system)" in notes


def test_a_value_and_a_record_are_two_notes() -> None:
    table = each_class("Allergy", "Nervous system").add_count(
        "sev", label="Grade", where={"class": "Allergy"}, denominator="with_value"
    )
    assert shares(table) == [
        f"Allergy events and Nervous system events: {ONE}",
        "Grade: 100 % is the subjects with a value (class: Allergy).",
    ]


def test_one_note_for_labels_with_several_conditions_each() -> None:
    table = safety().table(EVENTS, denominator=RECORD)
    for name in ("Allergy", "Nervous system"):
        rows_ = {f"{name}: any": {}, f"{name}: serious": {"serious": "Y"}}
        table = table.add_count(label=name, where={"class": name}, rows=rows_)
    assert shares(table) == [f"Percentages: {ONE}"]
    assert shares(table.add_count(label="Any", rows={"Any event": {}})) == [
        f"Allergy and Nervous system: {ONE}",
        "Any: 100 % is the subjects with a record.",
    ]


# ---- where= of a step chooses who is 100 %, in every layout -------------------------

NOT_SEVERE: Any = {"where": {"sev": ["MILD", "MODERATE"]}, "denominator_by": "class"}
"""S06 has one event of the nervous system, a severe headache. So among those with an
event there that is not severe are S01, S03, S04 | S05, S07."""
BY_HAND = {
    "Nervous system": ["3/3 (100)", "2/2 (100)"],
    "Dizziness": ["1/3 (33.3)", "1/2 (50.0)"],
    "Headache": ["2/3 (66.7)", "2/2 (100)"],
    "Itching": ["2/3 (66.7)", "0/2"],
}
WORST = {"per_subject": {"sev": ["MILD", "MODERATE", "SEVERE"]}}


@pytest.mark.parametrize("of_step", [{}, WORST])
@pytest.mark.parametrize("of_table", [{}, WORST])
def test_a_filter_chooses_who_is_100_percent_of_a_class(
    of_step: Any, of_table: Any
) -> None:
    table = safety().table(EVENTS, **of_table)
    page = only_page(
        table.add_count(
            "term", inside="class", stats="n/N (%)", **NOT_SEVERE, **of_step
        )
    )
    assert {name: row(page, name) for name in BY_HAND} == BY_HAND
    assert "same class (sev: MILD or MODERATE)." in " ".join(page.notes)


def test_it_does_so_in_sections_of_the_class() -> None:
    step: Any = {"stats": "n/N (%)", **NOT_SEVERE}
    for table in (
        safety().table(EVENTS, row_groups="class").add_count("term", **step),
        safety().table(EVENTS).add_count("term", row_groups="class", **step),
    ):
        page = only_page(table)
        for name in ("Dizziness", "Headache", "Itching"):
            assert row(page, name) == BY_HAND[name]


def test_it_does_so_within_each_sex() -> None:
    """Women with such an event of the nervous system: S01 | S05 S07, of all: S06 too.
    Men: S03 S04 | nobody."""
    step: Any = {"inside": "class", "stats": "n/N (%)", **NOT_SEVERE}
    tables = (
        safety().table(EVENTS, row_groups="sex").add_count("term", **step),
        safety().table(EVENTS).add_count("term", row_groups="sex", **step),
    )
    for table in tables:
        women, men = rows(only_page(table), "Headache")
        assert women == ["1/1 (100)", "2/2 (100)"]
        assert men == ["1/2 (50.0)", "0/0 (-)"]


def test_a_filter_of_the_subjects_leaves_the_100_percent_of_a_subject_column() -> None:
    """Women: S01 S02 | S05 S06 S07. With a severe event: S01 | S06."""
    table = safety().table(EVENTS, row_groups="sex", denominator_by="sex")
    page = only_page(table.add_count(rows="Severe", where={"sev": "SEVERE"}))
    assert rows(page, "Severe")[0] == ["1 (50.0)", "1 (33.3)"]


def test_a_row_with_only_a_filter_would_be_its_own_100_percent() -> None:
    """As with `"with_record"`: the message shows the condition of the row."""
    table = safety().table(EVENTS, row_groups="class", denominator_by="class")
    stops(
        lambda: table.add_count(rows="Mild", where={"sev": "MILD"}),
        "class", "'Mild' would always be 100 %", r'rows=\{"Mild": \{"sev": "MILD"\}\}',
    )  # fmt: skip
    page = only_page(table.add_count(rows={"Mild": {"sev": "MILD"}}, stats="n/N (%)"))
    assert row(page, "Allergy") == ["3/3 (100)", "1/2 (50.0)"]
    assert row(page, "Nervous system") == ["1/3 (33.3)", "1/3 (33.3)"]


# ---- the rows above the one that is 100 %, and the condition of the row


SEVERE: dict[str, Any] = {"where": {"AESEV": "SEVERE"}, "stats": "n/N (%)"}
GENERAL = "General disorders and administration site conditions"


def merged() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The safety subjects, and their events with the data of the subject."""
    people = pilot("adsl")
    people = people[people["SAFFL"] == "Y"][["USUBJID", "TRT01A", "SEX", "RACE"]]
    own = pilot("adae")[["USUBJID", "AEBODSYS", "AEDECOD", "AESEV"]]
    return people, own.merge(people, on="USUBJID")


def shares_of(whole: pd.DataFrame, events: pd.DataFrame) -> list[str]:
    severe = events[events["AESEV"] == "SEVERE"]
    return [
        of(
            severe[severe["TRT01A"] == arm]["USUBJID"].nunique(),
            whole[whole["TRT01A"] == arm]["USUBJID"].nunique(),
        )
        for arm in ARMS
    ]


def squeezed(cells: list[str]) -> list[str]:
    return [cell.replace("( ", "(").replace("/ ", "/") for cell in cells]


def test_a_class_above_the_terms_is_its_own_100_percent() -> None:
    """It was 7/86, all subjects with any event, and no note said so."""
    _, events = merged()
    table = pilot_safety().table(pilot("adae")).add_count(
        "AEDECOD", inside="AEBODSYS", denominator_by="AEDECOD", **SEVERE
    )  # fmt: skip
    page = only_page(table)
    own = events[events["AEBODSYS"] == GENERAL]
    assert squeezed(row(page, GENERAL)) == shares_of(own, own)
    assert row(page, GENERAL)[1].startswith("7/51")
    itch = events[events["AEDECOD"] == "Application site pruritus"]
    assert squeezed(row(page, "Application site pruritus")) == shares_of(itch, itch)
    assert (
        "Percentages: 100 % is the subjects with a record of the same AEBODSYS or "
        "AEDECOD, with or without AESEV: SEVERE."
    ) in page.notes
    said = table.explain(GENERAL, "Xanomeline Low Dose").text
    want = "100 % is 51 subjects: the subjects with a record of the same AEBODSYS, with"
    assert want in said


def test_a_sex_above_the_terms_is_its_own_100_percent() -> None:
    _, events = merged()
    table = pilot_safety().table(pilot("adae")).add_count(
        "AEDECOD", inside="SEX", denominator_by="AEDECOD", **SEVERE
    )  # fmt: skip
    women = events[events["SEX"] == "F"]
    assert squeezed(row(only_page(table), "F")) == shares_of(women, women)


def test_a_race_above_the_sex_is_its_own_100_percent() -> None:
    """All subjects of the race, also those without an event, as in the rows below."""
    people, events = merged()
    table = pilot_safety().table(pilot("adae")).add_count(
        "SEX", inside="RACE", denominator_by="SEX", **SEVERE
    )  # fmt: skip
    page = only_page(table)
    white = people[people["RACE"] == "White"]
    assert squeezed(row(page, "White")) == shares_of(
        white, events[events["RACE"] == "White"]
    )
    assert "Percentages: 100 % is the subjects with the same RACE or SEX." in page.notes
    said = table.explain("White", "Xanomeline Low Dose").text
    assert "100 % is 90 subjects: the subjects with the same RACE." in said


def test_a_class_above_the_sex_has_all_subjects_as_100_percent() -> None:
    people, events = merged()
    table = pilot_safety().table(pilot("adae")).add_count(
        "SEX", inside="AEBODSYS", denominator_by="SEX", **SEVERE
    )  # fmt: skip
    page = only_page(table)
    own = events[events["AEBODSYS"] == GENERAL]
    assert squeezed(row(page, GENERAL)) == shares_of(people, own)
    assert "Percentages: 100 % is the subjects with the same SEX." in page.notes
    said = table.explain(GENERAL, "Xanomeline Low Dose").text
    assert "100 % is 96 subjects: all subjects of this column and page." in said


def test_the_note_names_the_condition_of_the_row() -> None:
    """With ``denominator_by`` the term, ``where=`` does not choose the 100 %."""
    table = safety().table(EVENTS)
    words: Any = {"where": {"serious": "Y"}, "denominator_by": "term"}
    first = only_page(table.add_count("term", **words))
    own = only_page(safety().table().add_summary("age", stats="mean").add_count(
        "term", data=EVENTS, **words))  # fmt: skip
    said = (
        "100 % is the subjects with a record of the same term, with or without "
        "serious: Y."
    )
    assert f"Percentages: {said}" in first.notes
    assert any(note.endswith(said) for note in own.notes)
    assert row(first, "Headache") == row(own, "Headache") == ["0", "1 (33.3)"]
    # also beside a step that has these records without the condition
    both = safety().table().add_count("term", label="Terms", data=EVENTS, **words)
    both = both.add_count("class", data=EVENTS, denominator="with_record")
    assert f"Terms: {said}" in only_page(both).notes


def test_a_step_with_data_of_its_own_names_its_condition() -> None:
    """The same step on ``table(EVENTS)`` names it."""
    words: Any = {"where": {"serious": "Y"}, "denominator": "with_record"}
    want = "100 % is the subjects with a record (serious: Y)."
    for table in (safety().table(EVENTS).add_count("term", **words),
                  safety().table().add_count("term", data=EVENTS, **words)):
        assert f"Percentages: {want}" in only_page(table).notes


# ---- a row group without its N


def test_a_row_group_without_its_n_says_what_100_percent_is() -> None:
    """3 of the 4 subjects of arm A are women, so 1 of 3 is 33.3 %, beside N=4."""
    data = pd.DataFrame({
        "id": range(8), "arm": [*"AAAABBBB"], "sex": [*"FFFMFMMM"],
        "ill": [1, 0, 0, 1, 1, 0, 1, 0],
    })  # fmt: skip
    table = ts.table(data, id="id", columns="arm", row_groups="sex").add_count("ill")
    said = "Percentages: 100 % is the subjects of the same sex."
    assert "1 ( 33.3)" in str(table) and said not in str(table)
    assert said in str(table.row_groups(n=False))
    assert said not in str(table.row_groups(n=False).row_groups(n=True))
    assert said not in str(table.column_headers(n=False))
    other = table.add_count("arm", denominator="with_record").row_groups(n=False)
    text = " ".join(str(other).split())
    assert "Percentages without another note: 100 % is the subjects of the same" in text
    assert "arm: 100 % is the subjects with a record of the same sex." in text
    rows = ts.table(data, count_rows=True, columns="arm", row_groups="sex")
    text = str(rows.add_count("ill").row_groups(n=False))
    assert "Percentages: 100 % is the records of the same sex." in text
    means = ts.table(data, id="id", columns="arm", row_groups="sex").add_summary("ill")
    assert "100 %" not in str(means.row_groups(n=False))
    own = table.add_count("ill", label="All", row_groups=[], stats="n")
    assert "100 %" not in str(
        ts.table(data, id="id", columns="arm").add_count("ill").row_groups(n=False)
    ) and said in str(own.row_groups(n=False))
