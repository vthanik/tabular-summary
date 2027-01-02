"""A page, part or section without records: ``.no_data()``."""

from __future__ import annotations

import io
from typing import Any

import pytest
import tabreport as tr
from table_data import EVENTS, SUBJECTS, labels, only_page, safety

import tabsummary as ts

WORDS = "No subject had an event."
WOMEN = EVENTS[EVENTS["id"].isin([*SUBJECTS.loc[SUBJECTS["sex"] == "F", "id"]])]


def finished(table: Any) -> list[Any]:
    """The printed tables of a file, one for each page."""
    return [made for one in tr.Report(table)._ready() for made in one.pages()]


def said(made: Any) -> list[list[str]]:
    return [[c.plain.strip() for c in row.cells] for row in made.body]


def by_sex(events: Any = WOMEN) -> Any:
    return safety().table(events, pages="sex").add_count("term")


def test_one_empty_page_looks_as_a_table_without_data() -> None:
    """The words stood at the left, in the column of the row labels."""
    women, men = finished(by_sex())
    (row,) = men.body
    assert [(c.plain, c.columns, c.look.align) for c in row.cells] == [
        ("No data", 3, "center")
    ]
    (alone,) = finished(safety().table(EVENTS.iloc[:0]).add_count("term"))
    assert men.body == alone.body
    # its label and its own number of subjects stay
    assert men.header[0].cells[0].plain.startswith("sex: M")
    assert [c.plain for c in men.header[-1].cells][1:] == [
        "Placebo\nN=2\nn (%)", "Drug\nN=2\nn (%)",
    ]  # fmt: skip
    assert len(women.body) > 1


def test_no_data_sets_the_words_of_an_empty_page() -> None:
    women, men = finished(by_sex().no_data(WORDS, valign="middle"))
    assert said(men) == [[WORDS]] and men.body[0].height > 100
    assert women == finished(by_sex())[0]
    bare = finished(by_sex().no_data(column_headers=False))[1]
    assert [row.kind for row in bare.header] == ["section"]


def test_every_empty_page_has_the_words_and_its_label() -> None:
    pages = finished(by_sex(EVENTS.iloc[:0]).no_data(WORDS))
    assert [said(one) for one in pages] == [[[WORDS]]] * 2
    assert [one.header[0].cells[0].plain[:6] for one in pages] == ["sex: F", "sex: M"]


@pytest.mark.parametrize("row_groups", [None, "serious"])
def test_a_block_without_records_has_the_words_below_its_text(row_groups: Any) -> None:
    nobody = safety().table(EVENTS.iloc[:0], row_groups=row_groups)
    age = safety().table().add_summary("age", stats="mean")
    table = ts.concat({"": age, "Events": nobody.add_count("term")})
    assert said(finished(table)[0])[-2:] == [["Events"], ["No data", "", ""]]
    table = table.no_data(WORDS, valign="middle", column_headers=False)
    (made,) = finished(table)
    assert said(made)[-2:] == [["Events"], [WORDS, "", ""]] and len(made.header) == 1
    assert labels(only_page(table))[-1] == "No data"  # of the table, before its look


def test_the_old_way_stops_and_shows_the_new_one() -> None:
    for table in (by_sex(), by_sex(EVENTS.iloc[:0]), by_sex(EVENTS)):
        with pytest.raises(tr.ReportError, match=r'Write \.no_data\("Nobody\."\)'):
            repr(table.replace_text({"No data": "Nobody."}))


def test_steps_that_name_rows_do_not_stop_a_table_without_data() -> None:
    """One program is for many tables."""
    table = by_sex(EVENTS.iloc[:0]).cells(rows="Rash", bold=True)
    assert repr(table.replace_text({"Rash": "Exanthema"})).count("No data") == 2


@pytest.mark.parametrize("kind", ["pdf", "docx", "rtf", "xlsx", "html", "md"])
def test_all_files_take_it(kind: str) -> None:
    out = io.BytesIO()
    by_sex().no_data(WORDS, valign="middle").save(out, format=kind)
    assert out.getvalue()


def test_the_repr_and_the_frame() -> None:
    table = by_sex().no_data(WORDS)
    assert repr(table).count(WORDS) == 1 and "No data" not in repr(table)
    assert WORDS in table._repr_html_()


def test_great_tables_keep_the_words() -> None:
    pytest.importorskip("great_tables")
    with pytest.warns(tr.ReportWarning, match="differ between the pages"):
        assert WORDS in by_sex().no_data(WORDS).to_gt().as_raw_html()
