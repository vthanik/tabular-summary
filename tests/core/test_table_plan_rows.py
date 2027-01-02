"""The plan, page 2 and "Statistics": what the rows of a table say.

Not here, because they belong to later stages: add_rate, add_survival, add_model,
add_comparison, add_numbers, .precision.
"""

from __future__ import annotations

import pandas as pd
import pytest
from scipy import stats as sp
from table_data import (
    EVENTS,
    GRADES,
    SUBJECTS,
    TERMS,
    VISITS,
    cell,
    everything,
    full_rows,
    labels,
    n_of,
    n_percent,
    numbers,
    only_page,
    order,
    pilot,
    pilot_safety,
    row,
    rows,
    safety,
    stops,
)

import tabsummary as ts


def ages(**said):
    """Placebo 60 65 70 81, Drug 62 71 68 55 74."""
    return only_page(safety().table().add_summary("age", **said))


# ---- add_summary


def test_add_summary_without_stats_prints_n_mean_sd_median_min_max():
    page = ages()
    names = ["n", "Mean (SD)", "Median", "Min, Max"]
    assert order(page, *names) == names
    assert row(page, "n") == ["4", "5"]
    # Placebo: 276 / 4 = 69, SD sqrt(242 / 3) = 8.98. Drug: 330 / 5, sqrt(230 / 4)
    assert row(page, "Mean (SD)") == ["69.0 (8.98)", "66.0 (7.58)"]
    assert row(page, "Median") == ["67.5", "68.0"]
    assert row(page, "Min, Max") == ["60, 81", "55, 74"]


def test_decimals_follow_the_data():
    """One decimal in the data and three figures: one for the mean, two for the SD."""
    page = only_page(safety().table().add_summary("weight"))
    # 60.5 72.1 80.0 65.3 is 277.9, the mean 69.475. SD sqrt(215.65 / 3)
    assert row(page, "Mean (SD)")[0] == "69.5 (8.48)"
    assert row(page, "Min, Max") == ["60.5, 80.0", "55.0, 90.1"]


def test_quartiles_are_those_of_sas():
    page = ages(stats="median (q1, q3)")
    # Placebo: between 60 and 65, and between 70 and 81. numpy would say 63.75, 72.75
    assert full_rows(page) == [["67.5 (62.5, 75.5)", "68.0 (62.0, 71.0)"]]


def test_a_missing_value_is_not_in_n_and_missing_counts_it():
    table = safety().table().add_summary("weight", stats=["n", "missing"])
    page = only_page(table)
    assert row(page, "n") == ["4", "4"]
    assert row(page, "Missing") == ["0", "1"]  # S09


def test_one_statistic_as_a_text_is_one_row():
    assert full_rows(ages(stats="mean (sd)")) == [["69.0 (8.98)", "66.0 (7.58)"]]


def test_several_statistics_are_rows_in_their_order():
    page = ages(stats=["min, max", "n"])
    assert order(page, "Min, Max", "n") == ["Min, Max", "n"]
    assert full_rows(page) == [["60, 81", "55, 74"], ["4", "5"]]


def test_a_pattern_says_the_digits():
    assert full_rows(ages(stats="{mean:.2f} [{sd:.1f}]")) == [
        ["69.00 [9.0]", "66.00 [7.6]"]
    ]


def test_halves_go_away_from_zero_in_a_pattern():
    data = pd.DataFrame({"x": [2, 3], "y": [-2, -3], "z": [1.005, 1.005]})
    table = ts.table(data, one_row_per_subject=True)
    said = {"x": ("{mean:.0f}", "3"), "y": ("{mean:.0f}", "-3"),
            "z": ("{mean:.2f}", "1.01")}  # fmt: skip
    for name, (pattern, want) in said.items():
        page = only_page(table.add_summary(name, stats=pattern))
        assert full_rows(page) == [[want]]


def test_an_own_function_is_a_statistic_with_its_name():
    def cv(values):
        x = pd.Series(list(values), dtype=float)
        return 100 * x.std() / x.mean()

    page = ages(stats={"CV (%)": cv})
    assert "CV (%)" in everything(page)
    have = [numbers(text)[0] for text in full_rows(page)[0]]
    # 100 x 8.98 / 69 and 100 x 7.58 / 66
    assert have == pytest.approx([13.02, 11.49], abs=0.06)


def test_several_variables_in_one_step():
    page = only_page(safety().table().add_summary("age", "weight", stats="n"))
    assert full_rows(page) == [["4", "5"], ["4", "4"]]


def test_where_of_a_summary_picks_the_subjects():
    page = ages(where={"sex": "F"}, stats=["n", "mean"])
    assert row(page, "n") == ["2", "3"]
    assert row(page, "Mean") == ["62.5", "67.0"]  # 60 65 | 62 71 68
    assert n_of(page) == {"Placebo": 4, "Drug": 5}


def test_one_subject_has_no_sd():
    page = ages(where={"country": "Italy"}, stats="mean (sd)")
    assert full_rows(page) == [["65.0 (NE)", "68.0 (NE)"]]  # S02 | S07


def test_labels_name_the_variable():
    table = safety().table(labels={"age": "Age (years)"}).add_summary("age")
    page = only_page(table.add_count("sex"))
    assert any("Age (years)" in label for label in labels(page))


@pytest.mark.parametrize("step", ["add_summary", "add_count"])
def test_a_capital_n_alone_stops(step):
    stops(lambda: getattr(safety().table(), step)("age", stats="N"),
          r"(?-i:\bN\b)")  # fmt: skip


def test_an_unknown_statistic_stops_and_names_the_nearest():
    stops(lambda: safety().table().add_summary("age", stats="meen"), "meen", "mean")


# ---- intervals


def test_ci_alone_is_95_percent_and_a_note_names_the_method():
    page = ages(stats="mean (ci)")
    # 69 +- 3.182 x 8.981 / 2
    assert numbers(full_rows(page)[0][0]) == pytest.approx([69, 54.7, 83.3], abs=0.06)
    assert any("95%" in x for x in [*labels(page), *page.notes])


def test_ci_of_a_percent_is_named_in_a_note():
    page = only_page(safety().table(EVENTS).add_count("term", stats="% (ci)"))
    # Rash on Drug: 2 of 5
    low, high = sp.binomtest(2, 5).proportion_ci(0.95, method="wilson")
    want = [40, 100 * low, 100 * high]
    assert numbers(cell(page, "Rash", "Drug")) == pytest.approx(want, abs=0.06)
    assert any("Wilson" in note for note in page.notes), page.notes


def test_another_interval_stands_in_the_word():
    table = safety().table(EVENTS).add_count("term", stats="% (90% exact ci)")
    page = only_page(table)
    low, high = sp.binomtest(2, 5).proportion_ci(0.90, method="exact")
    want = [40, 100 * low, 100 * high]  # 7.6 to 81.1
    assert numbers(cell(page, "Rash", "Drug")) == pytest.approx(want, abs=0.06)
    assert "90%" in everything(page)
    assert any("Clopper-Pearson" in note for note in page.notes), page.notes


# ---- add_count and its statistics


def test_a_count_with_a_label_counts_each_subject_once():
    page = only_page(safety().table(EVENTS).add_count(rows="Any adverse event"))
    assert labels(page) == ["Any adverse event"]
    assert full_rows(page) == [["4 (100)", "4 (80.0)"]]


def test_every_term_of_the_events():
    page = only_page(safety().table(EVENTS).add_count("term"))
    assert {name: row(page, name) for name in TERMS} == {
        "Rash": ["1 (25.0)", "2 (40.0)"],  # S01 | S05 S08
        "Itching": ["2 (50.0)", "0"],  # S02 S03
        "Headache": ["2 (50.0)", "3 (60.0)"],  # S01 S03 | S05 S06 S07
        "Dizziness": ["1 (25.0)", "1 (20.0)"],  # S04 | S07
    }


def test_several_variables_of_the_subjects_below_each_other():
    page = only_page(safety().table().add_count("sex").add_count("stage"))
    assert order(page, "F", "M", "III", "IV") == ["F", "M", "III", "IV"]
    assert row(page, "F") == ["2 (50.0)", "3 (60.0)"]
    assert row(page, "IV") == ["0", "3 (60.0)"]


def test_n_alone_and_percent_alone():
    table = safety().table(EVENTS)
    page = only_page(table.add_count("term", stats="n"))
    assert row(page, "Headache") == ["2", "3"]
    page = only_page(table.add_count("term", stats="%"))
    assert row(page, "Headache") == ["50.0", "60.0"]


def test_n_and_its_100_percent_in_one_cell():
    page = only_page(safety().table(EVENTS).add_count("term", stats="n/N (%)"))
    assert row(page, "Headache") == ["2/4 (50.0)", "3/5 (60.0)"]


def test_events_count_records_and_not_subjects():
    page = only_page(safety().table(EVENTS).add_count("term", stats="events"))
    assert row(page, "Rash") == ["2", "3"]  # S01 twice | S05, S08 twice
    assert row(page, "Itching") == ["2", "0"]


def test_subjects_and_events_in_one_table():
    said = {"stats": ["n (%)", "events"]}
    table = safety().table(EVENTS, columns="arm", stats_in_columns=True)
    page = only_page(table.add_count("term", **said))
    assert row(page, "Rash") == ["1 (25.0)", "2", "2 (40.0)", "3"]
    assert [c[0] for c in page.columns] == ["Placebo\nN=4"] * 2 + ["Drug\nN=5"] * 2
    assert [c[-1].lower() for c in page.columns] == ["n (%)", "events"] * 2


def test_subjects_and_events_in_one_pattern():
    pattern = "{n} ({percent:.0f}) [{events}]"
    page = only_page(safety().table(EVENTS).add_count("term", stats=pattern))
    assert row(page, "Rash") == ["1 (25) [2]", "2 (40) [3]"]


BIG = pd.DataFrame({"x": ["a"] + ["b"] * 2999, "all": "yes"})


def test_a_rare_event_never_prints_0_and_a_frequent_one_never_100():
    page = only_page(
        ts.table(BIG, one_row_per_subject=True).add_count("x").add_count("all")
    )
    assert row(page, "a") == ["1 (<0.1)"]
    assert row(page, "b") == ["2999 (>99.9)"]
    assert row(page, "yes") == ["3000 (100)"]


def test_without_decimals_it_is_less_than_1_and_more_than_99():
    table = ts.table(BIG, one_row_per_subject=True).add_count(
        "x", stats="{n} ({percent:.0f})"
    )
    page = only_page(table)
    assert row(page, "a") == ["1 (<1)"]
    assert row(page, "b") == ["2999 (>99)"]


def test_a_percent_rounds_a_half_up():
    data = pd.DataFrame({"x": ["a"] + ["b"] * 15})
    page = only_page(ts.table(data, one_row_per_subject=True).add_count("x"))
    assert row(page, "a") == ["1 (6.3)"]  # 6.25, Python alone prints 6.2
    assert row(page, "b") == ["15 (93.8)"]  # 93.75


# ---- levels


def test_a_listed_value_always_prints():
    table = safety().table(EVENTS, levels={"term": [*TERMS, "Cough"]})
    page = only_page(table.add_count("term"))
    assert order(page, *TERMS, "Cough") == [*TERMS, "Cough"]  # and in this order
    assert row(page, "Cough") == ["0", "0"]


def test_levels_name_and_join_values():
    levels = {"sex": {"Women": "F", "Men": "M"}}
    page = only_page(safety().table(levels=levels).add_count("sex"))
    assert order(page, "Women", "Men") == ["Women", "Men"]
    assert row(page, "Women") == ["2 (50.0)", "3 (60.0)"]
    levels = {"term": {"Skin": ["Rash", "Itching"], "Other": ["Headache", "Dizziness"]}}
    page = only_page(safety().table(EVENTS, levels=levels).add_count("term"))
    assert row(page, "Skin") == ["3 (75.0)", "2 (40.0)"]  # S01 S02 S03 | S05 S08


def test_levels_make_classes_of_a_number():
    levels = {"age": {"Younger than 65": "<65", "65 or older": ">=65"}}
    page = only_page(safety().table(levels=levels).add_count("age"))
    assert order(page, *levels["age"]) == [*levels["age"]]
    assert row(page, "Younger than 65") == ["1 (25.0)", "2 (40.0)"]  # 60 | 62 55
    assert row(page, "65 or older") == ["3 (75.0)", "3 (60.0)"]


def test_levels_can_name_the_column_with_the_order():
    data = VISITS.assign(visit=VISITS["visit"].replace({"Week 2": "Start",
                                                        "Week 10": "End"}))  # fmt: skip
    table = safety().table(data, where={"param": "Weight"}, row_groups="visit",
                           levels={"visit": "visit_n"})  # fmt: skip
    page = only_page(table.add_summary("value", stats=["n", "mean"]))
    assert rows(page, "Mean") == [["71.5", "75.0"], ["70.0", "74.3"]]  # 2, then 10


# ---- denominator


def test_100_percent_is_n_if_nothing_is_said():
    a = only_page(safety().table(EVENTS).add_count("term"))
    b = only_page(safety().table(EVENTS, denominator="column_n").add_count("term"))
    assert a.rows == b.rows
    assert row(a, "Headache") == ["2 (50.0)", "3 (60.0)"]


def test_100_percent_can_be_those_with_a_known_value_and_prints_it():
    table = safety().table(denominator="with_value", count_stats="n/N (%)")
    page = only_page(table.add_count("race"))
    # Placebo: S01 S02 white, S03 Asian, S04 not known
    assert row(page, "White")[0] == "2/3 (66.7)"
    assert row(page, "Asian")[0] == "1/3 (33.3)"


def test_100_percent_can_be_those_with_a_record_and_prints_it():
    events = EVENTS[EVENTS["id"] != "S04"]
    page = only_page(
        safety()
        .table(events)
        .add_count("term", denominator="with_record", stats="n/N (%)")
    )
    # S04 and S09 have no event at all
    assert row(page, "Headache") == ["2/3 (66.7)", "3/4 (75.0)"]
    assert cell(page, "Rash", "Drug") == "2/4 (50.0)"
    assert n_of(page) == {"Placebo": 4, "Drug": 5}


def test_100_percent_can_be_a_column():
    """Those with the same class: S01 S02 S03 and S05 S08 for the allergies."""
    table = safety().table(EVENTS, count_stats="n/N (%)")
    table = table.add_count("term", inside="class", denominator_by="class")
    page = only_page(table)
    assert row(page, "Rash") == ["1/3 (33.3)", "2/2 (100)"]
    assert row(page, "Headache") == ["2/3 (66.7)", "3/3 (100)"]


def test_percent_of_the_table_holds_for_all_rows_and_a_row_can_say_another():
    events = EVENTS[EVENTS["id"] != "S04"]
    table = safety().table(events, denominator="with_record", count_stats="n/N (%)")
    table = table.add_count("term")
    page = only_page(table.add_count(rows="Any event", denominator="column_n"))
    assert cell(page, "Headache", "Drug") == "3/4 (75.0)"
    assert cell(page, "Any event", "Drug") == "4/5 (80.0)"


def test_an_unknown_percent_of_stops():
    stops(lambda: safety().table(EVENTS).add_count("term", denominator_by="everybody"),
          "denominator", "everybody")  # fmt: skip


# ---- at_risk


def test_only_women_are_at_risk_in_one_row():
    more = pd.DataFrame({"id": ["S01", "S05", "S06"], "term": ["Ovarian cyst"] * 3})
    events = pd.concat([EVENTS, more])
    table = safety().table(events).add_count(
        "term", at_risk={"Ovarian cyst": {"sex": "F"}}, stats="n/N (%)"
    )  # fmt: skip
    page = only_page(table)
    # S01 of S01 S02 | S05 S06 of S05 S06 S07
    assert row(page, "Ovarian cyst") == ["1/2 (50.0)", "2/3 (66.7)"]
    assert row(page, "Headache") == ["2/4 (50.0)", "3/5 (60.0)"]
    assert n_of(page) == {"Placebo": 4, "Drug": 5}


def test_men_at_risk_in_the_pilot_study():
    """1 of 33 men on Placebo, not 1 of 86 subjects."""
    adsl, adae = pilot("adsl"), pilot("adae")
    term = "Benign prostatic hyperplasia"
    ask = {"at_risk": {term: {"SEX": "M"}}, "stats": "n/N (%)"}
    table = pilot_safety().table(adae, where={"AEDECOD": [term, "Pruritus"]})
    page = only_page(table.add_count("AEDECOD", **ask))
    assert cell(page, term, "Placebo") == "1/33 (3.0)"
    ill = adae[adae["AEDECOD"] == "Pruritus"]["USUBJID"]
    itch = adsl[adsl["USUBJID"].isin(ill)]["TRT01A"].value_counts()
    assert cell(page, "Pruritus", "Placebo") == n_percent(itch["Placebo"], 86).replace(
        " ", "/86 "
    )


# ---- blocks


def test_blocks_stand_below_each_other_each_with_its_text():
    events = safety().table(EVENTS, where={"teae": "Y"})
    table = ts.concat({
        "Baseline": safety().table().add_summary("age", stats="mean (sd)"),
        "Safety": events.add_count(rows="Any adverse event"),
    })  # fmt: skip
    page = only_page(table)
    assert order(page, "Baseline", "Safety", "Any adverse event") == [
        "Baseline", "Safety", "Any adverse event",
    ]  # fmt: skip
    assert labels(page)[0] == "Baseline"
    assert not any(text.strip() for text in row(page, "Baseline"))
    assert full_rows(page) == [
        ["69.0 (8.98)", "66.0 (7.58)"],
        ["3 (75.0)", "4 (80.0)"],  # S01 S02 S03, that of S04 was before | S05 to S08
    ]


def test_a_step_without_own_data_keeps_the_filter_of_the_table():
    table = safety().table(EVENTS, where={"teae": "Y"}).add_count(rows="Any")
    page = only_page(table.add_count(rows="Any moderate", where={"sev": "MODERATE"}))
    # S01 | S05 S07. S04 had one before the treatment.
    assert row(page, "Any moderate") == ["1 (25.0)", "2 (40.0)"]


def test_the_filter_of_a_step_ends_with_the_step():
    table = safety().table(EVENTS)
    table = table.add_count(rows="One", where={"serious": "Y"})
    page = only_page(table.add_count(rows="Two"))
    assert row(page, "One") == ["1 (25.0)", "1 (20.0)"]  # S01 | S06
    assert row(page, "Two") == ["4 (100)", "4 (80.0)"]


def test_a_step_can_have_its_own_sections():
    table = safety().table(EVENTS).add_count(rows="Any").add_count(
        rows={"Any by sex": {}, "Severe by sex": {"grade": 3}}, row_groups="sex",
        label="By sex",
    )  # fmt: skip
    page = only_page(table)
    assert row(page, "Any") == ["4 (100)", "4 (80.0)"]
    assert rows(page, "Any by sex") == [["2 (100)", "3 (100)"], ["2 (100)", "1 (50.0)"]]
    assert rows(page, "Severe by sex") == [["1 (50.0)", "1 (33.3)"], ["0", "0"]]


def test_a_step_can_choose_its_own_value_of_each_subject():
    table = (
        safety()
        .table()
        .add_count(
            "grade",
            label="Highest grade",
            data=EVENTS,
            per_subject={"grade": "highest"},
        )
    )
    page = only_page(table)
    assert row(page, "1") == ["2 (50.0)", "1 (20.0)"]  # S02 S03 | S08
    assert row(page, "2") == ["1 (25.0)", "2 (40.0)"]  # S04 | S05 S07
    assert row(page, "3") == ["1 (25.0)", "1 (20.0)"]  # S01 | S06


# ---- the pilot study, counted with pandas


def test_deaths_of_the_pilot_study():
    page = only_page(
        pilot_safety().table().add_count(rows="Death", where={"DTHFL": "Y"})
    )
    have = {arm: cell(page, "Death", arm) for arm in n_of(page)}
    assert have == {
        "Placebo": "2 (2.3)",
        "Xanomeline Low Dose": "1 (1.0)",
        "Xanomeline High Dose": "0",
    }


def test_ages_of_the_pilot_study():
    page = only_page(pilot_safety().table().add_summary("AGE"))
    adsl = pilot("adsl")
    for arm, own in adsl.groupby("TRT01A")["AGE"]:
        assert cell(page, "n", arm) == str(len(own))
        assert cell(page, "Mean (SD)", arm) == f"{own.mean():.1f} ({own.std():.2f})"
        assert cell(page, "Median", arm) == f"{own.median():.1f}"
        assert cell(page, "Min, Max", arm) == f"{own.min()}, {own.max()}"


def test_every_term_of_the_pilot_study():
    adsl, adae = pilot("adsl"), pilot("adae")
    table = pilot_safety().table(adae, where={"TRTEMFL": "Y"})
    page = only_page(table.add_count("AEDECOD"))
    size = adsl["TRT01A"].value_counts()
    full = adae[adae["TRTEMFL"] == "Y"].merge(adsl[["USUBJID", "TRT01A"]])
    want = full.groupby(["AEDECOD", "TRT01A"])["USUBJID"].nunique()
    assert set(full["AEDECOD"]) <= set(labels(page))
    for term in full["AEDECOD"].unique():
        for arm, n in size.items():
            assert cell(page, term, arm) == n_percent(want.get((term, arm), 0), n)


def test_the_highest_severity_of_the_pilot_study():
    adsl, adae = pilot("adsl"), pilot("adae")
    words = ["MILD", "MODERATE", "SEVERE"]
    table = pilot_safety().table(adae, per_subject={"AESEV": words})
    page = only_page(table.add_count("AESEV"))
    rank = adae.assign(rank=adae["AESEV"].map(words.index))
    worst = rank.groupby("USUBJID")["rank"].max().rename("worst")
    full = adsl.merge(worst, left_on="USUBJID", right_index=True)
    for i, word in enumerate(words):
        for arm, n in n_of(page).items():
            count = ((full["worst"] == i) & (full["TRT01A"] == arm)).sum()
            assert cell(page, word, arm) == n_percent(count, n)


def test_the_highest_grade_in_columns_of_the_cancer_data():
    adsl, adae = pilot("cancer_adsl"), pilot("cancer_adae")
    levels = {"AETOXGR": {**GRADES, "Grade 3 or higher": ">=3"}}
    table = ts.subject_data(adsl, id="USUBJID", by="TRT01P").table(
        adae, columns=["TRT01P", "AETOXGR"], levels=levels,
        per_subject={"AETOXGR": "highest"},
    )  # fmt: skip
    page = only_page(table.add_count(rows="Any").add_count("AEBODSYS"))
    full = adae.merge(adsl[["USUBJID", "TRT01P"]])
    size = adsl["TRT01P"].value_counts()
    for name, own in [("Any", full), *full.groupby("AEBODSYS")]:
        worst = own.groupby(["TRT01P", "USUBJID"])["AETOXGR"].max().clip(upper=3)
        for arm, n in size.items():
            for grade, word in enumerate(GRADES, 1):
                mine = worst[worst.index.get_level_values("TRT01P") == arm]
                want = n_percent((mine == grade).sum(), n)
                assert cell(page, name, arm, word) == want


def test_the_users_data_are_not_changed():
    before = SUBJECTS.copy(), EVENTS.copy()
    table = safety().table(EVENTS, per_subject={"grade": "highest"})
    assert table.add_count("grade").pages
    pd.testing.assert_frame_equal(before[0], SUBJECTS)
    pd.testing.assert_frame_equal(before[1], EVENTS)
