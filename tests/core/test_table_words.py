"""Words that a table reads: the same condition means the same in every place.

Found by writing the guide. The numbers are counted with pandas, or by hand.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
import polars as pl
import pytest
import tabreport as tr
from table_data import (
    EVENTS,
    SUBJECTS,
    InputError,
    cell,
    full_rows,
    n_of,
    n_percent,
    only_page,
    order,
    pilot,
    row,
    rows,
    safety,
    stops,
)

import tabsummary as ts

ARMS = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]


def everyone(**words):
    return ts.subject_data(pilot("adsl"), id="USUBJID", by="TRT01A", **words)


# ---- where=


def test_not_missing_chooses_the_subjects():
    # S10 has no treatment.
    stops(lambda: safety(where=None).table().add_count("sex"), "not missing")
    page = only_page(safety(where={"arm": "not missing"}).table().add_count("sex"))
    assert n_of(page) == {"Placebo": 4, "Drug": 5}
    everybody = safety(where={"arm": ["not missing"], "sex": "F"})
    assert everybody.n == 5
    both = {"arm": ["Drug", "not missing"]}
    stops(lambda: safety(where=both).table().add_count("sex"), "either")


def test_not_missing_chooses_the_subjects_of_a_figure():
    figure = ts.plot.bars(
        SUBJECTS, "sex", by="arm", id="id", where={"race": "not missing"}
    )
    # S04 has no race, and S10 no treatment.
    known = SUBJECTS[(SUBJECTS["race"] != "") & SUBJECTS["arm"].notna()]
    count = known.groupby(["arm", "sex"]).size()
    own = figure.numbers
    found = {(g, v): n for g, v, n in zip(
        own["group"], own["name"], own["n"], strict=True)}  # fmt: skip
    assert found == count.to_dict()


def test_a_value_that_is_called_not_missing_is_this_value():
    people = pd.DataFrame({"id": [1, 2, 3], "x": ["not missing", "A", None]})
    assert ts.subject_data(people, id="id", where={"x": "not missing"}).n == 1


# ---- levels=


def test_a_condition_in_levels_is_that_of_where():
    adsl = pilot("adsl")
    classes = {
        "Stayed": None,
        "Adverse event": "Adverse event",
        "Another": ["!=Adverse event", "not missing"],
    }
    # Each of these two contains some of the others, but not of each other.
    more = {"Not an event": "!=Adverse event"}, {"Left": "not missing"}
    study = everyone(levels={"TRT01A": ARMS})
    pages = [
        only_page(study.table(levels={"DCSREAS": classes | one}).add_count("DCSREAS"))
        for one in more
    ]
    why, arm = adsl["DCSREAS"], adsl["TRT01A"]
    want = {
        "Stayed": why.isna(),
        "Adverse event": why == "Adverse event",
        "Another": why.notna() & (why != "Adverse event"),
        "Not an event": why != "Adverse event",  # with the empty ones, as in where=
        "Left": why.notna(),
    }
    for label, mask in want.items():
        assert mask.sum() > 0
        cells = [n_percent((mask & (arm == a)).sum(), (arm == a).sum()) for a in ARMS]
        found = [one[0] for page in pages if (one := rows(page, label))]
        assert found == [cells] * (1 if label in ("Not an event", "Left") else 2)
    assert not [note for page in pages for note in page.notes if "Not shown" in note]


def test_classes_that_overlap_stop_also_with_conditions():
    def table(**classes):
        return safety().table(levels={"race": classes}).add_count("race")

    stops(lambda: table(One="!=White", Two="!=Asian"), "One", "Two", "both hold")
    stops(lambda: table(One=["!=White", "Asian"]), "either")
    stops(lambda: table(One="!=Wite"), "never holds 'Wite'")
    page = only_page(table(Known="not missing", White="White"))
    assert row(page, "Known") == ["3 (75.0)", "5 (100)"]


def test_empty_values_in_a_class_with_not_are_named():
    page = only_page(
        safety().table(levels={"race": {"Other": "!=White"}}).add_count("race")
    )
    assert row(page, "Other") == ["2 (50.0)", "2 (40.0)"]  # S03 S04 | S07 S09
    assert "Other: 1 subject with a missing value of race is counted." in page.notes


def test_a_rule_for_a_text_column_stops_in_levels_too():
    def table(classes):
        return safety().table(EVENTS, levels={"sev": classes}).add_count("sev")

    stops(lambda: table({"Bad": ">=2"}), "needs a numeric variable", "MILD")
    ages = SUBJECTS.assign(age=["<65", "65-80"] * 5)
    said = {"age": ["<65", "65-80", ">80"]}
    page = only_page(
        ts.table(ages, one_row_per_subject=True, levels=said).add_count("age")
    )
    assert row(page, ">80") == ["0"]  # planned, and nobody has it yet


def test_a_class_with_empty_values_has_no_percentage_of_the_others():
    def table(classes):
        return (
            safety()
            .table(levels={"race": classes})
            .add_count("race", denominator="with_value", stats="n/N (%)")
        )

    stops(lambda: table({"Other": "!=White"}), "Other", "not missing", '"with_value"')
    page = only_page(table({"White": "White", "Unknown": None}))
    assert cell(page, "White", "Placebo") == "2/3 (66.7)"
    assert row(page, "Unknown") == ["1", "0"]


def test_none_in_a_list_is_called_missing():
    ecog = pd.DataFrame({"ecog": [0, 1, None, 1]})
    table = ts.table(
        ecog, one_row_per_subject=True, levels={"ecog": [None, 0, 1]}
    ).add_count("ecog")
    page = only_page(table)
    assert order(page, "Missing", "0", "1") == ["Missing", "0", "1"]
    assert row(page, "Missing") == ["1 (25.0)"]
    assert "Unknown" in repr(table.replace_text({"Missing": "Unknown"}))
    both = pd.DataFrame({"x": ["Missing", None, "A"]})
    page = only_page(
        ts.table(
            both, one_row_per_subject=True, levels={"x": ["Missing", None, "A"]}
        ).add_count("x")
    )
    assert order(page, "Missing", "Missing value") == ["Missing", "Missing value"]


# ---- the order comes from another column


def test_another_column_gives_the_order_of_the_treatments():
    adsl = pilot("adsl")
    assert sorted(ARMS) != ARMS
    study = everyone(levels={"TRT01A": "TRT01AN"})
    size = adsl["TRT01A"].value_counts()
    assert list(n_of(only_page(study.table().add_count("SEX"))).items()) == [
        (arm, size[arm]) for arm in ARMS
    ]
    pages = study.table(pages="TRT01A").add_count("SEX").pages
    assert [p.label for p in pages] == [f"TRT01A: {a} (N={size[a]})" for a in ARMS]
    figure = study.plot.bars("SEX")
    assert [*dict.fromkeys(figure.numbers["group"])] == ARMS
    figure = ts.plot.bars(
        adsl, "SEX", one_row_per_subject=True, by="TRT01A", levels={"TRT01A": "TRT01AN"}
    )
    assert [*dict.fromkeys(figure.numbers["group"])] == ARMS


def test_the_order_of_numbers_below_zero():
    visits = pd.DataFrame(
        {"id": [1] * 4, "visit": ["Week 1", "Day -1", "Day -14", "Baseline"],
         "n": [7, -1, -14, 0], "x": [1, 2, 3, 4]}
    )  # fmt: skip
    study = ts.subject_data(pd.DataFrame({"id": [1]}), id="id")
    table = study.table(visits, row_groups="visit", levels={"visit": "n"})
    page = only_page(table.add_summary("x", stats="mean"))
    names = ["Day -14", "Day -1", "Baseline", "Week 1"]
    assert order(page, *names) == names


def test_a_wrong_text_in_levels_shows_all_ways():
    wrong = {"arm": "F"}
    stops(lambda: safety(levels=wrong).table().add_count("sex"),
          "no variable 'F'", "write a list", "Women")  # fmt: skip
    # The letters of the column are no values.
    wrong = {"id": "id", "where": {"arm": "D"}, "levels": {"arm": "Drug"}}
    stops(lambda: ts.subject_data(SUBJECTS, **wrong).table().add_count("sex"),
          "never holds 'D'")  # fmt: skip


# ---- stats=


def test_two_statistics_with_only_a_space_between_them_stop():
    def table(stats):
        return safety().table().add_summary("weight", stats=stats)

    stops(lambda: table("n missing"), '"missing"', '"n, missing"', "only a space")
    stops(lambda: table("mean sd"), r'"mean \(sd\)"', '"mean, sd"')
    stops(lambda: table({"A": "median q1"}), '"median, q1"')
    stops(lambda: safety().table().add_count("sex", stats="n %"), r'"n \(%\)"')
    # S09 has no weight: 4 and 4 values.
    assert row(only_page(table("n, missing")), "weight") == ["4, 0", "4, 1"]
    assert row(only_page(table("missing")), "weight") == ["0", "1"]
    for fine in ("mean ci", "geometric mean", "{n} {missing}"):
        assert table(fine) is not None


# ---- precision()


def test_an_underscore_stands_for_the_space_of_a_statistic():
    table = safety().table().add_summary("age", stats="geometric mean (geometric cv)")
    page = only_page(table.precision(geometric_mean=".3f", geometric_cv=".2f"))
    for i, arm in enumerate(["Placebo", "Drug"]):
        logs = np.log(SUBJECTS[(SUBJECTS["safe"] == "Y") & (SUBJECTS["arm"] == arm)]
                      ["age"])  # fmt: skip
        cv = 100 * np.sqrt(np.exp(logs.var(ddof=1)) - 1)
        want = f"{np.exp(logs.mean()):.3f} ({cv:.2f})"
        assert row(page, "age")[i] == want
    stops(lambda: table.precision(geometric_men=".1f"), "Did you mean 'geometric mean'")


def test_a_number_as_a_format_shows_a_line_that_works():
    table = safety().table().add_summary("age", stats="mean")
    stops(lambda: table.precision(mean=2), 'mean=".2f"')
    stops(lambda: table.precision(2), r'precision\("\.2f"\)')
    for wrong in (lambda: table.precision(mean=2), lambda: table.precision(2)):
        with pytest.raises(InputError) as found:
            wrong()
        assert "data=" not in str(found.value)
    assert row(only_page(table.precision(mean=".2f")), "age") == ["69.00", "66.00"]


def test_decimals_that_change_nothing_stop():
    table = safety().table().add_summary("age", stats="{mean:.1f}")
    assert row(only_page(table), "age") == ["69.0", "66.0"]
    stops(lambda: table.precision(mean=".2f"), "changes nothing", r"\{mean:\.1f\}")
    stops(lambda: table.precision(".2f"), "changes nothing")
    stops(lambda: table.precision(rows="age", mean=".2f"), "changes nothing")
    stops(lambda: table.precision(median=".2f"), "changes nothing", "mean")
    both = table.add_summary("weight", stats="mean").precision(mean=".3f")
    assert row(only_page(both), "age") == ["69.0", "66.0"]  # the pattern wins
    assert row(only_page(both), "weight") == ["69.475", "69.150"]
    # One of the two is enough: a house style names more than a table has.
    assert only_page(both.precision(mean=".2f", median=".1f"))
    # A number that nobody can calculate is no mistake of the user.
    few = pd.DataFrame({"x": [1.5]})
    one = (
        ts.table(few, one_row_per_subject=True)
        .add_summary("x", stats="sd")
        .precision(sd=".2f")
    )
    assert row(only_page(one), "x") == ["NE"]
    nobody = ts.table(few.head(0), one_row_per_subject=True).add_summary(
        "x", stats="mean"
    )
    assert nobody.precision(mean=".2f").pages


def test_rows_of_precision_name_the_columns_that_split_the_table():
    adlb = pilot("adlb")
    table = everyone().table(adlb, row_groups=["PARAM", "AVISIT"])
    table = table.add_summary("AVAL", stats="mean")
    stops(lambda: table.precision(rows={"PARAMCD": "K"}, mean=".3f"),
          "split this table", "PARAM", "AVISIT", "not PARAMCD")  # fmt: skip
    potassium = "Potassium (mmol/L)"
    assert potassium in set(adlb["PARAM"])
    stops(lambda: table.precision(rows={"PARAM": "K"}, mean=".3f"),
          "no row fits", re.escape(potassium))  # fmt: skip
    plain = safety().table().add_summary("age", stats="mean")
    stops(lambda: plain.precision(rows={"sex": "F"}, mean=".3f"), "printed label")


# ---- where= of a row that names a section, a page or a subgroup


def test_a_row_for_one_test_has_no_rows_in_the_other_sections():
    adlb = pilot("adlb")
    adlb = adlb[adlb["AVISIT"] == "Baseline"]
    study = everyone(levels={"TRT01A": ARMS})
    alt = adlb[adlb["PARAMCD"] == "ALT"].merge(
        pilot("adsl")[["USUBJID", "TRT01A"]], on="USUBJID"
    )
    want = [f"{alt[alt['TRT01A'] == a]['AVAL'].mean():.1f}" for a in ARMS]
    names = sorted(adlb["PARAMCD"].unique())

    def table(**words):
        return study.table(adlb, **words)

    only = {"stats": "mean", "where": {"PARAMCD": "ALT"}}
    page = only_page(table(row_groups="PARAMCD").add_summary("AVAL", **only))
    assert order(page, *names) == ["ALT"]
    assert full_rows(page) == [want]
    # Another step keeps the other sections.
    both = table(row_groups="PARAMCD").add_summary("AVAL", stats="n")
    page = only_page(both.add_summary("AVAL", **only))
    assert order(page, *names) == names
    assert len(full_rows(page)) == len(names) + 1
    assert full_rows(page)[1] == want
    # Pages: no page without rows.
    pages = table(pages="PARAMCD").add_summary("AVAL", **only).pages
    assert [p.label for p in pages] == ["PARAMCD: ALT"]
    # "!=" excludes the one section.
    no = {"stats": "mean", "where": {"PARAMCD": "!=ALT"}}
    page = only_page(table(row_groups="PARAMCD").add_summary("AVAL", **no))
    assert order(page, *names) == [n for n in names if n != "ALT"]


def test_a_row_for_the_women_has_no_rows_below_the_men():
    table = safety().table(subgroups="sex")
    page = only_page(table.add_summary("age", stats="mean", where={"sex": "F"}))
    assert order(page, "F", "M") == ["F"]
    page = only_page(
        table.add_count("race").add_summary("age", stats="mean", where={"sex": "F"})
    )
    assert order(page, "F", "M") == ["F", "M"]
    assert len(rows(page, "age")) == 2  # all subjects, and the women


def test_a_section_without_a_fitting_record_still_prints_zero():
    table = safety().table(EVENTS, row_groups="class")
    page = only_page(table.add_count(rows="Severe", where={"sev": "SEVERE"}))
    # S01 has a severe rash, S06 a severe headache.
    assert full_rows(page) == [["1 (25.0)", "0"], ["0", "1 (20.0)"]]
    # A class that levels= names and nobody has: the row for it prints 0.
    said = {"class": ["Allergy", "Nervous system", "Eye"]}
    table = safety().table(EVENTS, row_groups="class", levels=said)
    page = only_page(table.add_count(rows="Eye only", where={"class": "Eye"}))
    assert order(page, *said["class"]) == ["Eye"]
    assert full_rows(page) == [["0", "0"]]
    page = only_page(table.add_count(rows="Rash", where={"class": "Allergy"}))
    assert order(page, *said["class"]) == ["Allergy"]


def test_a_part_with_its_own_step_where_keeps_the_comparison():
    table = safety().table(EVENTS, row_groups="class")
    table = table.add_count(rows="Any", where={"class": "Allergy"})
    page = only_page(table.add_comparison("risk ratio", reference="Placebo"))
    assert [cells[:2] for cells in full_rows(page)] == [["3 (75.0)", "2 (40.0)"]]


def test_two_rows_for_two_sections_each_keep_their_name():
    # Beside the name of the section, no line would say which row is the median.
    table = safety().table(row_groups="sex")
    table = table.add_summary("age", stats="mean", where={"sex": "F"})
    table = table.add_summary("age", stats="median", where={"sex": "M"})
    lines = [" ".join(line.split()[:3]) for line in str(table).splitlines()]
    # On placebo the women are 60 and 65 years old, the men 70 and 81.
    assert "age, mean 62.5" in lines
    assert "age, median 75.5" in lines


# ---- names of treatments, ids, N and empty labels


def test_a_wrong_treatment_is_no_missing_column():
    table = everyone().table().add_summary("AGE")
    said = "reference=: there is no treatment 'placebo'. Did you mean 'Placebo'[?]"
    stops(lambda: table.add_comparison("difference (ci)", reference="placebo"), said)
    said = "groups=: there is no treatment 'High'."
    stops(lambda: table.add_comparison("p-value", groups=["Placebo", "High"]), said)


def test_records_with_another_name_for_the_id_say_how_to_rename_it():
    events = EVENTS.rename(columns={"id": "subject"})
    stops(
        lambda: safety().table(events),
        "the subjects are in id, and these data have no variable of this name",
        re.escape('data.rename(columns={"subject": "id"})'),
    )
    # The values find the column, not its name. Polars writes the line its own way.
    events = EVENTS.rename(columns={"id": "zz"})
    said = re.escape('data.rename({"zz": "id"})')
    stops(lambda: safety().table(pl.from_pandas(events)), said)
    # No column holds the ids: the place to change is marked.
    said = re.escape('data.rename(columns={"...": "id"})')
    stops(lambda: safety().table(EVENTS.drop(columns="id")), said)


COUNTED = "N counts the subjects with a record in these data."


def test_records_alone_say_who_n_is():
    adae = pilot("adae")
    page = only_page(ts.table(adae, id="USUBJID").add_count("AESEV"))
    assert COUNTED in page.notes
    assert [*n_of(page).values()] == [adae["USUBJID"].nunique()]
    # One row for each subject, or all subjects known: nothing to say.
    assert COUNTED not in only_page(ts.table(SUBJECTS, id="id").add_count("sex")).notes
    page = only_page(safety().table(EVENTS).add_count("sev"))
    assert COUNTED not in page.notes


def test_an_empty_label_leaves_no_comma_alone():
    table = ts.table(SUBJECTS, id="id", columns="arm", labels={"age": ""})
    made = table.add_summary("age", stats="mean").add_count("sex")
    page = only_page(ts.concat({"Outcome": made}))
    assert [label for label, _ in page.rows][:2] == ["Outcome", "Mean"]
    stops(lambda: table.add_count("sex", rows="  "), "label=False")
    stops(lambda: table.add_count(rows=" "), "needs the text of the row")


def test_one_limit_of_an_interval_needs_its_statistic():
    # "(ci low)" printed both limits and the lower one again.
    table = safety().table()
    stops(lambda: table.add_summary("age", stats="mean (ci low)"), '"mean ci low"')
    page = only_page(table.add_summary("age", stats="mean (mean ci low)"))
    assert re.fullmatch(r"[\d.]+ \([\d.]+\)", full_rows(page)[0][0])


# ---- texts() and precision() on the printed table


def test_a_new_text_for_ne_also_changes_inside_a_cell():
    # Nobody on the drug has the event, so its median and both limits are unknown.
    data = pd.DataFrame({
        "arm": ["Placebo"] * 6 + ["Drug"] * 3, "months": [1, 2, 3, 4, 5, 6, 5, 5, 5],
        "died": [1, 1, 1, 1, 0, 0, 0, 0, 0],
    })  # fmt: skip
    table = ts.table(data, one_row_per_subject=True, columns="arm").add_survival(
        time="months", time_unit="months", event={"died": 1}, stats="median (ci)"
    )
    before = str(table)
    assert ", NE)" in before and "NE, not estimable" in before
    after = str(table.replace_text({"NE": "NR"}))
    assert after.count("NR") == before.count("NE")
    assert "NR, not estimable" in after
    assert "NE" not in after
    assert "estimable" not in str(table.replace_text({"NE": "-"}))


def test_a_row_called_ne_is_no_missing_number():
    data = pd.DataFrame({"state": ["NE", "NY"], "age": [50, 60], "bmi": [None, 20.0]})
    table = ts.table(data, one_row_per_subject=True, columns="state").add_count("state")
    table = table.add_summary("bmi", stats="mean").replace_text({"NE": "-"})
    lines = [line.split() for line in str(table).splitlines()]
    assert ["NE", "1", "(100)", "0"] in lines  # the state keeps its name
    assert ["bmi,", "mean", "-", "20.0"] in lines


def test_a_line_of_a_heading_is_a_text():
    table = everyone().table().add_count("SEX").stat_labels({"n (%)": "Patients (%)"})
    assert str(table).count("Patients (%)") == 3
    assert "n (%)" not in str(table)


def test_an_underscore_stands_for_the_space_in_a_report_too():
    values = pilot("adsl")["AGE"]
    want = f"{np.exp(np.log(values).mean()):.3f}"
    table = ts.table(pilot("adsl"), id="USUBJID")
    table = table.add_summary("AGE", stats="geometric mean")
    report = tr.Report(table).precision(geometric_mean=".3f")
    assert want in str(table.precision(geometric_mean=".3f"))
    assert want in str(report)
