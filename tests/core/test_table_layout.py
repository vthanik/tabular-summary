"""``layout=``: where the names at the left stand. No number depends on it.

The tables here are written by hand, and their numbers are counted from `PEOPLE` and
`EVENTS`. A missing age is the one of subject 1.
"""

from __future__ import annotations

import re
from dataclasses import replace
from itertools import product
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pandas as pd
import pdfplumber
import pytest
import tabreport as tr
from table_data import stops

import tabsummary as ts
from tabsummary._board import Row
from tabsummary._to_report import _in_columns

PEOPLE = pd.DataFrame(
    {
        "id": [1, 2, 3, 4, 5, 6],
        "arm": ["A", "A", "B", "B", "B", "A"],
        "age": [None, 61, 58, 70, 66, 49],
        "sex": ["F", "M", None, None, "F", "F"],
        "site": ["X", "X", "X", "Y", "Y", "Y"],
    }
)
EVENTS = pd.DataFrame(
    {
        "id": [1, 1, 2, 3, 4],
        "visit": [1, 2, 1, 1, 2],
        "soc": ["Skin", "Skin", "GI", "Skin", "GI"],
        "term": ["Rash", "Itch", "Nausea", "Rash", "Vomiting"],
        "value": [1.0, 2.0, 3.0, 4.0, 5.0],
    }
)


def table(**words: Any) -> Any:
    return ts.table(PEOPLE, id="id", **{"columns": "arm", **words})


def events(**words: Any) -> Any:
    return ts.subject_data(PEOPLE, id="id", by="arm").table(EVENTS, **words)


def lines(made: Any, folder: Path) -> list[list[str]]:
    """The lines of the Markdown file, without that below the headers."""
    file = folder / "table.md"
    made.save(file)
    found = [s for s in file.read_text("utf-8").splitlines() if s.startswith("|")]
    found = [s.replace("&nbsp;", " ").replace("<br/>", "/") for s in found]
    cells = [[c.strip() for c in s.strip("|").split("|")] for s in found]
    return [cells[0], *(row for row in cells[2:] if any(row))]


def grid(made: Any, folder: Path) -> list[list[str]]:
    return lines(made, folder)[1:]


# ---- written by hand


def test_each_variable_and_its_rows_have_a_column(tmp_path: Path) -> None:
    made = table(layout="tabular").add_summary("age", stats=["n", "mean"])
    assert lines(made.add_count("sex"), tmp_path) == [
        ["", "", "A/N=3", "B/N=3"],
        ["age", "n", "2", "3"],
        ["", "Mean", "55.0", "64.7"],
        ["sex, n (%)", "F", "2 (66.7)", "1 (33.3)"],
        ["", "M", "1 (33.3)", "0"],
        ["", "Missing", "0", "2 (66.7)"],
    ]


def test_a_single_statistic_stands_beside_its_variable(tmp_path: Path) -> None:
    made = table(layout="tabular").add_summary("age", stats="mean").add_count("sex")
    assert grid(made, tmp_path)[:2] == [
        ["age", "Mean", "55.0", "64.7"],
        ["sex, n (%)", "F", "2 (66.7)", "1 (33.3)"],
    ]


def test_classes_and_terms_have_a_column_each(tmp_path: Path) -> None:
    """A class has numbers of its own, so no term can stand on its line."""
    made = events(layout="tabular").add_count(rows="Any")
    made = made.add_count("term", inside="soc")
    assert lines(made, tmp_path) == [
        ["soc", "term", "A/N=3/n (%)", "B/N=3/n (%)"],
        ["Any", "", "2 (66.7)", "2 (66.7)"],
        ["GI", "", "1 (33.3)", "1 (33.3)"],
        ["", "Nausea", "1 (33.3)", "0"],
        ["", "Vomiting", "0", "1 (33.3)"],
        ["Skin", "", "1 (33.3)", "1 (33.3)"],
        ["", "Itch", "1 (33.3)", "0"],
        ["", "Rash", "1 (33.3)", "1 (33.3)"],
    ]


def test_row_groups_variables_and_rows(tmp_path: Path) -> None:
    made = events(row_groups="visit", layout="tabular").add_count("soc")
    made = made.add_summary("value", stats=["n", "mean"])
    assert lines(made, tmp_path) == [
        ["visit", "", "", "A/N=3", "B/N=3"],
        ["1", "soc, n (%)", "GI", "1 (33.3)", "0"],
        ["", "", "Skin", "1 (33.3)", "1 (33.3)"],
        ["", "value", "n", "2", "1"],
        ["", "", "Mean", "2.0", "4.0"],
        ["2", "soc, n (%)", "GI", "0", "1 (33.3)"],
        ["", "", "Skin", "1 (33.3)", "0"],
        ["", "value", "n", "1", "1"],
        ["", "", "Mean", "2.0", "5.0"],
    ]


def test_row_groups_of_one_variable_need_two_columns(tmp_path: Path) -> None:
    made = events(row_groups="visit", layout="tabular").add_summary(
        "value", stats=["n", "mean"]
    )
    assert lines(made, tmp_path) == [
        ["visit", "value", "A/N=3", "B/N=3"],
        ["1", "n", "2", "1"],
        ["", "Mean", "2.0", "4.0"],
        ["2", "n", "1", "1"],
        ["", "Mean", "2.0", "5.0"],
    ]


def test_n_of_each_treatment_has_a_line_of_its_own(tmp_path: Path) -> None:
    """Site X has subjects 1 to 3, and Y has 4 to 6: A 2 and 1, B 1 and 2."""
    made = table(row_groups="site", layout="tabular").add_summary("age", stats="n")
    found = lines(made.add_count("sex"), tmp_path)
    assert [[re.sub(r"\(\s+", "(", cell) for cell in row] for row in found] == [
        ["site", "", "", "A/N=3", "B/N=3"],
        ["X", "", "", "(N=2)", "(N=1)"],
        ["", "age", "n", "1", "1"],
        ["", "sex, n (%)", "F", "1 (50.0)", "0"],
        ["", "", "M", "1 (50.0)", "0"],
        ["", "", "Missing", "0", "1 (100)"],
        ["Y", "", "", "(N=1)", "(N=2)"],
        ["", "age", "n", "1", "2"],
        ["", "sex, n (%)", "F", "1 (100)", "1 (50.0)"],
        ["", "", "M", "0", "0"],
        ["", "", "Missing", "0", "1 (50.0)"],
    ]


def test_one_n_for_all_stands_behind_the_name(tmp_path: Path) -> None:
    made = table(columns=False, row_groups="site", layout="tabular")
    rows = grid(made.add_summary("age", stats=["n", "mean"]), tmp_path)
    assert [row[:2] for row in rows] == [
        ["X (N=3)", "n"], ["", "Mean"], ["Y (N=3)", "n"], ["", "Mean"],
    ]  # fmt: skip


def test_the_line_of_n_belongs_to_no_variable(tmp_path: Path) -> None:
    """The name from the group above it would stand on the line of N."""
    made = table(row_groups="site", layout="tabular").add_summary("age", stats="n")
    frame = tr.Report(made.add_count("sex")).row_groups(repeat=True)
    rows = grid(frame, tmp_path)
    assert [row[:2] for row in rows if "(N=" in row[-1]] == [["X", ""], ["Y", ""]]


def test_the_header_of_nested_row_groups_has_the_steps_of_their_names() -> None:
    made = events(row_groups=["visit", "soc"], layout={"soc": "tabular"})
    heads = tr.Report(made.add_count("term"))._ready()[0].pages()[0].header[-1].cells
    assert [one.plain for one in heads][:2] == ["visit\n  soc", "term"]


def test_a_block_keeps_its_name_as_it_is() -> None:
    """A space behind "age" parts two blocks of one name, and only those."""
    made = table(row_groups="site", layout="tabular").add_summary("age")
    made = made.add_count("sex")
    data = made.__tabreport__()["data"]
    names = {str(one) for column in data for one in data[column]}
    assert {"age", "sex, n (%)"} <= names and not {"age ", "sex, n (%) "} & names


def _row(label: str, indent: int = 0, **words: Any) -> Any:
    return Row(label, indent=indent, **words)


def test_a_name_with_numbers_takes_them_to_its_first_row() -> None:
    """Three steps of names, and only the outer one has a number."""
    page: Any = object()
    outer = _row("Sex", cells={"missing": "2"}, numbers={"missing": (0, 1)}, gap=True)
    rows = [outer, _row("Code", 1), _row("F", 2, cells={"A": "3"})]
    found, joined, _ = _in_columns([(page, row) for row in rows], [], ["a", "b"])
    assert joined == [0, 1]
    assert [row.at for _, row in found] == [
        {"a": "Sex", "b": ""}, {"a": "Sex", "b": "Code"}, {"a": "Sex", "b": "Code"},
    ]  # fmt: skip
    # With a number in the same column the outer one needs its own line.
    rows[0] = replace(outer, cells={"A": "5"})
    found, joined, _ = _in_columns([(page, row) for row in rows], [], ["a", "b"])
    assert joined == [0]


def test_only_the_visits_have_a_column(tmp_path: Path) -> None:
    made = events(row_groups="visit", layout={"visit": "tabular"}).add_count("soc")
    made = made.add_summary("value", stats=["n", "mean"])
    assert [row[:2] for row in grid(made, tmp_path)] == [
        ["1", "soc, n (%)"], ["", "GI"], ["", "Skin"], ["", "value"], ["", "n"],
        ["", "Mean"], ["2", "soc, n (%)"], ["", "GI"], ["", "Skin"], ["", "value"],
        ["", "n"], ["", "Mean"],
    ]  # fmt: skip


def test_one_variable_needs_no_column_for_its_name() -> None:
    wide, plain = table(layout="tabular"), table()
    assert str(wide.add_count("sex")) == str(plain.add_count("sex"))
    mean = {"stats": "mean"}
    assert str(wide.add_summary("age", **mean)) == str(plain.add_summary("age", **mean))


# ---- the same numbers


FIRST: dict[str, Any] = {"per_subject": {"value": "lowest"}}
STEPS: dict[str, Any] = {
    "one variable": lambda t: t.add_count("soc"),
    "several": lambda t: t.add_count("soc", "term").add_summary("value", **FIRST),
    "classes": lambda t: t.add_count(rows="Any").add_count("term", inside="soc"),
    "all": lambda t: t.add_summary("value", stats="mean", **FIRST)
    .add_count("term", inside="soc")
    .add_summary("value", **FIRST),
}
PLACES: list[dict[str, Any]] = [
    {}, {"row_groups": "visit"}, {"pages": "visit"}, {"stats_in_columns": True},
    {"total": True}, {"row_groups": "visit", "denominator": "with_record"},
]  # fmt: skip


@pytest.mark.parametrize(("step", "place"), [*product(STEPS, range(len(PLACES)))])
def test_every_number_stays_in_its_row_and_column(
    step: str, place: int, tmp_path: Path
) -> None:
    """Each line of numbers comes again, with all names above it, and no new one."""

    def found(layout: Any) -> list[Any]:
        made = STEPS[step](events(layout=layout, **PLACES[place]))
        told = made.__tabreport__()
        data, count = told["data"], len(told["columns"])
        cells = data[told["columns"]].itertuples(index=False)
        both = zip(cells, told["lines"], strict=True)
        return [(*row, line) for row, line in both if any(row) and count]

    compact, tabular = found("compact"), found("tabular")
    assert compact == tabular
    if "row_groups" in PLACES[place]:
        assert found({"visit": "tabular"}) == compact


# ---- what stands above, and the names in the steps


def test_the_text_over_the_left_side_heads_the_first_column(tmp_path: Path) -> None:
    made = events(layout="tabular").add_count("term", inside="soc")
    assert lines(made, tmp_path)[0][:2] == ["soc", "term"]
    made = made.row_labels(header="Class and term")
    assert lines(made, tmp_path)[0][:2] == ["Class and term", ""]
    made = made.row_labels(header=["Class", "Term"])
    assert lines(made, tmp_path)[0][:2] == ["Class", "Term"]
    made = events(layout="tabular", row_groups="visit").add_count("term", inside="soc")
    made = made.row_labels(header="Class and term")
    assert lines(made, tmp_path)[0][:3] == ["visit", "Class and term", ""]


def test_one_text_heads_all_columns_of_the_names(tmp_path: Path) -> None:
    made = events(layout="tabular").add_count("value", inside=["soc", "term"])
    assert lines(made, tmp_path)[0][:3] == ["soc", "term", "value"]
    one = made.row_labels(header="Name")
    assert lines(one, tmp_path)[0][:3] == ["Name", "", ""]
    each = made.row_labels(header=["Class", "Term", "Grade"])
    assert lines(each, tmp_path)[0][:3] == ["Class", "Term", "Grade"]


def test_two_blocks_of_one_name_stay_two_in_their_order(tmp_path: Path) -> None:
    made = table(labels={"sex": "Code", "site": "Code"}, layout="tabular")
    names = [row[0] for row in grid(made.add_count("sex", "site"), tmp_path)]
    assert names == ["Code", "", "", "Code", ""]
    made = table(layout="tabular").add_summary("age", stats="n").add_count("site")
    rows = grid(made.add_summary("age", stats=["mean", "median"]), tmp_path)
    assert [row[:2] for row in rows] == [
        ["age", "n"], ["site, n (%)", "X"], ["", "Y"], ["age", "Mean"], ["", "Median"],
    ]  # fmt: skip


def test_the_number_of_a_variable_stands_beside_its_first_value(tmp_path: Path) -> None:
    made = table(layout="tabular").add_count("sex", "site").add_missing()
    rows = grid(made.add_comparison("p-value"), tmp_path)
    assert [row[:3] for row in rows] == [
        ["sex", "F", "2"], ["", "M", ""], ["site", "X", "0"], ["", "Y", ""],
    ]  # fmt: skip
    assert [bool(row[-1]) for row in rows] == [True, False, True, False]


def touched(made: Any) -> list[str]:
    """The texts with the colour of the step, row by row."""
    html = re.sub(r"<sup.*?</sup>", "", made._repr_html_())
    found = re.findall(r"<t[dh][^>]*#123456[^>]*>.*?</t[dh]>", html, re.S)
    found = [re.sub("<.*?>", "", one).replace("&nbsp;", " ").strip() for one in found]
    return [one for one in found if one]


def texts(made: Any, folder: Path) -> list[str]:
    """Each text of the table below the headers, in the order of reading."""
    return [cell for line in grid(made, folder) for cell in line if cell]


def people(layout: str) -> Any:
    made = table(layout=layout).add_count("sex")
    made = made.add_summary("age", stats=["n", "mean"])
    return made.add_comparison("p-value").add_missing()


def classes(layout: str) -> Any:
    return events(layout=layout).add_count("term", inside="soc")


NAMES = [
    (people, "sex"), (people, "age"), (people, "F"), (people, "M"), (people, "Mean"),
    (classes, "GI"), (classes, "Skin"), (classes, "Nausea"), (classes, "Rash"),
]  # fmt: skip


@pytest.mark.parametrize(("of", "name"), NAMES)
def test_a_step_for_a_name_means_the_same_cells_in_both_layouts(
    of: Any, name: str, tmp_path: Path
) -> None:
    """A name on the line of its first level is still only the name."""
    compact, tabular = of("compact"), of("tabular")
    look = {"rows": name, "color": "#123456"}
    want = touched(compact.cells(**look))
    assert want and touched(tabular.cells(**look)) == want
    for words in (
        {"visible": False},
        {"text": "new", "columns": "A"},
        {"text": "new", "columns": "Missing"},
    ):
        if of is classes and words.get("columns") == "Missing":
            continue
        step = {"rows": name, **words}
        want = texts(compact.cells(**step), tmp_path)
        found = texts(tabular.cells(**step), tmp_path)
        if of is classes and words == {"visible": False} and name in ("GI", "Skin"):
            want.insert(want.index("Nausea" if name == "GI" else "Itch"), name)
        assert sorted(found) == sorted(want), words


@pytest.mark.parametrize(("of", "name"), NAMES)
def test_the_mark_of_a_footnote_stands_behind_the_name_once(
    of: Any, name: str, tmp_path: Path
) -> None:
    for layout in ("compact", "tabular"):
        made = of(layout).add_footnote("a note", rows=name)
        marked = [x for x in texts(made, tmp_path) if "^" in x]
        assert len(marked) == 1, layout
        assert marked[0].lower().startswith(name.lower()), layout


def test_a_p_value_stays_when_the_first_level_is_hidden() -> None:
    for layout in ("compact", "tabular"):
        whole = people(layout)
        found = re.search(r"^sex.* (0\.\d+|1\.000)", str(whole), re.M)
        assert found
        assert found[1] in str(whole.cells(rows="F", visible=False)), layout
        left = whole.cells(rows=["F", "M"], visible=False)
        assert found[1] in str(left) and "sex" in str(left), layout


def body(made: Any) -> list[Any]:
    """The rows as the files get them, without the empty lines."""
    rows = tr.Report(made)._ready()[0].pages()[0].body
    return [row for row in rows if row.kind == "body"]


def test_the_empty_cell_beside_a_level_is_not_coloured_with_it() -> None:
    made = body(people("tabular").cells(rows="M", background="#123456"))
    row = next(row for row in made if row.cells[1].plain == "M")
    hit = [cell.look.background == "#123456" for cell in row.cells]
    assert hit == [False, *[True] * 5]


def test_a_line_above_a_name_goes_over_the_whole_row() -> None:
    made = body(people("tabular").borders("above", rows="age"))
    lines_above = [[c.look.border_top is not None for c in row.cells] for row in made]
    at = next(i for i, row in enumerate(made) if row.cells[0].plain == "age")
    assert all(lines_above[at]) and not any(lines_above[at + 1])


def test_a_class_is_a_row_group_in_both_layouts() -> None:
    for layout in ("compact", "tabular"):
        made = classes(layout)
        with pytest.raises(ts.InputError, match=r"'Skin' has rows below it"):
            str(made.row_labels("Skin", bold=True))
        assert "Skin" in str(made.row_groups("Skin", bold=True))


def test_only_a_variable_of_row_groups_can_be_hidden_as_a_whole() -> None:
    for layout in ("compact", "tabular"):
        with pytest.raises(ts.InputError, match="for a whole variable of row_groups="):
            str(people(layout).row_groups(visible=False))
        made = events(row_groups="visit", layout=layout).add_count("soc")
        rest = str(made.row_groups(visible=False))
        assert "soc" in rest and not re.search(r"^ ?[12] ", rest, re.M)


def test_the_mark_of_a_row_group_stands_behind_its_name_once(tmp_path: Path) -> None:
    for layout in ("compact", "tabular"):
        made = events(row_groups="visit", layout=layout).add_count("soc")
        found = texts(made.add_footnote("a note", rows="2"), tmp_path)
        marked = [one.strip("*") for one in found if "^" in one]
        assert marked == ["2^a^"], layout


def test_the_second_block_of_a_name_has_no_space_behind_it() -> None:
    made = table(layout="tabular").add_count("sex")
    made = made.add_count("sex", where={"arm": "A"})
    names = [row.cells[0].plain for row in body(made)]
    assert len([one for one in names if one.strip()]) == 2
    assert all(one == one.rstrip() for one in names)


def test_no_empty_line_parts_the_n_of_a_row_group_from_its_rows() -> None:
    made = table(layout="tabular", row_groups="site").add_count("sex")
    found = str(made.add_summary("age", stats=["n", "mean"])).splitlines()
    at = next(i for i, line in enumerate(found) if line.startswith("X "))
    assert "(N=" in found[at] and "sex" in found[at + 1]


def test_an_empty_cell_is_not_missing_because_a_name_stood_there() -> None:
    made = people("tabular")
    assert str(made.cells(columns="A", when="missing", text="NR")) == str(made)


def test_the_name_of_a_variable_is_a_row_group_in_both_layouts() -> None:
    for layout in ("compact", "tabular"):
        made = table(layout=layout).add_count("sex").add_summary("age")
        html = made.row_groups("sex", bold=True, color="#123456")._repr_html_()
        found = re.findall(r"#123456[^>]*>([^<]+)", html)
        assert [one.strip() for one in found] == ["sex, n (%)"], layout
        html = made.row_labels("sex", color="#123456")._repr_html_()
        found = re.findall(r"#123456[^>]*>([^<]+)", html)
        assert [one.strip() for one in found] == ["F", "M", "Missing"], layout


def test_a_variable_without_a_name_keeps_its_rows_apart(tmp_path: Path) -> None:
    made = table(labels={"age": ""}, layout="tabular").add_count("sex")
    rows = grid(made.add_summary("age"), tmp_path)
    assert [row[1] for row in rows[3:]] == ["n", "Mean (SD)", "Median", "Min, Max"]
    assert all(row[0] == "" for row in rows[1:])
    made = table(layout="tabular").add_summary("age", stats="mean")
    rows = grid(made.add_count("site", label=False), tmp_path)
    assert [row[:2] for row in rows] == [
        ["age", "Mean"], ["X, n (%)", ""], ["Y, n (%)", ""],
    ]  # fmt: skip


def test_the_label_of_a_step_without_row_groups_stands_beside_the_visits() -> None:
    visits = pd.DataFrame({"id": [1, 3] * 2, "visit": [1, 1, 2, 2], "k": range(4)})
    study = ts.subject_data(PEOPLE, id="id", by="arm")

    def made(layout: Any) -> Any:
        out = study.table(visits, row_groups="visit", layout=layout)
        out = out.add_count(rows="Came")
        out = out.add_count(rows={"All": {}}, label="Ever", row_groups=[])
        return out.add_count(
            rows={"All": {}}, label="Each one", id="k", row_groups=[]
        )

    bold = re.findall(r"font-weight:bold[^>]*>([^<]+)", made("compact")._repr_html_())
    assert {"1", "2", "Ever", "Each one"} <= set(bold)
    found = str(made({"visit": "tabular"})).splitlines()
    assert any(line.startswith("visit ") for line in found)
    assert any(re.match(r"Ever +All ", line) for line in found)
    at = next(i for i, line in enumerate(found) if line.startswith("Each one"))
    assert found[at].split()[2:] == ["(N=2)", "(N=2)"]
    assert found[at + 1].split()[0] == "All"


# ---- in the files


def test_the_name_comes_again_on_the_next_page_of_a_pdf(tmp_path: Path) -> None:
    many = pd.DataFrame(
        {
            "id": range(200), "town": [f"T{i % 90:02}" for i in range(200)],
            "one": ["x"] * 200,
        }
    )  # fmt: skip
    made = ts.table(many, id="id", layout="tabular").add_count("one", "town")
    made.save(tmp_path / "t.pdf")
    with pdfplumber.open(tmp_path / "t.pdf") as file:
        pages = [page.extract_text() for page in file.pages]
    assert len(pages) > 2
    assert [page.count("town") for page in pages] == [1] * len(pages)


@pytest.mark.parametrize("kind", ["docx", "rtf", "xlsx", "html"])
def test_each_file_has_the_name_once(kind: str, tmp_path: Path) -> None:
    file = tmp_path / f"t.{kind}"
    table(layout="tabular").add_count("sex", "site").save(file)
    if kind in ("docx", "xlsx"):
        with ZipFile(file) as parts:
            said = "".join(
                parts.read(n).decode("utf-8", "ignore") for n in parts.namelist()
            )
    else:
        said = file.read_text("utf-8")
    assert len(re.findall(r"\bsite\b", said)) == 1


def test_the_names_on_every_line_for_a_filter(tmp_path: Path) -> None:
    made = events(row_groups="visit", layout="tabular").add_summary("value")
    rows = grid(made.row_groups(repeat=True), tmp_path)
    assert [row[0] for row in rows] == ["1"] * 4 + ["2"] * 4


# ---- joined tables


def test_joined_tables_have_one_layout(tmp_path: Path) -> None:
    def who(**words: Any) -> Any:
        return ts.subject_data(PEOPLE, id="id", by="arm").table(**words)

    made = ts.concat({
        "Who": who(layout="tabular").add_count("sex", "site"),
        "What": events(layout="tabular").add_count("term", inside="soc"),
    })  # fmt: skip
    rows = lines(made, tmp_path)
    assert rows[0][:3] == ["", "", ""]
    assert [row[:3] for row in rows[1:4]] == [
        ["Who", "sex", "F"], ["", "", "M"], ["", "", "Missing"],
    ]  # fmt: skip
    both = {
        "Who": who(layout="tabular").add_count("sex"),
        "What": events().add_count("term"),
    }
    said = "the block 'Who' has layout=\"tabular\", and the block 'What' has not"
    stops(lambda: ts.concat(both), said)
    one = events(row_groups="visit", layout={"visit": "tabular"}).add_count("soc")
    two = events(row_groups="visit").add_count("term")
    stops(lambda: ts.concat({"One": one, "Two": two}),
          "visit has a column of its own in the block 'One'", "'Two'")  # fmt: skip
    found = lines(ts.concat({"Who": who().add_count("sex"), "One": one}), tmp_path)
    assert found[0][0] == "visit"


# ---- wrong calls


@pytest.mark.parametrize(
    ("words", "said"),
    [
        ({"layout": "tabluar"}, ["layout=", "'compact', 'tabular'", "'tabluar'"]),
        ({"layout": {}}, ["layout=", "empty"]),
        ({"layout": {"vist": "tabular"}, "row_groups": "visit"}, ["'vist'", "'visit'"]),
        ({"layout": {"soc": "tabular"}}, ["has none", 'layout="tabular"']),
        ({"layout": {"visit": "tabular"}, "row_groups": ["visit", "soc"]},
         ["'soc' inside", "{'visit': 'tabular', 'soc': 'tabular'}"]),
        ({"layout": "tabular", "subgroups": "sex"}, ["row_groups='sex'"]),
    ],
)  # fmt: skip
def test_a_wrong_layout_stops(words: dict[str, Any], said: list[str]) -> None:
    stops(lambda: str(events(**words).add_count("term")), *said)


def test_the_report_leaves_the_layout_to_the_table() -> None:
    made = events(row_groups="visit").add_count("term")
    stops(lambda: tr.Report(made, layout="tabular"), "where this table is made")
