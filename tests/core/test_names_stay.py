"""A text in the table never stands on the numbers of something else."""

import pandas as pd
import pytest
import tabreport as tr

import tabsummary as ts

DATA = pd.DataFrame(
    {
        "id": range(8),
        "arm": ["Placebo"] * 4 + ["Active"] * 4,
        "sex": ["Male", "Female"] * 4,
        "age": range(40, 48),
        "code": [1, 2, 3, 3] * 2,
    }
)
ARMS = {"Placebo": "Active", "Active": "Placebo"}
SEXES = {"Male": "Female", "Female": "Male"}


def table(**words):
    made = ts.table(DATA, id="id", columns="arm", **words)
    return made.add_count("sex").add_summary("age", stats=["mean", "median"])


@pytest.mark.parametrize("step", ["column_headers", "theme"])
def test_treatments_cannot_swap_their_names(step):
    made = table()
    made = (
        made.theme(tr.Theme().replace_text(ARMS))
        if step == "theme"
        else made.column_headers(ARMS)
    )
    with pytest.raises(ts.InputError, match="is the name of another column"):
        str(made)


@pytest.mark.parametrize(
    "names",
    [SEXES, {f"Male > {old}": new for old, new in ARMS.items()}],
)
def test_headers_above_the_treatments_cannot_swap_their_names(names):
    made = ts.table(DATA, id="id", columns=["sex", "arm"]).add_count("code")
    with pytest.raises(ts.InputError, match="is the name of another column"):
        str(made.column_headers(names))


def test_rows_cannot_swap_their_names():
    with pytest.raises(ts.InputError, match="is the name of another row"):
        str(table().replace_text(SEXES))


@pytest.mark.parametrize("turned", [{"sex": SEXES}, {"arm": ARMS}])
def test_levels_cannot_swap_the_values_of_the_data(turned):
    with pytest.raises(ts.InputError, match=r"levels=: .* is a value of (sex|arm)"):
        str(table(levels=turned))


def test_a_level_written_the_wrong_way_round_shows_the_right_way():
    """One of several: the other levels find their values."""
    with pytest.raises(ts.InputError, match=r"'Male' holds 'M', .*\{'M': 'Male'\}"):
        str(table(levels={"sex": {"Male": "M", "Female": "Female"}}))


def test_a_level_may_hold_the_value_with_its_name_and_others():
    text = str(table(levels={"arm": {"Active": ["Active", "Placebo"]}}))
    assert "N=8" in text


def test_numbers_may_be_counted_from_another_start():
    """Periods 0, 1 and 2 as 1, 2 and 3: their order says which one is meant."""
    made = ts.table(DATA, id="id", columns="arm", levels={"code": {"2": 1, "3": 2}})
    assert "2" in str(made.add_count("code"))


@pytest.mark.parametrize("turned", [{"1": 2, "2": 1}, {"1": [2], "2": [1]}])
def test_numbers_cannot_swap_their_names(turned):
    made = ts.table(DATA, id="id", columns="arm", levels={"code": turned})
    with pytest.raises(ts.InputError, match="'1' is a value of code itself"):
        str(made.add_count("code"))


@pytest.mark.parametrize(
    "turned",
    [{"Male ": "Female", "Female ": "Male"}, {"MALE": "Female", "FEMALE": "Male"}],
)
def test_spaces_and_capitals_hide_no_swap(turned):
    with pytest.raises(ts.InputError, match=r"levels=: .* is a value of sex itself"):
        str(table(levels={"sex": turned}))


def test_another_spelling_of_the_value_itself_is_fine():
    made = str(table(levels={"sex": {"MALE": "Male", "FEMALE": "Female"}}))
    assert "MALE" in made and "FEMALE" in made


def test_a_list_without_any_value_of_the_data_is_no_turned_dictionary():
    """It said: write {"['m', 'w']": 'Male'}."""
    wrong = {"Male": ["m", "w"], "Female": "Female"}
    with pytest.raises(ts.InputError) as found:
        str(table(levels={"sex": wrong}))
    assert "holds 'm' and 'w', and sex has neither" in str(found.value)
    assert "[" not in str(found.value).split("sex has")[1]


def test_yes_and_no_are_our_words_and_no_values_of_the_data():
    """A variable "does not smoke" can print as "Smokes"."""
    data = DATA.assign(no=[True, False, False, False] * 2)
    levels = {"no": {"Yes": False, "No": True}}
    made = ts.table(data, id="id", levels=levels).add_count("no", stats="n")
    lines = [line.split() for line in str(made).splitlines()]
    assert ["Yes", "6"] in lines and ["No", "2"] in lines


def test_a_label_of_the_table_cannot_take_the_name_from_the_study():
    study = ts.subject_data(DATA, id="id", by="arm", labels={"age": "Years"})
    with pytest.raises(ts.InputError, match="'age' is the name of another variable"):
        study.table(labels={"sex": "age"})


def test_two_variables_cannot_swap_their_labels():
    for swap in ({"sex": "age", "age": "sex"}, {"sex": "Age ", "age": "Sex"}):
        with pytest.raises(ts.InputError, match=r"labels=: .* is the name of another"):
            str(table(labels=swap))
        study = ts.subject_data(DATA, id="id", by="arm")
        with pytest.raises(ts.InputError, match=r"labels=: .* is the name of another"):
            str(study.listing(columns=["sex", "age"], labels=swap))
    # One label for two variables is usual: the mean of the age and its groups.
    for text in ("Age (years)", "Age"):
        assert str(table(labels={"sex": text, "age": text})).count(text) == 2
    assert "age" in str(table(labels={"age": "age", "sex": "Sex"}))


def test_statistics_cannot_swap_their_names():
    with pytest.raises(ts.InputError, match=r"'Mean' .* 'Median' is the name of"):
        str(table().stat_labels({"mean": "Median", "median": "Mean"}))


def test_two_statistics_of_a_variable_cannot_have_one_name():
    with pytest.raises(ts.InputError, match="'Mean' and 'Median' would both print"):
        str(table().stat_labels({"mean": "Average", "median": "Average"}))


@pytest.mark.parametrize("words", [{"stats_in_columns": True}, {}])
def test_one_name_for_two_statistics_stops_beside_each_other_and_hidden(words):
    made = ts.table(DATA, id="id", columns="arm", **words)
    made = made.add_summary("age", "code", stats=["mean", "median"])
    alike = {"mean": "Average", "median": "Average"}
    with pytest.raises(ts.InputError, match="'Mean' and 'Median' would both print"):
        str(made.stat_labels(alike, visible=None if words else False))


@pytest.mark.parametrize(
    ("stats", "new", "said"),
    [
        (["mean", "sd"], {"mean": "Median"}, "'Mean' .* 'Median' is the name of"),
        (["median"], {"median": "mean"}, "'Median' .* 'mean' is the name of"),
        (["mean (sd)"], {"mean (sd)": "Mean (SE)"}, r"'Mean \(SE\)' is the name of"),
        (["min, max"], {"min, max": "Q1, Q3"}, "'Q1, Q3' is the name of"),
    ],
)
def test_a_statistic_cannot_have_the_name_of_one_that_is_not_there(stats, new, said):
    made = ts.table(DATA, id="id", columns="arm").add_summary("age", stats=stats)
    with pytest.raises(ts.InputError, match=said):
        str(made.stat_labels(new))


@pytest.mark.parametrize(
    ("stats", "new"),
    [
        (["min, max"], {"min, max": "Range"}),
        (["sd"], {"sd": "Standard deviation"}),
        (["mean (sd)"], {"mean (sd)": "Mean (standard deviation)"}),
        (["q1, q3"], {"q1, q3": "P25, P75"}),
        (["geometric mean"], {"geometric mean": "Geo. mean"}),
    ],
)
def test_usual_other_names_of_a_statistic_print(stats, new):
    made = ts.table(DATA, id="id", columns="arm").add_summary("age", stats=stats)
    assert next(iter(new.values())).split()[0] in str(made.stat_labels(new))


def test_two_rows_that_were_alike_before_are_no_error_of_the_new_names():
    made = ts.table(DATA, id="id", columns="arm").add_summary("age", stats="mean")
    made = made.add_summary("age", stats="mean", where={"sex": "Male"})
    assert str(made.stat_labels({"mean": "Average"})).count("Average") == 2


def test_one_name_below_two_variables_is_fine():
    made = ts.table(DATA, id="id", columns="arm").add_summary("age", stats="mean (sd)")
    made = made.add_summary("code", stats="mean").stat_labels(
        {"mean (sd)": "Average", "mean": "Average"}
    )
    assert str(made).count("Average") == 2
