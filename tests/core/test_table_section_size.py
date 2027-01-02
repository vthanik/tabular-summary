"""The N of a section stands behind its name if the columns are no treatments.

"(N=3)" below the heading "0" would read as if three subjects had a value at hour 0.
"""

import re

import pandas as pd
import pytest
from tabreport import markdown

import tabsummary as ts

PEOPLE = pd.DataFrame({"id": [1, 2, 3, 4, 5], "arm": ["A", "A", "A", "B", "B"]})
VALUES = pd.DataFrame(
    {"id": [1, 2, 3, 4, 5] * 2, "hour": [0] * 5 + [1] * 5, "x": range(10)}
)


def table(**words):
    study = ts.subject_data(PEOPLE, id="id", by="arm")
    return study.table(VALUES, **words).add_summary("x", stats=["n", "mean"])


@pytest.mark.parametrize("where", ["row_groups", "subgroups"])
def test_n_behind_the_name(where):
    lines = [
        line.strip()
        for line in repr(table(columns="hour", **{where: "arm"})).splitlines()
    ]
    assert "A (N=3)" in lines
    assert "B (N=2)" in lines


def test_one_column_and_treatments_keep_n_in_the_column():
    both = repr(table(columns=["arm", "hour"]))
    assert "N=3" in both  # above the hours of the treatment
    one = ts.subject_data(PEOPLE, id="id", by="arm").table(
        columns=False, row_groups="arm"
    )
    assert any(
        line.startswith("A ") and line.endswith("(N=3)")
        for line in map(str.rstrip, repr(one.add_summary("id", stats="n")).splitlines())
    )


def test_great_tables_keeps_it():
    pytest.importorskip("great_tables")
    made = table(columns="hour", row_groups="arm").to_gt()
    assert "A (N=3)" in made.as_raw_html()


# ---- how N is printed: ``n_text=`` and ``row_groups(n=)``


def lines(made):
    return [" ".join(line.split()) for line in repr(made).splitlines()]


def by_arm(**words):
    """N of each section below the headings "Hour 0" and "Hour 1"."""
    return table(columns="hour", **words)


@pytest.mark.parametrize("where", ["row_groups", "subgroups"])
@pytest.mark.parametrize(
    ("step", "words", "behind"),
    [
        ("column_headers", {"n_text": "N = {n}\nn (%)"}, "A (N = 3)"),
        ("row_groups", {"n_text": "[{n}]"}, "A [3]"),
        ("row_groups", {"n": False}, "A"),
        ("column_headers", {"n": False}, "A (N=3)"),
    ],
)
def test_n_behind_a_name_takes_the_text(where, step, words, behind):
    made = getattr(by_arm(**{where: "arm"}), step)(**words)
    assert behind in lines(made)
    if behind != "A (N=3)":
        assert "(N=" not in repr(made)


SEXES = PEOPLE.assign(sex=["F", "M", "F", "F", "M"])


def by_sex(**words):
    study = ts.subject_data(SEXES, id="id", by="arm")
    return study.table(**words).add_summary("id", stats="n")


@pytest.mark.parametrize("where", ["row_groups", "subgroups"])
def test_n_in_the_columns_takes_the_text(where):
    made = by_sex(**{where: "sex"})
    assert "F (N=2) (N=1)" in lines(made)
    assert "F (N = 2) (N = 1)" in lines(made.column_headers(n_text="N = {n}"))
    own = made.row_groups(n_text="{n}")
    assert "F 2 1" in lines(own)
    assert "N=3" in repr(own)  # above the columns nothing changes
    assert "F" in lines(made.row_groups(n=False))


def test_n_of_a_part_with_its_own_unit_is_a_number_too():
    made = by_sex(row_groups="sex")
    said = made.__tabreport__()
    assert said["section_cells"]["sex"]["A"][0] == 2
    flat = by_sex(subgroups="sex").__tabreport__()
    assert 2 in flat["row_n"]["A"]
    assert not any("(N=" in str(one) for one in flat["data"]["A"])


def test_a_section_in_a_column_takes_the_text():
    made = by_arm(row_groups="arm", layout="tabular")
    assert "A (N=3)" in repr(made)
    assert "A 3" in repr(made.row_groups(n_text="{n}"))


def test_n_of_each_column_has_a_line_of_its_own_in_the_tabular_layout():
    """It stopped: beside the name there is room for one number.

    By hand from `SEXES`: F has 2 and 1 subjects in A and B.
    """
    made = by_sex(row_groups="sex", layout="tabular")
    made = made.add_summary("id", stats=["n", "mean"])
    assert "F (N=2) (N=1)" in lines(made)
    assert "F 2 1" in lines(made.row_groups(n_text="{n}", bold=True))


def test_without_n_its_line_goes_too():
    made = by_sex(row_groups="sex", layout="tabular").row_groups(n=False)
    assert "F" not in lines(made)
    assert "F id 2 1" in lines(made)
    assert "F" in lines(by_sex(row_groups="sex").row_groups(n=False))


def test_other_steps_still_find_the_rows():
    made = by_sex(subgroups="sex").row_groups(n_text="{n}")
    assert made.explain("F", "A") is not None
    assert "F 9 9" in lines(made.cells(rows="F", columns=["A", "B"], text="9"))
    assert "Women 2 1" in lines(made.replace_text({"F": "Women"}))
    names = by_arm(subgroups="arm").replace_text({"A (N=3)": "Arm A"})
    assert "Arm A" in lines(names)


@pytest.mark.parametrize("where", ["row_groups", "subgroups"])
@pytest.mark.parametrize("make", [by_sex, by_arm])
def test_n_text_can_be_markdown(make, where, tmp_path):
    made = make(**{where: "sex" if make is by_sex else "arm"})
    made = made.row_groups(n_text=markdown("*N* = {n}"))
    made.save(tmp_path / "t.html")
    printed = (tmp_path / "t.html").read_text()
    assert len(re.findall(r"<(?:em|i|span)[^>]*>N</(?:em|i|span)> = 2", printed)) == 1
