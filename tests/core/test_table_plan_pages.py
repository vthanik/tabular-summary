"""The plan, "Pages, all cases". One line of its table is at least one test.

Not here, because they belong to later stages: a comparison with the treatment on the
pages, subgroups, a table that is too long for one sheet, a page value in the title,
Excel, HTML, one file for each page, figures.
"""

from __future__ import annotations

import pytest
from table_data import (
    EVENTS,
    GRADES,
    SHIFT,
    TERMS,
    VISITS,
    cell,
    everything,
    full_rows,
    heading,
    labels,
    n_of,
    n_percent,
    only_page,
    order,
    pilot,
    pilot_safety,
    row,
    rows,
    safety,
    stops,
)

NAMES = {"arm": "Treatment", "sex": "Sex", "stage": "Stage", "param": "Parameter"}


def page_labels(table) -> list[str]:
    """Without N, which ``total_n`` reads."""
    return [page.label.partition(" (N=")[0] for page in table.pages]


def ends(table) -> list[str]:
    """The value of the last page column of each page."""
    return [label.split(": ")[-1] for label in page_labels(table)]


def total_n(table) -> list[int]:
    """N of tables with the treatment on the pages: it stands behind the label."""
    return [int(page.label.partition("(N=")[2].rstrip(")")) for page in table.pages]


# ---- two page columns


def test_the_first_page_column_changes_slowest():
    table = safety().table(EVENTS, pages=["arm", "sex"], labels=NAMES)
    assert page_labels(table.add_count("term")) == [
        "Treatment: Placebo, Sex: F",
        "Treatment: Placebo, Sex: M",
        "Treatment: Drug, Sex: F",
        "Treatment: Drug, Sex: M",
    ]


def test_the_order_of_the_page_columns_is_that_of_the_list():
    table = safety().table(EVENTS, pages=["sex", "arm"], labels=NAMES)
    assert page_labels(table.add_count("term")) == [
        "Sex: F, Treatment: Placebo",
        "Sex: F, Treatment: Drug",
        "Sex: M, Treatment: Placebo",
        "Sex: M, Treatment: Drug",
    ]


def test_each_page_has_n_of_its_combination():
    table = safety().table(EVENTS, pages=["arm", "sex"]).add_count("term")
    assert total_n(table) == [2, 2, 3, 2]
    assert row(table.pages[0], "Rash") == ["1 (50.0)"]  # S01 of S01 S02
    assert row(table.pages[2], "Headache") == ["3 (100)"]  # S05 S06 S07
    assert row(table.pages[3], "Rash") == ["1 (50.0)"]  # S08 of S08 S09


def test_one_page_column_as_a_text_is_the_same_as_a_list():
    one, listed = (
        safety().table(EVENTS, pages=p, labels=NAMES).add_count("term")
        for p in ("sex", ["sex"])
    )
    assert page_labels(one) == page_labels(listed) == ["Sex: F", "Sex: M"]
    assert [n_of(p) for p in one.pages] == [
        {"Placebo": 2, "Drug": 3}, {"Placebo": 2, "Drug": 2},
    ]  # fmt: skip


def test_the_names_of_levels_stand_in_the_label():
    levels = {"sex": {"Men": "M", "Women": "F"}}
    table = safety().table(EVENTS, pages="sex", labels=NAMES, levels=levels)
    assert page_labels(table.add_count("term")) == ["Sex: Men", "Sex: Women"]


def test_labels_and_levels_of_the_subject_data_count_too():
    levels = {"arm": ["Placebo", "Drug"], "sex": {"Men": "M", "Women": "F"}}
    subjects = safety(levels=levels, labels=NAMES)
    table = subjects.table(EVENTS, pages="sex").add_count("term")
    assert page_labels(table) == ["Sex: Men", "Sex: Women"]


# ---- a combination without subjects


def test_a_combination_without_subjects_has_no_page():
    table = safety(levels={}).table(EVENTS, pages=["arm", "stage"], labels=NAMES)
    assert sorted(page_labels(table.add_count("term"))) == [
        "Treatment: Drug, Stage: III",
        "Treatment: Drug, Stage: IV",
        "Treatment: Placebo, Stage: III",  # nobody on Placebo has stage IV
    ]


def test_a_combination_without_subjects_has_a_page_if_it_is_listed():
    levels = {"arm": ["Placebo", "Drug"], "stage": ["III", "IV"], "term": TERMS}
    table = safety().table(EVENTS, pages=["arm", "stage"], labels=NAMES, levels=levels)
    table = table.add_count("term")
    assert page_labels(table) == [
        "Treatment: Placebo, Stage: III",
        "Treatment: Placebo, Stage: IV",
        "Treatment: Drug, Stage: III",
        "Treatment: Drug, Stage: IV",
    ]
    assert total_n(table) == [4, 0, 2, 3]
    assert row(table.pages[1], "Headache")[0].startswith("0")


# ---- subjects, but no records


def test_a_row_with_a_label_prints_0_on_a_page_without_records():
    """Only two women had a serious event."""
    table = safety().table(EVENTS, where={"serious": "Y"}, pages="sex")
    women, men = table.add_count(rows="Serious event").pages
    assert row(women, "Serious event") == ["1 (50.0)", "1 (33.3)"]  # S01 | S06
    assert n_of(men) == {"Placebo": 2, "Drug": 2}
    assert row(men, "Serious event") == ["0", "0"]


def test_listed_values_print_0_on_a_page_without_records():
    table = safety().table(EVENTS, where={"serious": "Y"}, pages="sex",
                           levels={"term": TERMS})  # fmt: skip
    women, men = table.add_count("term").pages
    assert order(men, *TERMS) == order(women, *TERMS) == TERMS
    assert [row(men, term) for term in TERMS] == [["0", "0"]] * 4


def test_a_mean_prints_ne_on_a_page_without_records():
    """Only the women were weighed."""
    data = VISITS[(VISITS["param"] == "Weight") & (VISITS["visit"] == "Week 2")]
    data = data[data["id"].isin(["S01", "S02", "S05", "S06", "S07"])]  # women
    table = safety().table(data, pages="sex").add_summary("value")
    women, men = table.pages
    assert row(women, "mean (sd)")[1].startswith("65.7 (")  # 61 70 66
    assert n_of(men) == {"Placebo": 2, "Drug": 2}
    assert row(men, "mean (sd)") == ["NE", "NE"]
    assert row(men, "n") == ["0", "0"]


def test_no_data_is_printed_if_no_row_can_be_made():
    table = safety().table(EVENTS, where={"serious": "Y"}, pages="sex")
    women, men = table.add_count("term").pages
    assert "No data" not in everything(women)
    assert "No data" in everything(men)
    assert n_of(men) == {"Placebo": 2, "Drug": 2}  # the headings stay


def test_no_data_is_printed_for_events_without_any_record():
    page = only_page(safety().table(EVENTS.iloc[:0]).add_count("term"))
    assert "No data" in everything(page)
    assert n_of(page) == {"Placebo": 4, "Drug": 5}


# ---- a page column of the records


def test_n_stays_if_the_page_column_belongs_to_the_records():
    """Pulse was measured in four subjects only."""
    table = safety().table(VISITS, where={"visit": "Week 2"}, pages="param",
                           labels=NAMES)  # fmt: skip
    table = table.add_summary("value", stats="mean")
    assert page_labels(table) == ["Parameter: Pulse", "Parameter: Weight"]
    assert [n_of(p) for p in table.pages] == [{"Placebo": 4, "Drug": 5}] * 2
    assert [full_rows(p) for p in table.pages] == [
        [["72.0", "82.0"]],  # 70 74 | 80 84
        [["71.5", "75.0"]],  # 60 64 80 82 | 61 70 66 90 88
    ]


def test_pages_can_mix_a_column_of_the_subjects_and_one_of_the_records():
    table = safety().table(VISITS, where={"visit": "Week 2"}, pages=["param", "sex"],
                           labels=NAMES)  # fmt: skip
    table = table.add_summary("value", stats="mean")
    have = {p.label: p for p in table.pages}
    women = have["Parameter: Weight, Sex: F"]
    assert n_of(women) == {"Placebo": 2, "Drug": 3}
    assert full_rows(women) == [["62.0", "65.7"]]  # 60 64 | 61 70 66


# ---- the treatment on the pages


@pytest.mark.parametrize("columns", ["arm", ["arm", "grade"]])
def test_the_treatment_on_the_pages_and_in_the_columns_stops(columns):
    table = {"pages": "arm", "columns": columns, "per_subject": {"grade": "highest"}}
    stops(lambda: safety().table(EVENTS, **table).add_count("term"), "arm", "pages",
          "columns")  # fmt: skip


def test_the_treatment_on_the_pages_gives_one_column_with_n_of_the_page():
    table = safety().table(EVENTS, pages="arm", labels=NAMES).add_count("term")
    assert page_labels(table) == ["Treatment: Placebo", "Treatment: Drug"]
    assert total_n(table) == [4, 5]
    assert [row(p, "Headache") for p in table.pages] == [["2 (50.0)"], ["3 (60.0)"]]


def test_the_treatment_on_the_pages_with_grades_in_the_columns():
    table = safety().table(EVENTS, pages="arm", columns="grade",
                           levels={"grade": GRADES},
                           per_subject={"grade": "highest"})  # fmt: skip
    placebo, drug = table.add_count("term").pages
    assert row(placebo, "Headache") == ["1 (25.0)", "1 (25.0)", "0"]  # S03, S01
    assert row(drug, "Headache") == ["1 (20.0)"] * 3  # S05, S07, S06


def test_a_shift_table_with_one_page_for_each_treatment():
    table = safety().table(SHIFT, columns="worst", pages="arm", denominator_by="base")
    placebo, drug = table.add_count("base").add_denominator().pages
    # 100 % is the same in all columns of a row, so it stands in a column N before them.
    assert [heading(c)[-1] for c in placebo.columns] == ["N", "0", "1", "2"]
    # start 0: S01 S02 S04, worst 0, 1 and 2. Start 1: S03, worst 1.
    assert row(placebo, "0") == ["3", "1 (33.3)", "1 (33.3)", "1 (33.3)"]
    assert row(placebo, "1") == ["1", "0", "1 (100)", "0"]
    # start 0: S05 S06 S08, worst 0 1 0. Start 1: S07, worst 2.
    assert row(drug, "0") == ["3", "2 (66.7)", "1 (33.3)", "0"]
    assert row(drug, "1") == ["1", "0", "0", "1 (100)"]


def test_the_row_total_stands_in_each_cell_and_nobody_is_0_of_0():
    table = safety().table(EVENTS, pages="arm", columns="grade",
                           denominator="row_total",
                           levels={"grade": GRADES, "term": TERMS},
                           per_subject={"grade": "highest"})  # fmt: skip
    placebo, drug = table.add_count("term", stats="n/N (%)").pages
    assert row(placebo, "Headache") == ["1/2 (50.0)", "1/2 (50.0)", "0/2"]  # S03, S01
    assert row(drug, "Headache") == ["1/3 (33.3)"] * 3  # S05, S07, S06
    assert row(drug, "Itching") == ["0/0 (-)"] * 3  # nobody


# ---- total=


def test_total_is_one_more_column():
    table = safety().table(EVENTS, total="All subjects").add_count("term")
    page = only_page(table)
    assert n_of(page) == {"Placebo": 4, "Drug": 5, "All subjects": 9}
    assert cell(page, "Headache", "All subjects") == "5 (55.6)"
    assert cell(page, "Dizziness", "All subjects") == "2 (22.2)"  # S04 S07


def test_total_is_a_column_on_each_page():
    table = safety().table(EVENTS, total="All subjects", pages="sex").add_count("term")
    women, men = table.pages
    assert n_of(women)["All subjects"] == 5
    assert n_of(men)["All subjects"] == 4
    assert cell(women, "Headache", "All subjects") == "4 (80.0)"


def test_total_is_the_last_page_if_the_treatment_is_on_the_pages():
    table = safety().table(EVENTS, total="All subjects", pages="arm")
    table = table.add_count("term")
    assert ends(table) == ["Placebo", "Drug", "All subjects"]
    assert total_n(table) == [4, 5, 9]
    assert row(table.pages[-1], "Headache") == ["5 (55.6)"]


def test_total_gives_last_pages_for_each_other_page_value():
    table = safety().table(EVENTS, total="All subjects", pages=["arm", "sex"],
                           labels=NAMES)  # fmt: skip
    table = table.add_count("term")
    assert page_labels(table)[-2:] == [
        "Treatment: All subjects, Sex: F",
        "Treatment: All subjects, Sex: M",
    ]
    assert total_n(table) == [2, 2, 3, 2, 5, 4]


# ---- with sections


def test_sections_stand_inside_the_pages():
    table = safety().table(VISITS, pages="param", row_groups="visit")
    pulse, weight = table.add_summary("value", stats=["n", "mean"]).pages
    names = [x for x in labels(weight) if "Week" in x]
    assert [x.split(": ")[-1] for x in names] == ["Week 2", "Week 10"]
    assert rows(weight, "mean") == [["71.5", "75.0"], ["70.0", "74.3"]]
    assert rows(weight, "n") == [["4", "5"], ["3", "4"]]
    assert rows(pulse, "mean")[0] == ["72.0", "82.0"]


def test_a_section_with_one_row_is_one_line():
    """The cells stand beside the visit and not one level below it."""
    table = safety().table(VISITS, where={"param": "Weight"}, row_groups="visit",
                           labels={"visit": "Visit"})  # fmt: skip
    page = only_page(table.add_summary("value", stats="mean"))
    assert [label.split(": ")[-1] for label in labels(page)][-2:] == [
        "Week 2", "Week 10",
    ]  # fmt: skip
    assert [cells for _, cells in page.rows][-2:] == [
        ["71.5", "75.0"],
        ["70.0", "74.3"],
    ]
    assert len(full_rows(page)) == 2


def test_sex_outside_the_visits_is_the_first_of_two_sections():
    table = safety().table(VISITS, where={"param": "Weight"},
                           row_groups=["sex", "visit"])  # fmt: skip
    page = only_page(table.add_summary("value", stats=["n", "mean"]))
    assert rows(page, "mean") == [
        ["62.0", "65.7"],  # women, week 2: 60 64 | 61 70 66
        ["63.5", "67.7"],  # women, week 10: 62 65 | 60 72 71
        ["81.0", "89.0"],  # men, week 2: 80 82 | 90 88
        ["83.0", "94.0"],  # men, week 10: 83 | 94
    ]


# ---- the pilot study


def test_one_country_is_one_page_and_n_is_that_of_the_study():
    table = pilot_safety().table(pilot("adae"), pages="COUNTRY").add_count(rows="Any")
    page = only_page(table)
    assert page.label.endswith("United States")
    assert n_of(page) == {
        "Placebo": 86, "Xanomeline Low Dose": 96, "Xanomeline High Dose": 72,
    }


def test_each_site_has_its_own_n():
    adsl = pilot("adsl")
    table = pilot_safety().table(pilot("adae"), pages="SITEID").add_count(rows="Any")
    ill = set(pilot("adae")["USUBJID"])
    assert sorted(ends(table)) == sorted(str(x) for x in adsl["SITEID"].unique())
    for page in table.pages:
        own = adsl[adsl["SITEID"] == int(page.label.split(": ")[-1])]
        want = own["TRT01A"].value_counts().to_dict()
        assert {k: n for k, n in n_of(page).items() if n} == want
        for arm, n in want.items():
            count = own[own["TRT01A"] == arm]["USUBJID"].isin(ill).sum()
            assert cell(page, "Any", arm) == n_percent(count, n)


def test_the_laboratory_shift_of_the_pilot_study():
    """The table of the plan, against a pandas crosstab for each cell."""
    data = pilot("adlbgr")
    table = pilot_safety().table(data, columns="ATOXGR", row_groups="PARAM",
                                 pages="TRT01A", denominator_by="BTOXGR",
                                 where={"PARAMCD": "WBC"},
                                 levels={"BTOXGR": [0, 1, 2, 3]})  # fmt: skip
    table = table.add_count("BTOXGR").add_denominator()
    full = data[data["PARAMCD"] == "WBC"].merge(pilot("adsl")[["USUBJID", "TRT01A"]])
    arms = ["Placebo", "Xanomeline High Dose", "Xanomeline Low Dose"]
    assert sorted(ends(table)) == arms
    for page in table.pages:
        arm = page.label.split(": ")[-1].partition(" (N=")[0]
        own = full[full["TRT01A"] == arm]
        normal = own[own["BTOXGR"] == 0]
        for worst, count in normal["ATOXGR"].value_counts().items():
            assert cell(page, "0", str(worst)) == n_percent(count, len(normal))
        assert cell(page, "0", "N") == str(len(normal))


def test_a_treatment_with_a_number_column_beside_it_follows_this_number():
    table = pilot_safety().table(pilot("adae"), pages="TRT01A").add_count(rows="Any")
    # TRT01AN 1 2 3
    assert ends(table) == ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]


def test_a_page_column_that_nobody_has_stops():
    stops(lambda: safety().table(EVENTS, pages="zone").add_count("term"), "zone",
          "no variable")  # fmt: skip
    stops(lambda: safety().table(EVENTS, pages="contry").add_count("term"), "country")


def test_values_of_the_pages_are_in_the_order_of_levels():
    levels = {"country": ["Spain", "Japan", "Italy"]}
    table = safety().table(EVENTS, pages="country", levels=levels)
    assert ends(table.add_count("term")) == ["Spain", "Japan", "Italy"]
