"""A forest plot of a table: it draws the numbers that the table prints."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
import pytest
from looking import faults, texts

import tabsummary as ts
from tabsummary import InputError

DRAW = np.random.default_rng(7)
SIZE = 240
PEOPLE = pd.DataFrame(
    {
        "id": range(SIZE),
        "arm": [("Placebo", "Low", "High")[i % 3] for i in range(SIZE)],
        "sex": DRAW.choice(["Women", "Men"], SIZE),
        "stage": DRAW.choice(["II", "III", "IV"], SIZE),
        "age": DRAW.normal(60, 9, SIZE).round(),
        "weight": DRAW.normal(80, 12, SIZE).round(1),
        "time": DRAW.exponential(12, SIZE).round(1) + 0.1,
        "died": DRAW.integers(0, 2, SIZE),
    }
)
LABELS = {"sex": "Sex", "stage": "Stage", "age": "Age"}
TWO = ts.subject_data(PEOPLE, id="id", by="arm", where={"arm": ["Placebo", "High"]},
                      labels=LABELS)  # fmt: skip
ALL = ts.subject_data(PEOPLE, id="id", by="arm", labels=LABELS)


def survival(*words, **more):
    asked = words or ("hazard ratio (ci)",)
    return (
        TWO.table(subgroups=["sex", "stage"], **more)
        .add_survival(time="time", time_unit="months", event={"died": 1})
        .add_comparison(*asked, reference="Placebo")
    )


def rows(plot):
    """The names at the left, with their indent."""
    (label,) = [c for c in plot._spec.panels[0].columns if c.first]
    return [*zip(label.texts, label.indent, strict=True)]


def behind(table, name):
    """Estimate, low and high of each row of the table, read from its numbers."""
    n = table.numbers
    parts = [
        n[n["statistic"] == name + k]["value"] for k in ("", " ci low", " ci high")
    ]
    return np.column_stack([p.to_numpy(float) for p in parts])


def drawn(plot):
    return plot.numbers[["estimate", "conf_low", "conf_high"]].to_numpy(float)


def test_subgroups_stand_in_one_row_each():
    table = survival()
    plot = ts.plot.forest(table)
    assert rows(plot) == [
        ("All subjects", 0), ("Sex", 0), ("Men", 1), ("Women", 1),
        ("Stage", 0), ("II", 1), ("III", 1), ("IV", 1),
    ]  # fmt: skip
    np.testing.assert_allclose(drawn(plot), behind(table, "hazard ratio"))
    assert [*plot.numbers["row_group"]] == ["", *["Sex"] * 2, *["Stage"] * 3]
    counts = PEOPLE[PEOPLE["arm"] != "Low"].groupby("sex")["id"].count()
    assert [*plot.numbers["weight"]][:3] == [160, counts["Men"], counts["Women"]]


def cells(table, word):
    """The printed cells of a statistic: below its heading, or beside its name."""
    page = table.pages[0]
    printed = [(n, [" ".join(c.split()) for c in row]) for n, row in page.rows]
    heads = [" ".join(" ".join(c).split()) for c in page.columns]
    at = [i for i, head in enumerate(heads) if word in head]
    found = [row[i] for i in at for _, row in printed]
    beside = [c for name, row in printed if word in name for c in row]
    return [c for c in found or beside if c]


def column(plot, key, panel=None):
    """The texts of this column of the figure, from the top."""
    return [" ".join(t.split()) for p in plot._spec.panels for c in p.columns
            if c.key == key and panel in (None, p.name)
            for t in c.texts if t]  # fmt: skip


VISITS = pd.concat(
    [PEOPLE[["id"]].assign(visit=v, pain=DRAW.normal(5, 2, SIZE).round(1),
                           sleep=DRAW.normal(7, 1, SIZE).round(1))
     for v in ("Week 4", "Week 8")]
)  # fmt: skip
EVENTS = pd.DataFrame(
    [(i, t, c) for i in range(SIZE)
     for t, c in (("Rash", "Skin"), ("Itch", "Skin"), ("Cough", "Lung"))
     if DRAW.random() < 0.3],
    columns=["id", "term", "class"],
)  # fmt: skip
DIED = {"time": "time", "time_unit": "months", "event": {"died": 1}}
OLD = {"rows": "Old", "where": {"age": ">=65"}}
FIRST = {"sex": "Men", "stage": "II"}


def model(table, kind, *predictors, **more):
    said = {"value": "weight"} if kind == "linear" else {"event": {"died": 1}}
    factors = [p for p in predictors if p in FIRST]
    return table.add_model(
        kind, **said, predictors=[*predictors], classes=factors,
        reference={f: FIRST[f] for f in factors}, **more,
    )  # fmt: skip


def against(table, *words, **more):
    return table.add_comparison(*words, reference="Placebo", **more)


def everyone():
    return ts.table(PEOPLE, id="id", labels=LABELS)


CASES = {
    "subgroups": ("Hazard ratio", lambda: survival(
        "hazard ratio (ci)", "p-value", "interaction p-value")),
    "subgroups of several treatments": ("Hazard ratio", lambda: against(
        ALL.table(subgroups="sex").add_survival(**DIED, stats="events"),
        "hazard ratio (ci)", "p-value", "interaction p-value")),
    "means in subgroups": ("minus Placebo", lambda: against(
        TWO.table(subgroups=["sex"]).add_summary("age", "weight"),
        "difference (ci)", "p-value")),
    "adjusted means": ("minus Placebo", lambda: against(
        TWO.table(subgroups="sex").add_summary("weight", stats=["n", "mean (sd)"]),
        "adjusted mean (se)", "difference (ci)", "p-value", covariates=["age"])),
    "medians": ("minus Placebo", lambda: against(
        TWO.table().add_summary("age", stats="median"),
        "median difference (ci)", "p-value")),
    "levels": ("Risk ratio", lambda: against(
        TWO.table().add_count("stage"), "risk ratio (ci)", "p-value", each="row")),
    "one question": ("Risk ratio", lambda: against(
        TWO.table(subgroups="sex").add_count(**OLD), "risk ratio (ci)")),
    "events": ("minus Placebo", lambda: against(
        ALL.table(EVENTS).add_count("term", inside="class"),
        "difference (ci)", "p-value")),
    "events in subgroups": ("minus Placebo", lambda: against(
        TWO.table(EVENTS, subgroups="sex").add_count("term", inside="class"),
        "difference (ci)", "p-value")),
    "rates": ("Rate ratio", lambda: against(
        TWO.table().add_rate(rows="Deaths", count="subjects", time="time",
                             time_unit="years", where={"died": 1}, per="100 years"),
        "rate ratio (ci)", "p-value")),
    "row_groups": ("minus Placebo", lambda: against(
        TWO.table(VISITS, row_groups="visit").add_summary("pain", "sleep"),
        "difference (ci)")),
    "sections and subgroups": ("minus Placebo", lambda: against(
        TWO.table(VISITS, row_groups="visit", subgroups="sex").add_summary("pain"),
        "difference (ci)")),
    "blocks": ("minus Placebo", lambda: against(ts.concat({
        "Start": TWO.table().add_summary("age"),
        "End": TWO.table().add_summary("weight")}), "difference (ci)")),
    "survival below the groups": ("Hazard ratio", lambda: against(
        ALL.table(row_groups="sex").add_survival(**DIED),
        "hazard ratio (ci)", "p-value")),
    "logistic model": ("Odds ratio", lambda: model(
        everyone(), "logistic", "age", "stage")),
    "cox model": ("Hazard ratio", lambda: model(
        everyone(), "cox", "age", "sex", time="time")),
    "linear model": ("Difference", lambda: model(
        everyone(), "linear", "age", "stage")),
    "two models": ("Odds ratio", lambda: ts.concat({
        "Crude": model(everyone(), "logistic", "age", "stage"),
        "Adjusted": model(everyone(), "logistic", "age", "stage", "sex")})),
}  # fmt: skip


@pytest.mark.parametrize("name", [*CASES])
def test_the_figure_prints_the_cells_of_its_table(name):
    """Every estimate, interval and p-value, in the order of the table."""
    head, make = CASES[name]
    table = make()
    plot = ts.plot.forest(table)
    want = cells(table, head)
    assert want and column(plot, "estimate") == want
    tests = column(plot, "p-value") + column(plot, "p for interaction")
    heads = [" ".join(" ".join(c).split()) for c in table.pages[0].columns]
    p = "p" if "p" in heads else "p-value"
    at = [i for i, h in enumerate(heads) if h == p or h.endswith("p-value")]
    printed = [r[i].strip() for _, r in table.pages[0].rows for i in at if r[i].strip()]
    assert sorted(tests) == sorted(printed or cells(table, "p-value"))
    statistic = {"minus Placebo": "difference"}.get(head, head.casefold())
    statistic = "median difference" if name == "medians" else statistic
    for panel, own in plot.numbers.groupby("panel", sort=False):
        n = table.numbers
        n = n[n["group"] == panel] if plot.numbers["panel"].nunique() > 1 else n
        shown = own[["estimate", "conf_low", "conf_high"]].dropna().to_numpy(float)
        want = [n[n["statistic"] == statistic + k]["value"].dropna().to_numpy(float)
                for k in ("", " ci low", " ci high")]  # fmt: skip
        assert_rows(shown, np.column_stack(want))
    assert faults(plot.layout(width=12)._layout_of()) == []
    numbers = plot.numbers["estimate"].dropna()
    shown = [t for t in column(plot, "estimate") if t != "reference"]
    for number, text in zip(numbers, shown, strict=True):
        first = text.split()[0]
        places = len(first.partition(".")[2])
        assert float(first) == pytest.approx(number, abs=0.5001 * 10**-places)


def assert_rows(shown, want):
    """The same rows. Terms with one parent have another order in the numbers."""
    np.testing.assert_allclose(shown[np.lexsort(shown.T)], want[np.lexsort(want.T)])


@pytest.mark.parametrize("name", [*CASES])
def test_the_cells_of_the_groups_stay_in_their_order(name):
    _, make = CASES[name]
    table = make()
    plot, page = ts.plot.forest(table), table.pages[0]
    for i, (head,) in enumerate(page.columns):
        key = head.split("\n")[0]
        if "\nN=" in head or key in ("n", "Events"):
            for panel in plot._spec.panels:
                printed = iter([" ".join(r[i].split()) for _, r in page.rows])
                for text in column(plot, key, panel.name):
                    assert text in printed, (key, text)


def test_the_row_of_all_subjects_is_the_overall_estimate():
    label = ts.plot.forest(survival())._spec.panels[0].columns[0]
    bold = [t for t, b in zip(label.texts, label.bold, strict=True) if b]
    assert bold == ["All subjects", "Sex", "Stage"]


def count(arms=("Placebo", "High"), **rows):
    """Subjects of these arms, counted in the data frame."""
    data = PEOPLE[PEOPLE["arm"].isin(arms)]
    for name, value in rows.items():
        data = data[data[name] == value]
    return len(data)


def in_subgroups(source=TWO, stats="events/n", unit=None, **more):
    """One row for each sex, if ``stats`` is no list."""
    times = {"time_unit": "months"} | ({"display_unit": unit} if unit else {})
    return (
        source.table(**({"subgroups": ["sex"]} | more))
        .add_survival(time="time", event={"died": 1}, stats=stats, **times)
        .add_comparison("hazard ratio (ci)", reference="Placebo")
    )


STAGES = ("II", "III", "IV")
SEXES = ("Men", "Women")
NO_WOMAN_DIED = ts.subject_data(
    PEOPLE.assign(died=PEOPLE["died"].where(PEOPLE["sex"] == "Men", 0)),
    id="id", by="arm", where={"arm": ["Placebo", "High"]},
)  # fmt: skip
OF_TWO = [count(), *(count(sex=x) for x in SEXES)]
AMOUNTS = {
    "one row": (in_subgroups, OF_TWO),
    "a list": (lambda: in_subgroups(stats=["events/n"]), OF_TWO),
    "years": (lambda: in_subgroups(unit="years"), OF_TWO),
    "no event in a level": (lambda: in_subgroups(NO_WOMAN_DIED), OF_TWO),
    "counts": (
        lambda: TWO.table(subgroups=["sex"])
        .add_count(rows="Died", where={"died": 1}, stats="n/N (%)")
        .add_comparison("risk ratio (ci)", reference="Placebo"), OF_TWO),
    "three arms": (
        lambda: in_subgroups(ALL),
        [count(("Placebo", arm), **x) for arm in ("High", "Low")
         for x in ({}, {"sex": "Men"}, {"sex": "Women"})]),
    "two comparisons": (
        lambda: in_subgroups().add_comparison(
            "hazard ratio (ci)", reference="Placebo", covariates=["age"]), OF_TWO * 2),
    "columns of statistics": (
        lambda: in_subgroups(
            stats=["events", "n"], columns="arm", stats_in_columns=True
        ),
        OF_TWO),
    "row_groups": (
        lambda: in_subgroups(row_groups="stage"),
        [count(stage=x, **y) for x in STAGES
         for y in ({}, {"sex": "Men"}, {"sex": "Women"})]),
    "sections of lists": (
        lambda: in_subgroups(row_groups="stage", stats=["events/n"]),
        [count(stage=x, **y) for x in STAGES
         for y in ({}, {"sex": "Men"}, {"sex": "Women"})]),
    "arms inside another column": (
        lambda: in_subgroups(subgroups=["stage"], columns=["sex", "arm"]),
        [count(sex=x, **y) for x in SEXES
         for y in ({}, *({"stage": s} for s in STAGES))]),
}  # fmt: skip


@pytest.mark.parametrize("name", AMOUNTS)
def test_a_square_has_the_size_of_its_own_subgroup(name):
    make, want = AMOUNTS[name]
    plot = ts.plot.forest(make())
    assert [*plot.numbers["weight"]] == want
    drawn_ = [m for p in plot._spec.panels for m in p.marks if m.part == "points"]
    signs = [m.own["marker"] for m in drawn_]
    known = plot.numbers[plot.numbers["estimate"].notna()]
    of_all = known["label"] == "All subjects"
    assert of_all.any()
    assert signs == ["D" if one else "s" for one in of_all]


def test_subgroups_of_one_page_count_the_subjects_of_this_page():
    data = PEOPLE[["id"]].assign(visit="Week 8", seen=1)
    data = pd.concat([data, data.assign(visit="Week 4")])
    table = (
        TWO.table(data, subgroups=["sex"], pages="visit", where={"visit": "Week 8"})
        .add_count(rows="Died", where={"died": 1}, stats="n/N (%)")
        .add_comparison("risk ratio (ci)", reference="Placebo")
    )
    assert [*ts.plot.forest(table).numbers["weight"]] == OF_TWO


def test_means_of_several_variables_are_named_by_the_variable():
    table = (
        TWO.table()
        .add_summary("age", "weight", stats=["mean (sd)", "median"])
        .add_comparison("difference (ci)", reference="Placebo")
    )
    plot = ts.plot.forest(table)
    assert rows(plot) == [("Age", 0), ("weight", 0)]
    np.testing.assert_allclose(drawn(plot), behind(table, "difference"))
    assert plot._spec.panels[0].middle == 0


def test_several_treatments_are_beside_each_other():
    table = ALL.table(subgroups="sex").add_summary("age").add_comparison(
        "difference (ci)", reference="Placebo"
    )  # fmt: skip
    plot = ts.plot.forest(table)
    assert [p.name for p in plot._spec.panels] == ["High", "Low"]
    n = table.numbers
    for group in ("Low", "High"):
        want = n[(n["statistic"] == "difference") & (n["group"] == group)]["value"]
        got = plot.numbers[plot.numbers["panel"] == group]["estimate"]
        np.testing.assert_allclose(got, want)


def test_the_terms_of_a_model_keep_their_reference():
    table = ts.table(PEOPLE, id="id", labels=LABELS).add_model(
        "logistic", event={"died": 1}, predictors=["age", "stage"], classes=["stage"],
        reference={"stage": "II"},
    )  # fmt: skip
    plot = ts.plot.forest(table)
    assert rows(plot) == [("Age", 0), ("Stage", 0), ("II", 1), ("III", 1), ("IV", 1)]
    np.testing.assert_allclose(drawn(plot), behind(table, "odds ratio"))
    texts = {c.key: c.texts for c in plot._spec.panels[0].columns}
    assert "reference" in texts["estimate"] and "p-value" in texts


def test_two_kinds_of_estimates_need_a_choice():
    table = TWO.table(subgroups="sex").add_count(rows="Old", where={"age": ">=65"})
    table = table.add_comparison(
        "risk ratio (ci)", "difference (ci)", reference="Placebo"
    )
    with pytest.raises(InputError, match='measure="risk ratio"'):
        ts.plot.forest(table)
    ratio = ts.plot.forest(table, measure="risk ratio")
    np.testing.assert_allclose(drawn(ratio), behind(table, "risk ratio"))
    assert ratio._spec.panels[0].middle == 1
    other = ts.plot.forest(table, measure="Difference")
    np.testing.assert_allclose(drawn(other), behind(table, "difference"))


def test_means_and_percentages_have_no_common_axis():
    table = TWO.table().add_summary("age").add_count("sex")
    with pytest.raises(InputError, match="means and percentages"):
        ts.plot.forest(table.add_comparison("difference (ci)", reference="Placebo"))


def test_what_a_table_cannot_draw_is_said():
    plain = TWO.table().add_summary("age")
    with pytest.raises(
        InputError, match=re.escape('.add_comparison("difference (ci)"')
    ):
        ts.plot.forest(plain)
    with pytest.raises(InputError, match="2 pages"):
        ts.plot.forest(
            TWO.table(pages="sex").add_summary("age").add_comparison(
                "difference (ci)", reference="Placebo")
        )  # fmt: skip
    for word in ({"label": "sex"}, {"where": {"sex": "Men"}}, {"panels": "sex"}):
        with pytest.raises(InputError, match="knows its rows and columns already"):
            ts.plot.forest(survival(), **word)
    with pytest.raises(InputError, match=re.escape('"hazard ratio (90% ci)"')):
        ts.plot.forest(survival(), confidence=0.9)
    with pytest.raises(InputError, match=re.escape('.precision(hazard_ratio=".3f")')):
        ts.plot.forest(survival()).precision(estimate=".3f")


def test_estimates_below_the_treatments_are_a_row_for_each():
    table = (
        ALL.table()
        .add_survival(time="time", time_unit="months", event={"died": 1}, times=[12])
        .add_comparison("hazard ratio (ci)", "p-value", reference="Placebo")
    )
    plot = ts.plot.forest(table)
    assert rows(plot) == [("High against Placebo", 0), ("Low against Placebo", 0)]
    found = plot.numbers.set_index("label")
    n = table.numbers[table.numbers["statistic"] == "hazard ratio"].set_index("group")
    for group in ("High", "Low"):
        assert (
            found.loc[f"{group} against Placebo", "estimate"] == n.loc[group, "value"]
        )
    p = plot.results[plot.results["statistic"] == "p-value"]
    assert len(p) == 2 and p["value"].between(0, 1).all()


@pytest.mark.parametrize(
    ("name", "head"),
    [
        ("subgroups", "Events, n (%)"),
        ("subgroups of several treatments", "time, Events"),
        ("means in subgroups", "Mean (SD)"),
        ("medians", "Median"),
        ("one question", "Old, n (%)"),
        ("events", "n (%)"),
        ("rates", "Rate (95% CI)"),
    ],
)
def test_the_columns_say_what_they_show(name, head):
    plot = ts.plot.forest(CASES[name][1]())
    assert f"Placebo\n{head}" in [c.head for c in plot._spec.panels[0].columns]


# ---- the names of the rows


@pytest.mark.parametrize(
    ("name", "want"),
    [
        ("means in subgroups", [
            ("All subjects", 0), ("Age", 1), ("weight", 1), ("Sex", 0), ("Men", 1),
            ("Age", 2), ("weight", 2), ("Women", 1), ("Age", 2), ("weight", 2)]),
        ("row_groups", [
            ("Week 4", 0), ("pain", 1), ("sleep", 1),
            ("Week 8", 0), ("pain", 1), ("sleep", 1)]),
        ("blocks", [("Start", 0), ("Age", 1), ("End", 0), ("weight", 1)]),
        ("survival below the groups", [
            ("Men", 0), ("High against Placebo", 1), ("Low against Placebo", 1),
            ("Women", 0), ("High against Placebo", 1), ("Low against Placebo", 1)]),
    ],
)  # fmt: skip
def test_the_rows_have_the_names_of_the_table(name, want):
    assert rows(ts.plot.forest(CASES[name][1]())) == want


def test_a_row_with_one_pair_of_groups_has_the_name_of_its_section():
    table = against(
        TWO.table(row_groups="sex").add_survival(**DIED), "hazard ratio (ci)"
    )
    plot = ts.plot.forest(table)
    assert rows(plot) == [("Men", 0), ("Women", 0)]
    assert column(plot, "estimate") == cells(table, "Hazard ratio")
    assert plot._spec.panels[0].x.label == "Hazard ratio (High / Placebo)"


def test_the_text_of_a_block_does_not_take_the_place_of_its_row():
    table = ts.concat({
        "Start": TWO.table().add_summary("age", stats="mean (sd)"),
        "End": TWO.table().add_summary("weight", stats="mean (sd)"),
    })  # fmt: skip
    assert rows(ts.plot.forest(against(table, "difference (ci)"))) == [
        ("Start", 0), ("Age", 1), ("End", 0), ("weight", 1),
    ]  # fmt: skip


def test_the_heading_of_an_interaction_does_not_repeat_the_groups():
    """Each plot is named by its group already."""
    plot = ts.plot.forest(CASES["subgroups of several treatments"][1]())
    for panel in plot._spec.panels:
        (head,) = [c.head for c in panel.columns if c.key == "p for interaction"]
        assert head == "Interaction\np-value"


def test_the_same_variable_in_two_models_has_two_headings():
    found = ts.plot.forest(CASES["two models"][1]()).numbers
    assert [*dict.fromkeys(found["row_group"])] == [
        "Crude", "Crude, Stage", "Adjusted", "Adjusted, Stage", "Adjusted, Sex",
    ]  # fmt: skip


# ---- what the table says passes on


def test_differences_at_two_times_are_two_measures():
    """They were mixed: the figure took the last one."""
    said = TWO.table().add_survival(**DIED)
    table = against(said, "difference at 6 (ci)", "difference at 12 (ci)")
    with pytest.raises(InputError, match="difference at 6 and difference at 12"):
        ts.plot.forest(table)
    n = table.numbers[table.numbers["statistic"].str.startswith("difference at")]
    for months, text in zip((6, 12), cells(table, "Difference at"), strict=True):
        plot = ts.plot.forest(table, measure=f"difference at {months}")
        assert column(plot, "estimate") == [text]
        own = n[n["level"].astype(str) == str(months)]["value"]
        np.testing.assert_allclose(drawn(plot)[0], own)
        assert plot._spec.panels[0].x.label == f"Difference at {months}"


def test_the_choice_of_a_measure_keeps_the_two_groups_at_the_axis():
    table = against(TWO.table().add_count(**OLD), "risk ratio (ci)", "difference (ci)")
    plot = ts.plot.forest(table, measure="risk ratio")
    assert plot._spec.panels[0].x.label == "Risk ratio (High / Placebo)"


def test_own_texts_and_decimals_of_the_table():
    table = survival("hazard ratio (ci)", "p-value")
    table = table.replace_text({"Women": "Female"}).precision(
        hazard_ratio=".3f", p=".4f"
    )
    plot = ts.plot.forest(table)
    said = texts(plot._layout_of(), "text_columns")
    assert "Female" in said and "Women" not in said
    printed = cells(table, "Hazard ratio")
    assert {*printed} <= {*said} and printed[0].startswith("0.673 (")
    assert column(plot, "estimate") == printed


def test_a_decimal_comma_of_the_figure():
    plain = ts.plot.forest(survival("hazard ratio (ci)", "p-value"))
    comma = texts(plain.formats(decimal_mark=",")._layout_of(), "text_columns")
    want = [t.replace(",", ";").replace(".", ",") for t in column(plain, "estimate")]
    assert {*want} <= {*comma}
    assert not [t for t in comma if re.search(r"\d\.\d", t)]


def test_the_word_for_decimals_is_one_that_the_table_takes():
    """The message named ``difference_at=``, and the table refused it."""
    table = against(TWO.table().add_survival(**DIED), "difference at 6 (ci)")
    with pytest.raises(InputError, match="texts of its table") as error:
        ts.plot.forest(table).precision(estimate=".3f")
    word = re.search(r'\.precision\((\w+)="(.+?)"\)', str(error.value))
    (text,) = cells(table.precision(**{word[1]: word[2]}), "Difference at")
    assert len(text.split()[0].partition(".")[2]) == 3


def test_the_results_of_a_table_are_its_numbers():
    """Each number with its method, its groups and the printed text."""
    table = survival("hazard ratio (ci)", "p-value", "interaction p-value")
    found = ts.plot.forest(table).results
    first = found[found["label"] == "All subjects"].set_index("statistic")
    assert [*first.index] == ["hazard ratio", "hazard ratio ci low",
                              "hazard ratio ci high", "p-value"]  # fmt: skip
    assert {*first["versus"]} == {"Placebo"} and {*first["group"]} == {"High"}
    assert "Wald" in first.loc["hazard ratio", "method"]
    assert first.loc["hazard ratio", "text"] == cells(table, "Hazard ratio")[0]
    n = table.numbers
    wanted = n[n["statistic"].str.startswith(("p", "interaction p"))]
    wanted = wanted[wanted["value"].notna() & ~wanted["statistic"].eq("percent")]
    got = found[found["statistic"].str.startswith("p")]
    names = ["value", "text", "method"]
    assert sorted(got[names].itertuples(index=False, name=None)) == sorted(
        wanted[names].itertuples(index=False, name=None)
    )


def test_a_note_on_a_statistic_stands_only_below_a_figure_with_this_statistic():
    times = ["median (ci)", "mean time to 12 (ci)", "follow-up", "cumulative events"]
    about = ("Kaplan-Meier estimates", "Mean time =", "Follow-up:",
             "Cumulative events =")  # fmt: skip

    def starts(notes):
        return [a for a in about if any(n.startswith(a) for n in notes)]

    for split in ({"subgroups": "sex"}, {}):
        table = TWO.table(**split).add_survival(
            time="time", time_unit="months", event={"died": 1}, times=6,
            stats=["events", *times],
        ).add_comparison("hazard ratio (ci)", reference="Placebo")  # fmt: skip
        assert all(a in str(table) for a in about)
        plot = ts.plot.forest(table)
        assert starts(plot.notes) == []
        assert any(n.startswith("Hazard ratio: Cox model") for n in plot.notes)
    medians = TWO.table(subgroups="sex").add_survival(
        time="time", time_unit="months", event={"died": 1}, stats="median (ci)"
    )
    plot = ts.plot.forest(
        medians.add_comparison("hazard ratio (ci)", reference="Placebo")
    )
    assert starts(plot.notes) == ["Kaplan-Meier estimates"]
