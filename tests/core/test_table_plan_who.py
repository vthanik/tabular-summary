"""The plan: "Subject data and N", "Who is counted", "What people write by instinct"."""

from __future__ import annotations

import inspect

import pandas as pd
import polars as pl
import pytest
from table_data import (
    CLASSES,
    EVENTS,
    GRADES,
    SEVERITY,
    SUBJECTS,
    TERMS,
    VISITS,
    InputError,
    cell,
    content,
    everything,
    full_rows,
    labels,
    n_of,
    n_percent,
    only_page,
    order,
    ordered,
    pilot,
    pilot_safety,
    place,
    row,
    rows,
    safety,
    stops,
)

import tabsummary as ts

# ---- the words of the plan, no more and no less


def words_of(function) -> set[str]:
    kinds = (inspect.Parameter.VAR_KEYWORD, inspect.Parameter.VAR_POSITIONAL)
    found = inspect.signature(function).parameters.values()
    return {p.name for p in found if p.kind not in kinds and p.name != "self"}


def test_each_step_has_the_words_of_the_plan_and_no_other():
    table = {"data", "where", "columns", "row_groups", "subgroups", "pages", "total",
             "denominator", "denominator_by", "per_subject", "levels", "labels",
             "count_stats", "summary_stats", "na_values", "layout", "stats_in_columns",
             "variables_in_columns"}  # fmt: skip
    assert words_of(safety().table) == table
    assert words_of(ts.table) == table | {
        "id",
        "one_row_per_subject",
        "count_rows",
        "weight",
    }
    one = safety().table()
    records = {"data", "where", "per_subject", "row_groups"}
    assert words_of(one.add_count) == records | {
        "inside", "rows", "yes", "label", "stats", "denominator", "denominator_by",
        "at_risk", "at_least", "top", "sort", "sort_by", "id", "count_rows",
    }  # fmt: skip
    assert words_of(one.add_summary) == records | {"stats", "label", "id", "count_rows"}
    assert words_of(ts.concat) == {"tables"}


def test_subject_data_has_the_words_of_the_plan_and_no_other():
    assert words_of(ts.subject_data) == {
        "data", "id", "one_row_per_subject", "by", "where", "levels", "labels",
        "crossover", "count_stats",
        "summary_stats", "na_values",
    }  # fmt: skip


@pytest.mark.parametrize(
    ("word", "value"),
    [
        ("label", "Safety"),
        ("population", "Safety"),
        ("total", True),
        ("pool", {"Both": ["Placebo", "Drug"]}),
        ("weights", "w"),
        ("strata", "site"),
        ("clusters", "site"),
    ],
)
def test_a_removed_word_of_subject_data_stops(word, value):
    with pytest.raises((TypeError, InputError), match=word):
        safety(**{word: value})


def test_each_step_gives_a_new_table():
    first = safety().table(EVENTS).add_count(rows="Any event")
    second = first.add_count("term")
    assert labels(only_page(first)) == ["Any event"]
    assert "Rash" in labels(only_page(second))


def test_polars_gives_the_same_table():
    said = {"id": "id", "by": "arm", "where": {"safe": "Y"}}
    pandas = ts.subject_data(SUBJECTS, **said).table(EVENTS)
    polars = ts.subject_data(pl.from_pandas(SUBJECTS), **said)
    polars = polars.table(pl.from_pandas(EVENTS))
    a, b = (t.add_count("term", inside="class") for t in (pandas, polars))
    assert content(a) == content(b)


# ---- Subject data and N


def test_safety_subjects_are_n_and_a_subject_without_events_too():
    page = only_page(safety().table(EVENTS).add_count("term"))
    assert n_of(page) == {"Placebo": 4, "Drug": 5}  # S09 has no event


def test_efficacy_subjects_have_their_own_n_and_treatment():
    """Planned treatment: S09 is Placebo. S02 and S03 are not in the analysis."""
    efficacy = safety(by="planned", where={"eff": "Y"}, levels={})
    page = only_page(efficacy.table(EVENTS).add_count("term"))
    assert n_of(page) == {"Placebo": 3, "Drug": 4}  # S01 S04 S09 | S05 to S08
    assert cell(page, "Headache", "Placebo") == "1 (33.3)"  # S01
    assert cell(page, "Headache", "Drug") == "3 (75.0)"  # S05 S06 S07


def test_subjects_of_one_stage_are_one_more_subject_data():
    stage_3 = safety(where={"safe": "Y", "stage": "III"})
    page = only_page(stage_3.table(EVENTS).add_count("term"))
    assert n_of(page) == {"Placebo": 4, "Drug": 2}  # S05 S09
    assert cell(page, "Headache", "Drug") == "1 (50.0)"  # S05


def test_pages_by_country_count_n_of_each_country():
    table = safety().table(EVENTS, pages="country").add_count("term")
    pages = {p.label.split(": ")[-1]: p for p in table.pages}
    assert {name: n_of(p) for name, p in pages.items()} == {
        "Italy": {"Placebo": 1, "Drug": 1},  # S02 | S07
        "Japan": {"Placebo": 2, "Drug": 2},  # S03 S04 | S06 S09
        "Spain": {"Placebo": 1, "Drug": 2},  # S01 | S05 S08
    }
    assert row(pages["Spain"], "Headache") == ["1 (100)", "1 (50.0)"]  # S01 | S05
    assert row(pages["Japan"], "Headache") == ["1 (50.0)", "1 (50.0)"]  # S03 | S06


def test_pages_by_two_columns_count_n_of_each_combination():
    table = safety().table(EVENTS, pages=["region", "sex"]).add_count(rows="Any")
    said = [[part.split(": ")[-1] for part in p.label.split(", ")] for p in table.pages]
    assert said == [["Asia", "F"], ["Asia", "M"], ["Europe", "F"], ["Europe", "M"]]
    have = [{k: n for k, n in n_of(p).items() if n} for p in table.pages]
    assert have == [
        {"Drug": 1},  # S06
        {"Placebo": 2, "Drug": 1},  # S03 S04 | S09
        {"Placebo": 2, "Drug": 2},  # S01 S02 | S05 S07
        {"Drug": 1},  # S08
    ]


def test_columns_below_the_treatment_count_n_of_each_combination():
    table = safety().table(EVENTS, columns=["arm", "stage"]).add_count("term")
    page = only_page(table)
    have = {key: n for key, n in n_of(page).items() if n}
    assert have == {
        ("Placebo", "III"): 4,
        ("Drug", "III"): 2,  # S05 S09
        ("Drug", "IV"): 3,  # S06 S07 S08
    }
    assert cell(page, "Headache", "Drug", "III") == "1 (50.0)"  # S05
    assert cell(page, "Headache", "Drug", "IV") == "2 (66.7)"  # S06 S07
    # N stands below the last subject column only
    assert page.columns[place(page, "Drug", "IV")] == ("Drug", "IV\nN=3")


def test_columns_can_be_any_column_of_the_subjects():
    page = only_page(safety().table(EVENTS, columns="sex").add_count("term"))
    assert n_of(page) == {"F": 5, "M": 4}
    assert cell(page, "Headache", "F") == "4 (80.0)"  # S01 S05 S06 S07
    assert cell(page, "Headache", "M") == "1 (25.0)"  # S03


def test_n_stands_on_its_own_line_below_the_treatment():
    page = only_page(safety().table(EVENTS).add_count("term"))
    assert list(page.columns) == [("Placebo\nN=4",), ("Drug\nN=5",)]
    assert page.label is None


def test_n_stands_below_the_treatment_and_not_below_a_grade():
    table = safety().table(EVENTS, columns=["arm", "grade"], levels={"grade": GRADES},
                           per_subject={"grade": "highest"})  # fmt: skip
    page = only_page(table.add_count("term"))
    assert list(page.columns) == [
        (f"{arm}\nN={n}", grade) for arm, n in [("Placebo", 4), ("Drug", 5)]
        for grade in GRADES
    ]  # fmt: skip


def test_splitting_by_visit_does_not_change_n():
    table = safety().table(VISITS, where={"param": "Weight"}, row_groups="visit")
    page = only_page(table.add_summary("value"))
    assert n_of(page) == {"Placebo": 4, "Drug": 5}  # S04 and S09 missed week 10


def test_without_by_all_subjects_are_one_column():
    page = only_page(safety(by=None, levels={}).table(EVENTS).add_count("term"))
    assert list(n_of(page).values()) == [9]
    assert row(page, "Headache") == ["5 (55.6)"]


def test_n_of_the_pilot_study():
    page = only_page(pilot_safety().table(pilot("adae")).add_count("AEDECOD"))
    assert n_of(page) == {
        "Placebo": 86, "Xanomeline Low Dose": 96, "Xanomeline High Dose": 72,
    }
    page = only_page(pilot_safety(by="TRT01P").table().add_count("SEX"))
    assert n_of(page) == {
        "Placebo": 86, "Xanomeline Low Dose": 84, "Xanomeline High Dose": 84,
    }


def test_n_of_the_pilot_study_for_each_sex():
    said = {"SEX": "Sex"}
    table = pilot_safety().table(pilot("adae"), pages="SEX", labels=said)
    table = table.add_count(rows="Any")
    assert {p.label: n_of(p) for p in table.pages} == {
        "Sex: F": {
            "Placebo": 53, "Xanomeline Low Dose": 55, "Xanomeline High Dose": 35,
        },
        "Sex: M": {
            "Placebo": 33, "Xanomeline Low Dose": 41, "Xanomeline High Dose": 37,
        },
    }
    adsl = pilot("adsl")
    ill = adsl[adsl["USUBJID"].isin(pilot("adae")["USUBJID"])]
    for page, sex in zip(table.pages, "FM", strict=True):
        for arm, n in n_of(page).items():
            count = ((ill["SEX"] == sex) & (ill["TRT01A"] == arm)).sum()
            assert cell(page, "Any", arm) == n_percent(count, n)


# ---- The three rules of page 1


def test_where_of_the_table_filters_records_and_keeps_n():
    page = only_page(
        safety().table(EVENTS, where={"teae": "Y"}).add_count("term")
    )  # fmt: skip
    assert n_of(page) == {"Placebo": 4, "Drug": 5}
    assert row(page, "Dizziness") == ["0", "1 (20.0)"]  # that of S04 was before


def test_where_of_a_row_picks_who_is_counted_and_keeps_n():
    table = safety().table().add_count(rows="Women", where={"sex": "F"})
    assert row(only_page(table), "Women") == ["2 (50.0)", "3 (60.0)"]
    table = safety().table(EVENTS).add_count("term", where={"sex": "F"})
    assert row(only_page(table), "Headache") == ["1 (25.0)", "3 (60.0)"]


# ---- Who is counted


def test_an_id_that_is_nowhere_in_the_subjects_stops_and_is_named():
    more = pd.concat([EVENTS, EVENTS.iloc[[0]].assign(id="S99")])
    stops(lambda: safety().table(more).add_count("term"), "S99")


def test_id_001_is_not_id_1():
    people = pd.DataFrame({"id": [1, 2], "arm": ["A", "B"]})
    events = pd.DataFrame({"id": ["001", "002"], "term": ["Rash", "Rash"]})
    subjects = ts.subject_data(people, id="id", by="arm")
    stops(lambda: subjects.table(events).add_count("term"), "001")


def test_records_of_a_screen_failure_are_left_out():
    page = only_page(safety().table(EVENTS).add_count("term"))
    # Placebo S01 S03, Drug S05 S06 S07. S10 has a headache too, but no treatment.
    assert row(page, "Headache") == ["2 (50.0)", "3 (60.0)"]
    page = only_page(safety(by=None, levels={}).table(EVENTS).add_count("term"))
    assert row(page, "Headache") == ["5 (55.6)"]


def test_a_value_that_the_data_do_not_have_stops_in_the_subject_data():
    stops(lambda: safety(where={"safe": "Yes"}).table().add_count("sex"), "Yes", "'Y'",
          "'N'")  # fmt: skip


def test_a_value_that_the_data_do_not_have_stops_in_the_table():
    stops(lambda: safety().table(EVENTS, where={"teae": "Yes"}).add_count("term"),
          "teae", "Yes", "'Y'", "'N'")  # fmt: skip


def test_a_value_that_the_data_do_not_have_stops_in_a_row():
    stops(lambda: safety().table(EVENTS).add_count(rows="S", where={"serious": "Yes"}),
          "serious", "Yes", "'Y'", "'N'")  # fmt: skip


def test_a_trial_without_a_serious_event_prints_0_if_the_values_are_listed():
    quiet = EVENTS.assign(serious="N")
    ask = {"rows": "Serious", "where": {"serious": "Y"}}
    stops(lambda: safety().table(quiet).add_count(**ask), "serious", "levels")
    table = safety().table(quiet, levels={"serious": ["Y", "N"]}).add_count(**ask)
    assert row(only_page(table), "Serious") == ["0", "0"]


def test_an_empty_text_is_missing_as_in_sas():
    table = safety().table().add_count(rows="Unknown", where={"race": None})
    assert row(only_page(table), "Unknown") == ["1 (25.0)", "0"]  # S04
    table = safety().table().add_count(rows="Unknown", where={"weight": None})
    assert row(only_page(table), "Unknown") == ["0", "1 (20.0)"]  # S09


def test_not_missing_is_the_opposite_of_none():
    table = safety().table().add_count(rows="Known", where={"race": "not missing"})
    assert row(only_page(table), "Known") == ["3 (75.0)", "5 (100)"]


def test_not_equal_keeps_the_empty_values_and_a_note_says_how_many():
    table = safety().table(EVENTS).add_count(
        rows="Maybe related", where={"related": "!=NOT RELATED"}
    )  # fmt: skip
    page = only_page(table)
    # RELATED: S01 | S05 S07 S08. Empty: one record of S03
    assert row(page, "Maybe related") == ["2 (50.0)", "3 (60.0)"]
    notes = [n for n in page.notes if "related" in n and "missing" in n.lower()]
    assert len(notes) == 1 and "1" in notes[0], page.notes


def test_an_empty_treatment_stops():
    stops(lambda: safety(where=None, levels={}).table().add_count("sex"), "arm",
          "missing|empty")  # S10  # fmt: skip


def test_an_empty_treatment_is_looked_at_after_where():
    assert n_of(only_page(safety().table().add_count("sex"))) == {
        "Placebo": 4, "Drug": 5,
    }  # fmt: skip


def test_missing_is_the_last_page():
    table = safety().table(EVENTS, pages="race").add_count(rows="Any")
    names = [p.label.split(": ")[-1] for p in table.pages]
    assert names == ["Asian", "White", "Missing"]
    assert n_of(table.pages[-1])["Placebo"] == 1  # S04


def test_missing_is_the_last_row():
    page = only_page(safety().table().add_count("race"))
    assert order(page, "Asian", "White", "Missing") == ["Asian", "White", "Missing"]
    assert row(page, "Missing") == ["1 (25.0)", "0"]  # S04, of N
    page = only_page(safety().table(EVENTS).add_count("related"))
    assert order(page, "NOT RELATED", "RELATED", "Missing")[-1] == "Missing"
    assert row(page, "Missing") == ["1 (25.0)", "0"]  # S03


def test_missing_is_the_last_column():
    page = only_page(safety().table(columns="race").add_count("sex"))
    assert n_of(page) == {"Asian": 3, "White": 5, "Missing": 1}
    assert list(n_of(page)) == ["Asian", "White", "Missing"]


def test_missing_is_the_last_section():
    table = safety().table(row_groups="race").add_count(rows="Anybody")
    page = only_page(table.add_count(rows="Men", where={"sex": "M"}))
    assert len(rows(page, "Anybody")) == 3
    assert [c[0] for c in rows(page, "Anybody")] == ["1 (100)", "2 (100)", "1 (100)"]
    assert [c[0] for c in rows(page, "Men")] == ["1 (100)", "0", "1 (100)"]  # S03, S04


def test_a_column_in_both_files_with_different_values_stops():
    sexes = dict(zip(SUBJECTS["id"], SUBJECTS["sex"], strict=True))
    same = EVENTS.assign(sex=EVENTS["id"].map(sexes))
    table = safety().table(same).add_count(rows="Women", where={"sex": "F"})
    assert row(only_page(table), "Women") == ["2 (50.0)", "3 (60.0)"]
    other = same.assign(sex=same["sex"].where(same["id"] != "S06", "M"))
    stops(lambda: safety().table(other).add_count(rows="W", where={"sex": "F"}), "sex")


def test_the_same_id_twice_stops():
    twice = pd.concat([SUBJECTS, SUBJECTS.iloc[[0]]])
    stops(
        lambda: ts.subject_data(
            twice, id="id", by="arm", where={"safe": "Y"}
        ).table().add_count("sex"),
        "S01", "crossover",
    )  # fmt: skip


CROSSED = pd.DataFrame({"id": [1, 1, 2, 2, 3, 3, 4, 4], "got": ["Drug", "Placebo"] * 4})
GOT = pd.DataFrame(
    {"id": [1, 1, 2, 3], "got": ["Drug", "Placebo", "Drug", "Placebo"],
     "term": ["Headache", "Headache", "Headache", "Rash"]}
)  # fmt: skip


def test_in_a_crossover_trial_a_subject_counts_once_for_each_treatment():
    crossed = ts.subject_data(CROSSED, id="id", by="got", crossover=True)
    page = only_page(crossed.table(GOT).add_count("term"))
    assert n_of(page) == {"Placebo": 4, "Drug": 4}
    assert cell(page, "Headache", "Drug") == "2 (50.0)"  # 1 and 2
    assert cell(page, "Headache", "Placebo") == "1 (25.0)"  # 1
    assert cell(page, "Rash", "Drug") == "0"


def test_the_total_of_a_crossover_trial_counts_a_subject_once():
    crossed = ts.subject_data(CROSSED, id="id", by="got", crossover=True)
    page = only_page(crossed.table(GOT, total="All").add_count("term"))
    assert n_of(page)["All"] == 4
    assert cell(page, "Headache", "All") == "2 (50.0)"  # 1 (twice) and 2


def test_a_subject_with_one_treatment_twice_stops_in_a_crossover_trial_too():
    twice = pd.concat([CROSSED, CROSSED.iloc[[0]]])
    stops(
        lambda: ts.subject_data(twice, id="id", by="got", crossover=True)
        .table(GOT).add_count("term"),
        "got|Drug",
    )  # fmt: skip


def test_where_of_the_table_acts_before_per_subject():
    """Without the severe events the highest of S01 is moderate, and S06 has none."""
    table = safety().table(EVENTS, where={"sev": ["MILD", "MODERATE"]},
                           per_subject={"sev": SEVERITY})  # fmt: skip
    page = only_page(table.add_count("sev"))
    assert row(page, "MILD") == ["2 (50.0)", "1 (20.0)"]  # S02 S03 | S08
    assert row(page, "MODERATE") == ["2 (50.0)", "2 (40.0)"]  # S01 S04 | S05 S07


def test_where_of_a_row_acts_before_per_subject():
    """The highest severity among the events of the nervous system."""
    table = safety().table(EVENTS, per_subject={"sev": SEVERITY})
    page = only_page(table.add_count("sev", where={"class": "Nervous system"}))
    assert row(page, "MILD") == ["1 (25.0)", "1 (20.0)"]  # S03 | S05
    assert row(page, "MODERATE") == ["2 (50.0)", "1 (20.0)"]  # S01 S04 | S07
    assert row(page, "SEVERE") == ["0", "1 (20.0)"]  # S06


def test_a_row_condition_on_the_per_subject_column_acts_after_it():
    """ "MILD" means: the highest is mild. With where= it means: any mild event."""
    table = safety().table(EVENTS, per_subject={"sev": SEVERITY})
    page = only_page(table.add_count(rows={"Mild": {"sev": "MILD"}}))
    assert row(page, "Mild") == ["2 (50.0)", "1 (20.0)"]  # S02 S03, not S01 | S08
    page = only_page(table.add_count(rows="Mild", where={"sev": "MILD"}))
    assert row(page, "Mild") == ["3 (75.0)", "2 (40.0)"]  # S01 S02 S03 | S05 S08


def test_the_highest_is_looked_for_in_each_row():
    """S01 has Rash with grade 3 and Headache with grade 2, and counts in both."""
    table = safety().table(EVENTS, columns=["arm", "grade"], levels={"grade": GRADES},
                           per_subject={"grade": "highest"})  # fmt: skip
    page = only_page(table.add_count("term", inside="class"))
    assert row(page, "Rash") == [
        "0", "0", "1 (25.0)",  # S01
        "1 (20.0)", "1 (20.0)", "0",  # S08, S05
    ]  # fmt: skip
    assert row(page, "Headache") == [
        "1 (25.0)", "1 (25.0)", "0",  # S03, S01
        "1 (20.0)", "1 (20.0)", "1 (20.0)",  # S05, S07, S06
    ]  # fmt: skip
    assert row(page, "Nervous system") == [
        "1 (25.0)", "2 (50.0)", "0",  # S03, S01 S04
        "1 (20.0)", "1 (20.0)", "1 (20.0)",
    ]  # fmt: skip


def test_the_highest_is_looked_for_on_each_page_and_in_each_section():
    """S07 is 66 at week 2 and 71 at week 10, S05 has a pulse of 80."""
    data = VISITS.assign(tens=VISITS["value"] // 10)
    table = safety().table(data, pages="param", row_groups="visit",
                           per_subject={"tens": "highest"})  # fmt: skip
    table = table.add_count(rows="60 to 69", where={"tens": 6})
    table = table.add_count(rows="70 to 79", where={"tens": 7})
    pages = {p.label.split(": ")[-1]: p for p in table.pages}
    assert rows(pages["Weight"], "60 to 69") == [
        ["2 (50.0)", "2 (40.0)"],  # week 2: S01 S02 | S05 S07
        ["2 (50.0)", "1 (20.0)"],  # week 10: S01 S02 | S05
    ]
    assert rows(pages["Weight"], "70 to 79") == [["0", "1 (20.0)"], ["0", "2 (40.0)"]]
    assert rows(pages["Pulse"], "60 to 69")[0] == ["0", "0"]


def test_the_highest_of_a_text_needs_an_order():
    ask = {"per_subject": {"sev": "highest"}}
    stops(lambda: safety().table(EVENTS, **ask).add_count("sev"), "sev", "order",
          "lowest")  # fmt: skip


def test_the_highest_of_a_text_follows_the_order_that_is_given():
    """High, Low, Medium would be the order of the alphabet."""
    words = EVENTS["grade"].map({1: "Low", 2: "Medium", 3: "High"})
    table = safety().table(EVENTS.assign(how=words),
                           per_subject={"how": ["Low", "Medium", "High"]})  # fmt: skip
    page = only_page(table.add_count("how"))
    assert row(page, "Low") == ["2 (50.0)", "1 (20.0)"]  # S02 S03 | S08
    assert row(page, "Medium") == ["1 (25.0)", "2 (40.0)"]  # S04 | S05 S07
    assert row(page, "High") == ["1 (25.0)", "1 (20.0)"]  # S01 | S06


def test_levels_order_the_printing_and_never_decide_what_is_highest():
    turned = {"Severe": "SEVERE", "Not severe": ["MILD", "MODERATE"]}
    table = safety().table(EVENTS, levels={"sev": turned},
                           per_subject={"sev": SEVERITY})  # fmt: skip
    page = only_page(table.add_count("sev"))
    assert order(page, *turned) == ["Severe", "Not severe"]
    assert row(page, "Severe") == ["1 (25.0)", "1 (20.0)"]  # S01 | S06
    assert row(page, "Not severe") == ["3 (75.0)", "3 (60.0)"]


def test_two_values_of_one_subject_stop_where_one_is_needed():
    """Pulse and Weight in one mean: the parameter was forgotten."""
    table = safety().table(VISITS, where={"visit": "Week 2"})
    stops(lambda: table.add_summary("value"), "value", "where=", "per_subject=")


def test_where_or_per_subject_choose_one_value_of_several():
    one = {"visit": "Week 2", "param": "Weight"}
    page = only_page(safety().table(VISITS, where=one).add_summary("value"))
    assert row(page, "mean (sd)")[1].startswith("75.0 ")  # 61 70 66 90 88
    table = safety().table(VISITS, where={"param": "Weight"},
                           per_subject={"value": "highest"})  # fmt: skip
    page = only_page(table.add_summary("value", stats="mean"))
    # 62 65 83 82 | 61 72 71 94 88
    assert full_rows(page) == [["73.0", "77.2"]]


def test_one_subject_in_two_grade_columns_stops():
    table = safety().table(EVENTS, columns=["arm", "grade"])
    stops(lambda: table.add_count("term"), "grade", "per_subject")


def test_one_subject_in_two_grade_rows_stops():
    stops(lambda: safety().table(EVENTS).add_count("grade"), "grade", "per_subject")
    stops(lambda: safety().table(EVENTS).add_count("grade", inside="term"), "grade",
          "per_subject")  # fmt: skip


def test_a_text_with_a_known_order_stops_like_a_grade():
    """The order comes from a number column, or from the type of the column."""
    table = safety().table(EVENTS, levels={"sev": "grade"})
    stops(lambda: table.add_count("sev"), "sev", "per_subject")
    kind = pd.CategoricalDtype(SEVERITY, ordered=True)
    typed = safety().table(EVENTS.assign(sev=EVENTS["sev"].astype(kind)))
    stops(lambda: typed.add_count("sev"), "sev", "per_subject")


def test_a_list_of_terms_is_no_order_and_a_subject_stands_in_several_rows():
    """S01 has Rash and Headache."""
    page = only_page(safety().table(EVENTS, levels={"term": TERMS}).add_count("term"))
    assert order(page, *TERMS) == TERMS
    assert row(page, "Rash") == ["1 (25.0)", "2 (40.0)"]
    assert row(page, "Headache") == ["2 (50.0)", "3 (60.0)"]
    assert any("more than one row" in note for note in page.notes), page.notes


def test_each_counts_a_subject_in_every_grade():
    table = safety().table(EVENTS, columns=["arm", "grade"],
                           per_subject={"grade": "each"})  # fmt: skip
    page = only_page(table.add_count("term"))
    assert row(page, "Rash")[:3] == ["1 (25.0)", "0", "1 (25.0)"]  # S01 twice


def test_the_highest_grade_together_with_events_stops():
    table = safety().table(EVENTS, per_subject={"grade": "highest"})
    stops(lambda: table.add_count("grade", stats=["n (%)", "events"]), "events",
          "per_subject")  # fmt: skip


def test_countries_stand_inside_their_region():
    page = only_page(safety().table().add_count("country", inside="region"))
    names = ["Asia", "Japan", "Europe", "Italy", "Spain"]
    assert order(page, *names) == names
    assert row(page, "Europe") == ["2 (50.0)", "3 (60.0)"]  # S01 S02 | S05 S07 S08
    assert row(page, "Italy") == ["1 (25.0)", "1 (20.0)"]  # S02 | S07
    assert row(page, "Japan") == ["2 (50.0)", "2 (40.0)"]  # S03 S04 | S06 S09


def test_terms_stand_inside_their_class_and_a_subject_counts_once_in_each():
    page = only_page(safety().table(EVENTS).add_count("term", inside="class"))
    names = ["Allergy", "Itching", "Rash", "Nervous system", "Dizziness", "Headache"]
    assert sorted(order(page, *names)) == sorted(names)
    assert row(page, "Allergy") == ["3 (75.0)", "2 (40.0)"]  # S01 S02 S03 | S05 S08
    assert row(page, "Rash") == ["1 (25.0)", "2 (40.0)"]  # S01 | S05 S08
    assert row(page, "Itching") == ["2 (50.0)", "0"]  # S02 S03
    assert row(page, "Nervous system") == ["3 (75.0)", "3 (60.0)"]


def test_a_step_with_its_own_data_starts_without_the_filter():
    kinds = pd.DataFrame({"id": ["S01", "S05", "S06"], "drug": ["Aspirin"] * 3})
    table = safety().table(EVENTS, where={"teae": "Y"}).add_count("term")
    table = table.add_count("drug", data=kinds, label="Medication")
    page = only_page(table)
    assert row(page, "Aspirin") == ["1 (25.0)", "2 (40.0)"]
    assert row(page, "Dizziness") == ["0", "1 (20.0)"]  # the first step is filtered


def test_a_step_whose_data_have_the_filter_column_stops_without_where():
    table = safety().table(EVENTS, where={"teae": "Y"}).add_count(rows="Any")
    stops(lambda: table.add_count("term", data=EVENTS.copy()),
          "teae", "where")  # fmt: skip
    own = {"data": EVENTS.copy(), "where": {"teae": "N"}}
    page = only_page(table.add_count("term", label="Before", **own))
    assert row(page, "Dizziness") == ["1 (25.0)", "0"]  # S04


def test_at_least_uses_the_exact_value_and_not_the_printed_one():
    """2 of 3 is 66.666..., prints 66.7 and is not at least 66.7 %."""
    people = pd.DataFrame({"id": range(6), "arm": [*"AAABBB"]})
    events = pd.DataFrame({"id": [0, 1, 0, 1, 2], "term": [*"XXYYY"]})
    table = ts.subject_data(people, id="id", by="arm").table(events)
    assert row(only_page(table.add_count("term")), "X") == ["2 (66.7)", "0"]
    kept = labels(only_page(table.add_count("term", at_least="66.7%")))
    assert "Y" in kept and "X" not in kept
    assert "X" in labels(only_page(table.add_count("term", at_least="66.6%")))


def test_at_least_is_enough_in_one_treatment_and_the_limit_itself_counts():
    page = only_page(safety().table(EVENTS).add_count("term", at_least="40%"))
    # Rash 25 and 40, Itching 50 and 0, Headache 50 and 60, Dizziness 25 and 20
    assert sorted(order(page, *TERMS)) == ["Headache", "Itching", "Rash"]


def test_at_least_works_on_each_page_alone():
    table = safety().table(EVENTS, pages="sex").add_count("term", at_least="50%")
    women, men = table.pages
    # women, 2 and 3: Rash 1 1, Itching 1 0, Headache 1 3, Dizziness 0 1
    assert sorted(order(women, *TERMS)) == ["Headache", "Itching", "Rash"]
    # men, 2 and 2: Rash 0 1, Itching 1 0, Headache 1 0, Dizziness 1 0
    assert sorted(order(men, *TERMS)) == sorted(TERMS)


def test_a_class_stays_with_one_of_its_terms_and_keeps_all_its_subjects():
    table = safety().table(EVENTS).add_count("term", inside="class", at_least="55%")
    page = only_page(table)
    # Allergy itself has 75 %, but neither Rash nor Itching reaches 55 %.
    assert order(page, *CLASSES, *TERMS) == ["Nervous system", "Headache"]
    assert row(page, "Nervous system") == ["3 (75.0)", "3 (60.0)"]  # S04: Dizziness


def test_sort_by_frequency_uses_all_treatments_and_the_classes_first():
    table = safety().table(EVENTS).add_count("term", inside="class", sort="frequency")
    # Nervous system 6: Headache 5, Dizziness 2. Allergy 5: Rash 3, Itching 2.
    assert order(only_page(table), *CLASSES, *TERMS) == [
        "Nervous system", "Headache", "Dizziness", "Allergy", "Rash", "Itching",
    ]  # fmt: skip


def test_sort_by_one_treatment():
    def found(sort):
        table = safety().table(EVENTS).add_count("term", **ordered(sort))
        return order(only_page(table), "Rash", "Itching")

    assert found("Placebo") == ["Itching", "Rash"]  # 2 and 1
    assert found("Drug") == ["Rash", "Itching"]  # 2 and 0
    assert found("frequency") == ["Rash", "Itching"]  # 3 and 2


def test_sort_works_on_each_page_alone():
    table = safety().table(EVENTS, pages="region", where={"term": [
        "Rash", "Itching"]}).add_count("term", sort="frequency")  # fmt: skip
    asia, europe = table.pages
    assert order(asia, "Rash", "Itching")[0] == "Itching"  # S03, and nobody has Rash
    assert order(europe, "Rash", "Itching") == ["Rash", "Itching"]  # 3 and 1


def test_100_percent_of_a_row_is_its_total_within_the_treatment():
    table = safety().table(EVENTS, columns=["arm", "grade"], levels={"grade": GRADES},
                           per_subject={"grade": "highest"},
                           denominator="row_total", count_stats="n/N (%)")  # fmt: skip
    page = only_page(table.add_count("term"))
    # Headache: S01 S03 | S05 S06 S07
    assert row(page, "Headache")[:2] == ["1/2 (50.0)", "1/2 (50.0)"]
    assert row(page, "Headache")[3:] == ["1/3 (33.3)"] * 3


def test_a_row_total_of_nobody_prints_0_of_0():
    table = safety().table(EVENTS, columns=["arm", "grade"], levels={"grade": GRADES},
                           per_subject={"grade": "highest"},
                           denominator="row_total", count_stats="n/N (%)")  # fmt: skip
    page = only_page(table.add_count("term"))
    assert row(page, "Itching")[3:] == ["0/0 (-)"] * 3  # nobody on Drug


def test_a_section_with_another_n_prints_it():
    page = only_page(safety().table(EVENTS, row_groups="sex").add_count("term"))
    assert rows(page, "Headache")[0] == ["1 (50.0)", "3 (100)"]  # women, 2 and 3
    first = page.rows[0]  # the line of the women
    said = " ".join([first[0], *first[1]])
    assert "F" in said and "N=2" in said and "N=3" in said


def test_classes_may_overlap_if_one_contains_the_other():
    levels = {"grade": {"Any grade": [1, 2, 3], "Grade 3": 3}}
    table = safety().table(EVENTS, levels=levels, per_subject={"grade": "highest"})
    page = only_page(table.add_count("grade"))
    assert row(page, "Any grade") == ["4 (100)", "4 (80.0)"]
    assert row(page, "Grade 3") == ["1 (25.0)", "1 (20.0)"]


def test_any_dose_can_stand_beside_the_doses():
    levels = {"arm": {"Placebo": "Placebo", "Drug": "Drug", "Any": ["Placebo", "Drug"]}}
    page = only_page(safety(levels=levels).table(EVENTS).add_count("term"))
    assert n_of(page) == {"Placebo": 4, "Drug": 5, "Any": 9}
    assert cell(page, "Headache", "Any") == "5 (55.6)"


def test_classes_that_only_touch_at_a_border_stop():
    levels = {"age": {"65 or younger": "<=65", "65 or older": ">=65"}}
    stops(lambda: safety().table(levels=levels).add_count("age"), "age",
          "65 or younger", "65 or older")  # fmt: skip


LABS = pd.DataFrame(
    {"id": ["S01", "S02", "S05", "S06"], "result": ["<5", "7", "<5", "12"]}
)


def test_a_rule_in_a_text_column_stops():
    table = safety().table(EVENTS)
    stops(lambda: table.add_count(rows="x", where={"sev": ">=2"}), "sev", ">=2")
    stops(lambda: safety().table(LABS).add_count(rows="x", where={"result": "<5"}),
          "result", r"\[")  # fmt: skip


def test_the_exact_text_that_looks_like_a_rule_is_a_list():
    table = safety().table(LABS).add_count(rows="Below 5", where={"result": ["<5"]})
    assert row(only_page(table), "Below 5") == ["1 (25.0)", "1 (20.0)"]


# ---- What people write by instinct


def test_a_list_of_columns_is_the_same_as_two_columns():
    table = safety().table()
    listed, two = table.add_count(["sex", "race"]), table.add_count("sex", "race")
    assert content(listed) == content(two)


def test_capitals_in_statistics_do_not_matter():
    table = safety().table()
    a = table.add_summary("age", stats="Mean (SD)")
    assert content(a) == content(table.add_summary("age", stats="mean (sd)"))


def test_total_can_be_true():
    page = only_page(safety().table(EVENTS, total=True).add_count("term"))
    assert list(n_of(page).values()) == [4, 5, 9]
    assert row(page, "Headache")[-1] == "5 (55.6)"


def test_by_in_a_table_stops_and_says_columns():
    stops(lambda: safety().table(EVENTS, by="arm").add_count("term"),
          'columns="arm"')  # fmt: skip


@pytest.mark.parametrize("where", ["serious == 'Y'", "serious = Y"])
def test_a_condition_as_a_text_stops_and_shows_the_dictionary(where):
    stops(lambda: safety().table(EVENTS, where=where).add_count("term"), r'\{"\w+": ')
    stops(lambda: safety().table(EVENTS).add_count("term", where=where), r'\{"\w+": ')
    stops(lambda: safety(where=where).table().add_count("sex"), r'\{"\w+": ')


@pytest.mark.parametrize(
    ("wrong", "right"),
    [
        ("footnote", "add_footnote"),
        ("header", "column_headers|page_header"),
        ("spanner", "column_headers"),
        ("add_p", "add_comparison"),
    ],
)
def test_a_wrong_step_stops_and_names_our_word(wrong, right):
    table = safety().table().add_count("sex")
    with pytest.raises((InputError, AttributeError), match=right):
        getattr(table, wrong)("x")


def test_a_column_of_the_events_without_the_events_stops():
    stops(lambda: safety().table().add_count("term"), "term", r"table\(")


def test_a_subject_condition_in_the_table_stops_and_shows_both_ways():
    stops(lambda: safety().table(EVENTS, where={"sex": "F"}).add_count("term"),
          "sex", r"subject_data\(", "add_count|row")  # fmt: skip


def test_a_table_without_subject_data_must_say_who_a_row_is():
    stops(
        lambda: ts.table(EVENTS).add_count("term"), 'id="', "one_row_per_subject=True"
    )


def test_each_row_can_be_one_person():
    page = only_page(
        ts.table(SUBJECTS, one_row_per_subject=True, columns="sex").add_count("stage")
    )
    assert n_of(page) == {"F": 6, "M": 4}  # S10 is a woman
    assert cell(page, "IV", "F") == "2 (33.3)"  # S06 S07


def test_a_table_without_subject_data_counts_the_ids_that_it_has():
    page = only_page(ts.table(EVENTS, id="id").add_count("term"))
    assert list(n_of(page).values()) == [9]  # S01 to S08 and S10
    assert row(page, "Rash") == ["3 (33.3)"]


def test_table_1_of_the_plan_with_the_lung_data():
    lung = pilot("lung")
    table = (
        ts.table(
            lung, one_row_per_subject=True, columns="sex", labels={"age": "Age (years)"}
        )
        .add_summary("age", stats="mean (sd)")
        .add_count(rows="ECOG 2 or more", where={"ecog": ">=2"})
    )
    page = only_page(table)
    assert n_of(page) == {"Men": 138, "Women": 90}
    assert "Age (years)" in everything(page)
    for sex, n in n_of(page).items():
        own = lung[lung["sex"] == sex]
        count = int((own["ecog"] >= 2).sum())
        assert cell(page, "ECOG 2 or more", sex) == n_percent(count, n)
    # one decimal more than the data for the mean, two for the SD, half up
    want = [f"{o.mean():.1f} ({o.std():.2f})" for _, o in lung.groupby("sex")["age"]]
    assert [full_rows(page)[0][place(page, s)] for s in ("Men", "Women")] == want
