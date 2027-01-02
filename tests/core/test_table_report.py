"""A table and what `tabreport` prints of it: the same cells, N, headings and notes."""

import pandas as pd
import pytest
import tabreport as tr

import tabsummary as ts

SUBJECTS = pd.DataFrame(
    {
        "id": [1, 2, 3, 4, 5, 6, 7, 8],
        "arm": ["A", "A", "A", "A", "B", "B", "B", "B"],
        "sex": ["F", "M", "F", "M", "F", "F", "M", "M"],
        "age": [61, 70, 58, 44, 55, 66, 71, 39],
    }
)
EVENTS = pd.DataFrame(
    {
        "id": [1, 1, 2, 4, 5, 6, 6],
        "visit": ["Week 4", "Week 8", "Week 4", "Week 4", "Week 4", "Week 8", "Week 4"],
        "cls": ["Skin", "Skin", "Heart", "Skin", "Skin", "Heart", "Skin"],
        "term": ["Rash", "Itch", "Pain", "Rash", "Itch", "Pain", "Rash"],
        "grade": [1, 2, 3, 1, 2, 3, 3],
    }
)


@pytest.fixture
def study():
    return ts.subject_data(SUBJECTS, id="id", by="arm")


def bare(text):
    """Without the spaces that line numbers up."""
    return "".join(str(text).split())


def pages(table):
    return [page for one in tr.Report(table)._ready() for page in one.pages()]


def body(page):
    rows = [[bare(cell.plain) for cell in row.cells] for row in page.body]
    return [[cell for cell in row if cell] for row in rows if any(row)]


def headings(page):
    rows = [row for row in page.header if row.kind != "section"]
    return [[cell.plain for cell in row.cells if cell.plain] for row in rows]


def notes(page):
    return ["".join(part.text for part in note.text) for note in page.notes]


def cell(page, row, column):
    """The cell of a printed row, by the text of the row."""
    found = [r for r in page.body if bare(r.cells[0].plain) == bare(row)]
    assert len(found) == 1, row
    return found[0].cells[column]


TABLES = {
    "summary and count": lambda s: s.table().add_summary("age").add_count("sex"),
    "class and term": lambda s: s.table(EVENTS).add_count("term", inside="cls"),
    "pages": lambda s: s.table(EVENTS, pages="sex").add_count("term", inside="cls"),
    "row_groups": lambda s: s.table(EVENTS, row_groups=["visit", "cls"]).add_count(
        "term"
    ),
    "sections with their own N": lambda s: s.table(EVENTS, row_groups="sex").add_count(
        "term"
    ),
    "a section of one row": lambda s: s.table(
        SUBJECTS, row_groups="sex", columns="arm", stats_in_columns=True
    ).add_summary("age", stats=["n", "mean"]),
    "one row for each visit": lambda s: s.table(
        EVENTS, row_groups=["cls", "visit"], columns="arm", stats_in_columns=True
    ).add_summary("grade", stats=["n", "mean"]),
    "subgroups": lambda s: s.table(subgroups=["sex"]).add_summary("age"),
    "blocks": lambda s: ts.concat(
        {
            "Baseline": s.table().add_summary("age"),
            "Safety": s.table(EVENTS, row_groups="visit").add_count("term"),
        }
    ),
    "a block with one row for each section": lambda s: ts.concat(
        {
            "Women and men": s.table(row_groups="sex").add_summary("age", stats="mean"),
            "Safety": s.table(EVENTS).add_count(rows="Any event"),
        }
    ),
    "columns below each other": lambda s: s.table(
        EVENTS, columns=["arm", "grade"], per_subject={"grade": "highest"}
    ).add_count("cls"),
    "a total": lambda s: s.table(total="All").add_summary("age"),
    "treatment on the pages": lambda s: s.table(pages="arm", total="All").add_count(
        "sex"
    ),
}


@pytest.mark.parametrize("name", TABLES)
def test_the_report_prints_the_cells_of_the_table(study, name):
    table = TABLES[name](study)
    want = [[bare(x) for x in (label, *cells) if x] for page in table.pages
            for label, cells in page.rows]  # fmt: skip
    seen = [row for page in pages(table) for row in body(page)]
    assert seen == [row for row in want if row]
    assert len(seen) >= 2


def test_n_stands_below_the_treatment_and_changes_with_the_page(study):
    table = study.table(EVENTS, pages="sex", columns=["arm", "grade"],
                        per_subject={"grade": "highest"}).add_count("cls")  # fmt: skip
    first, second = pages(table)
    assert headings(first)[0] == ["A\nN=2", "B\nN=2"]
    assert headings(first)[1][1:] == ["1\nn (%)", "2\nn (%)", "3\nn (%)"] * 2
    assert headings(second)[0] == ["A\nN=2", "B\nN=2"]
    some = SUBJECTS[SUBJECTS["id"] != 1]
    table = ts.subject_data(some, id="id", by="arm").table(pages="sex").add_count("arm")
    assert [headings(page)[0][-2:] for page in pages(table)] == [
        ["A\nN=1\nn (%)", "B\nN=2\nn (%)"],
        ["A\nN=2\nn (%)", "B\nN=2\nn (%)"],
    ]


def test_steps_find_rows_by_the_columns_of_the_data(study):
    table = study.table(EVENTS, row_groups="visit").add_count("term", inside="cls")
    table = table.cells(rows={"cls": "Heart"}, bold=True)
    bold = {bare(r.cells[0].plain): r.cells[1].look.bold for r in pages(table)[0].body
            if len(r.cells) > 1}  # fmt: skip
    assert bold["Heart"] and bold["Pain"] and not bold["Skin"] and not bold["Rash"]


def test_steps_find_columns_by_their_headings(study):
    table = study.table(EVENTS, columns=["arm", "grade"],
                        per_subject={"grade": "highest"}).add_count("cls")  # fmt: skip
    looks = [
        table.cells(columns="B", bold=True),
        table.cells(columns="B > 3", bold=True),
    ]
    want = [[False] * 3 + [True] * 3, [False] * 5 + [True]]
    for one, bold in zip(looks, want, strict=True):
        assert [bool(c.look.bold) for c in pages(one)[0].body[0].cells[1:]] == bold


def test_a_condition_reads_the_number_and_not_the_text(study):
    table = study.table(EVENTS).add_count("term")
    table = table.cells(when={"percent": ">=50"}, bold=True)
    page = pages(table)[0]
    # Rash: 2 of 4 in A, and 1 of 4 in B.
    assert cell(page, "Rash", 1).look.bold
    assert not cell(page, "Rash", 2).look.bold


def test_blank_lines_after_each_visit(study):
    table = study.table(EVENTS, row_groups="visit").add_count("term")
    empty = [not any(c.plain for c in row.cells) for row in pages(table)[0].body]
    assert sum(empty) == 1
    none = table.blank_lines(visible=False)
    assert all(any(c.plain for c in row.cells) for row in pages(none)[0].body)


def test_the_value_of_the_page_in_the_title_and_in_the_label(study):
    table = study.table(EVENTS, pages="sex", labels={"sex": "Sex"}).add_count("term")
    label = [r.cells[0].plain for r in pages(table)[1].header if r.kind == "section"]
    assert label == ["Sex: M"]
    titled = pages(table.title("Events, {sex}"))[1]
    assert not [row for row in titled.header if row.kind == "section"]
    assert "".join(part.text for part in titled.titles[0].text) == "Events, M"
    with pytest.raises(ts.InputError, match=r"\{age\}.*sex"):
        table.title("Events, {age}")


def test_notes_of_all_pages_stand_once_and_short_forms_last():
    stage = ["I", "II"] * 4
    data = SUBJECTS.assign(age=[61, None, 58, None, 55, 66, 71, 39], stage=stage)
    study = ts.subject_data(data, id="id", by="arm")
    table = study.table(pages="sex").add_count("stage", denominator="with_value")
    table = table.add_summary("age", stats="mean")
    assert [len(page.notes) for page in table.pages] == [1, 2]
    table = table.add_footnote("Safety population.", {"AE": "adverse event"})
    gone = table.pages[0].notes[0]
    want = ["Safety population.", "Abbreviations: AE, adverse event; NE, not estimable"]
    for page in pages(table):
        assert [note.removesuffix(".") for note in notes(page)] == [
            gone.removesuffix("."), want[0].removesuffix("."), want[1],
        ]  # fmt: skip


def test_the_notes_of_the_table_come_first(study):
    table = study.table(EVENTS, pages="sex").add_count("term")
    own = table.pages[0].notes
    assert len(own) == 1 and own == table.pages[1].notes
    both = pages(table.add_footnote("Safety population."))
    assert [notes(page) for page in both] == [[*own, "Safety population."]] * 2


def test_rows_stand_below_their_heading(study):
    table = study.table(EVENTS, row_groups="visit").add_count("term", inside="cls")
    lines = repr(table).splitlines()
    at = {line.strip().split("  ")[0]: len(line) - len(line.lstrip()) for line in lines}
    assert (at["Week 4"], at["Skin"], at["Rash"]) == (0, 2, 4)


def test_n_of_a_subgroup_is_centered(study):
    table = study.table(subgroups=["sex"]).add_summary("age", stats="mean")
    page = pages(table)[0]
    assert [c.look.align for c in cell(page, "F", slice(None))] == [
        "left", "center", "center",
    ]  # fmt: skip


def test_a_step_of_the_look_calculates_nothing_again(study, monkeypatch):
    table = study.table().add_summary("age")
    assert len(table.pages) == 1
    monkeypatch.setattr("tabsummary._table.Arranged", None)
    assert pages(table.title("Age").cells(columns="A", bold=True))


def test_all_files_hold_the_table(study, tmp_path):
    table = (
        study.table(EVENTS, pages="sex").add_count("term", inside="cls").title("{sex}")
    )
    ends = ["docx", "html", "pdf", "rtf", "xlsx"]
    names = [f"{{sex}}.{end}" for end in ends]
    table.save(*[str(tmp_path / name) for name in names])
    want = [f"{sex}.{end}" for sex in "FM" for end in ends]
    assert sorted(file.name for file in tmp_path.iterdir()) == want


def test_no_records_and_no_rows(study):
    none = EVENTS[EVENTS["id"] > 100]
    table = study.table(none).add_count("term")
    assert body(pages(table)[0]) == [["Nodata"]]


@pytest.mark.parametrize("name", ["label", "indent", "kind", "A", "part"])
def test_a_column_of_the_data_can_have_any_name(name):
    data = SUBJECTS.rename(columns={"sex": name, "arm": "row"})
    study = ts.subject_data(data, id="id", by="row")
    table = study.table(pages=name).add_summary("age", stats="mean")
    assert [headings(page)[0] for page in pages(table)] == [
        ["A\nN=2\nMean", "B\nN=2\nMean"]
    ] * 2


def test_the_column_with_the_100_percent_holds_no_percentages():
    data = pd.DataFrame({"id": [1, 2, 3], "before": [0, 0, 1], "after": [0, 1, 1]})
    study = ts.subject_data(SUBJECTS, id="id", by="arm")
    table = study.table(data, pages="arm", columns="after", denominator_by="before")
    page = pages(table.add_count("before").add_denominator())[0]
    assert headings(page)[-1][1:] == ["N", "0\nn (%)", "1\nn (%)"]
    assert body(page)[0] == ["0", "2", "1(50.0)", "1(50.0)"]
