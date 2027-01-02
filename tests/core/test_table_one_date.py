"""One date without a sign means the whole day, month, year, hour or minute.

All expected subjects are found by hand in the five values below.
"""

from __future__ import annotations

import datetime as dt
import warnings
from typing import Any

import numpy as np
import pandas as pd
import polars as pl
import pytest

import tabsummary as ts

TIMES = [
    dt.datetime(2024, 1, 5, 8, 30), dt.datetime(2024, 3, 9, 12),
    dt.datetime(2024, 3, 9, 15, 20, 30), dt.datetime(2024, 7, 1, 1),
    dt.datetime(2024, 3, 9),
]  # fmt: skip
MOMENTS = {
    "time": TIMES,
    "text": [one.isoformat() for one in TIMES],
    "text with a space": [str(one) for one in TIMES],
}
DAYS = {
    "date": [one.date() for one in TIMES],
    "date as text": [one.date().isoformat() for one in TIMES],
}
CLOCKS = {
    "clock": [one.time() for one in TIMES],
    "clock as text": [one.time().isoformat() for one in TIMES],
}
FRAMES = pytest.mark.parametrize("frame", [pd.DataFrame, pl.DataFrame])
MARCH_9 = [2, 3, 5]


def frame_of(frame: Any, values: Any) -> Any:
    return frame({"id": range(1, len(values) + 1), "day": values})


def chosen(frame: Any, values: Any, want: Any) -> list[int]:
    """The subjects that ``where=`` keeps, one by one."""
    table = ts.table(frame_of(frame, values), id="id")
    records = table.add_count(rows="Any", where={"day": want}).explain("Any").records
    return sorted(int(one) for one in records["id"])


def n_of(table: Any) -> dict[str, int]:
    """N of each row."""
    rows = pl.DataFrame(table.numbers).filter(pl.col("statistic") == "n").to_dicts()
    return {one["row"]: int(one["count"]) for one in rows}


def classes(frame: Any, values: Any, levels: Any) -> dict[str, int]:
    study = ts.subject_data(frame_of(frame, values), id="id", levels={"day": levels})
    return n_of(study.table().add_count("day"))


PARTS = [
    ("2024-03-09", MARCH_9),
    ("2024-03", MARCH_9),
    ("2024", [1, 2, 3, 4, 5]),
    (2024, [1, 2, 3, 4, 5]),
    (dt.date(2024, 3, 9), MARCH_9),
    (dt.datetime(2024, 3, 9), MARCH_9),
    (pd.Timestamp("2024-03-09"), MARCH_9),
    (np.datetime64("2024-03-09"), MARCH_9),
    (np.datetime64("2024-03-09", "ns"), MARCH_9),
]
HOURS = [
    ("2024-03-09 12", [2]),
    ("2024-03-09T15", [3]),
    ("2024-03-09 15:20", [3]),
    ("2024-03-09 15:20:30", [3]),
    ("2024-03-09 00:00", [5]),
    (dt.datetime(2024, 3, 9, 12), [2]),
    (dt.datetime(2024, 3, 9, 15, 20, 30), [3]),
]


@FRAMES
@pytest.mark.parametrize("values", [*MOMENTS.values(), *DAYS.values()])
@pytest.mark.parametrize(("want", "ids"), PARTS)
def test_a_date_is_the_whole_day_month_or_year(
    frame: Any, values: Any, want: Any, ids: list[int]
) -> None:
    assert chosen(frame, values, want) == ids
    assert chosen(frame, values, [want]) == ids
    assert classes(frame, values, {"Class": want}) == {"Class": len(ids)}
    assert classes(frame, values, {"Class": [want]}) == {"Class": len(ids)}


@FRAMES
@pytest.mark.parametrize("values", MOMENTS.values(), ids=MOMENTS)
@pytest.mark.parametrize(("want", "ids"), HOURS)
def test_a_time_is_the_whole_hour_minute_or_second(
    frame: Any, values: Any, want: Any, ids: list[int]
) -> None:
    assert chosen(frame, values, want) == ids
    assert classes(frame, values, {"Class": want}) == {"Class": len(ids)}


@FRAMES
@pytest.mark.parametrize("values", CLOCKS.values(), ids=CLOCKS)
@pytest.mark.parametrize(
    ("want", "ids"),
    [("12:00", [2]), ("15:20", [3]), ("8:30", [1]), ("15:20:30", [3]),
     (dt.time(8, 30), [1])],
)  # fmt: skip
def test_a_time_of_the_day_is_the_whole_minute(
    frame: Any, values: Any, want: Any, ids: list[int]
) -> None:
    assert chosen(frame, values, want) == ids
    assert classes(frame, values, {"Class": want}) == {"Class": len(ids)}


def test_a_second_is_not_the_minute() -> None:
    assert classes(pd.DataFrame, TIMES, {"Class": "2024-03-09 15:20:00"}) == {
        "Class": 0
    }
    assert classes(pd.DataFrame, CLOCKS["clock"], {"Class": "15:20:00"}) == {"Class": 0}


@FRAMES
@pytest.mark.parametrize("values", MOMENTS.values(), ids=MOMENTS)
def test_everybody_but_this_day(frame: Any, values: Any) -> None:
    assert chosen(frame, values, "!=2024-03-09") == [1, 4]
    assert chosen(frame, values, ["!=2024-03", "!=2024-01-05"]) == [4]
    both = {"That day": "2024-03-09", "Other": "!=2024-03-09"}
    assert classes(frame, values, both) == {"That day": 3, "Other": 2}


@FRAMES
@pytest.mark.parametrize("values", MOMENTS.values(), ids=MOMENTS)
def test_a_list_of_days(frame: Any, values: Any) -> None:
    assert chosen(frame, values, ["2024-03-09", "2024-07-01"]) == [2, 3, 4, 5]
    levels = ["2024-01-05", "2024-03-09", dt.date(2024, 7, 1), "2024-12-24"]
    assert classes(frame, values, levels) == {
        "2024-01-05": 1, "2024-03-09": 3, "2024-07-01": 1, "2024-12-24": 0,
    }  # fmt: skip


@FRAMES
@pytest.mark.parametrize("values", MOMENTS.values(), ids=MOMENTS)
def test_the_day_means_the_same_in_every_place(frame: Any, values: Any) -> None:
    data, day = frame_of(frame, values), "2024-03-09"
    levels = {"day": {"That day": day}}

    beside = ts.table(data, id="id", columns="day", levels=levels)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # two subjects stand in no column
        assert "N=3" in str(beside.add_count(rows="Any"))
        below = ts.table(data, id="id", row_groups="day", levels=levels)
        assert n_of(below.add_count(rows="Any")) == {"That day > Any": 3}
        pages = ts.table(data, id="id", pages="day", levels=levels)
        assert n_of(pages.add_count(rows="Any")) == {"Any": 3}
        figure = ts.plot.bars(data, "day", id="id", levels=levels)
    assert figure.numbers["n"].to_list() == [3]
    rows = ts.table(data, id="id").add_count(rows={"That day": {"day": day}})
    assert n_of(rows) == {"That day": 3}
    study = ts.subject_data(data, id="id", where={"day": day})
    assert study.n == 3


def test_a_condition_on_the_chosen_record_reads_the_day() -> None:
    """The last record of subject 1 is on 9 March, the one of subject 2 is not."""
    data = pd.DataFrame({"id": [1, 1, 2, 2], "day": [TIMES[0], TIMES[1], *TIMES[2:4]]})
    table = ts.table(data, id="id", per_subject={"day": "highest"})
    table = table.add_count(rows={"Last on 9 March": {"day": "2024-03-09"}})
    assert n_of(table) == {"Last on 9 March": 1}


@FRAMES
def test_the_values_of_the_data_stay_what_they_are(frame: Any) -> None:
    """Midnight of 9 March is a value of its own, if the program lists the values."""
    data = frame_of(frame, TIMES)
    data = data.assign(order=range(5)) if frame is pd.DataFrame else (
        data.with_columns(order=pl.Series(range(5)))
    )  # fmt: skip
    table = ts.table(data, id="id", levels={"day": "order"}).add_count("day")
    assert [*n_of(table).values()] == [1, 1, 1, 1, 1]
    pages = ts.plot.bars(data, "id", id="id", pages="day")
    assert len(pages.numbers) == 5


NOON = [dt.datetime(2024, 3, 9), dt.datetime(2024, 3, 9, 12)]


def test_a_group_of_a_day_is_the_value_of_the_data() -> None:
    """Each subject has both treatments, and the event began in the one at noon."""
    data = pd.DataFrame({"id": [1, 1, 2, 2], "day": NOON * 2})
    study = ts.subject_data(data, id="id", by="day", crossover=True)
    events = pd.DataFrame({"id": [1, 2], "day": [NOON[1]] * 2, "term": "Rash"})
    numbers = study.table(events).add_count(rows="Any").numbers
    numbers = numbers[numbers["statistic"] == "n"]
    assert numbers["count"].tolist() == [0, 2]
    assert study.plot.bars(events, "term").numbers["n"].tolist() == [0, 2]


def test_ready_numbers_of_a_part_and_of_a_day_give_no_warning() -> None:
    days = ["2024-03", "2024-03-09"]
    data = pd.DataFrame({"day": days, "row": ["Mean"] * 2, "x": [1.0, 2.0]})
    table = ts.table().add_numbers(data, rows="row", columns="day", stats="{x:.1f}")
    line = next(one for one in str(table).split("\n") if one.startswith("Mean"))
    assert line.split() == ["Mean", "1.0", "2.0"]


def test_the_categories_of_a_page_are_the_values_of_the_data() -> None:
    """``2024`` is a partial date here, and it has a bar of its own."""
    data = pd.DataFrame({"id": [1, 2], "group": ["a", "a"],
                         "day": ["2024", "2024-03-09"]})  # fmt: skip
    study = ts.subject_data(data, id="id")
    numbers = study.plot.bars("day", pages="group").numbers
    assert sorted(numbers["n"].to_list()) == [1, 1]


@pytest.mark.parametrize("values", [TIMES, DAYS["date"], MOMENTS["text"]])
def test_a_month_gives_the_notes_of_its_two_limits(values: Any) -> None:
    def text(march: str) -> str:
        days = {"March": march, "To June": "<=2024-06", "July": ">=2024-07"}
        levels = {"day": {**days, "1 July": "2024-07-01"}}
        table = ts.table(frame_of(pd.DataFrame, values), id="id", levels=levels)
        return str(table.add_count("day"))

    assert text("2024-03") == text(">=2024-03, <=2024-03")


def test_a_day_that_nobody_has_stops_in_where() -> None:
    with pytest.raises(ts.InputError, match="day never holds '2024-12-24'"):
        chosen(pd.DataFrame, TIMES, "2024-12-24")
    data = frame_of(pd.DataFrame, TIMES)
    levels = {"day": ["2024-01-05", "2024-12-24"]}
    study = ts.subject_data(data, id="id", levels=levels)
    table = study.table().add_count(rows="Christmas", where={"day": "2024-12-24"})
    assert n_of(table) == {"Christmas": 0}


@pytest.mark.parametrize("values", [TIMES, DAYS["date"], MOMENTS["text"]])
def test_a_planned_day_has_the_rows_that_it_can_have(values: Any) -> None:
    """Nobody has 24 December. It is after June, and it is not before February."""
    data = frame_of(pd.DataFrame, values)
    levels = {"day": {"9 March": "2024-03-09", "24 December": "2024-12-24"}}
    levels["day"]["December"] = "2024-12"
    table = ts.table(data, id="id", row_groups="day", levels=levels)
    rows = {"From June": ">=2024-06", "In December": "2024-12", "Before": "<2024-02"}
    table = table.add_count(rows={text: {"day": one} for text, one in rows.items()})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        found = n_of(table)
    assert found == {
        f"{day} > {row}": 0
        for day in ("24 December", "December")
        for row in ("From June", "In December")
    }


# ---- which texts are dates


@FRAMES
@pytest.mark.parametrize(
    ("values", "want"),
    [
        (["2024", "2025", "2024"], {"2024": 2, "2025": 1}),
        (["2024-01", "2024", "2024-02"], {"2024-01": 1, "2024": 1, "2024-02": 1}),
        (["1001-01", "1001-02", "1001"], {"1001": 1, "1001-01": 1}),
        (["1001-01-01", "1001-01-02", "1001"], {"1001": 1, "1001-01": 0}),
        (["Week 1", "2024", "Week 2", "2024-03-09"], {"2024": 1, "Week 1": 1}),
        (["12:00", "Noon", "Morning", "12:00:30"], {"12:00": 2}),
        (["12:00", "Noon", "Morning", "Night", "12:00:30"], {"12:00": 1}),
    ],
)
def test_a_text_that_is_no_date_is_exactly_this_text(
    frame: Any, values: list[str], want: dict[str, int]
) -> None:
    """The fifth column: two of four are dates, so "2024" is the year in it."""
    half = "Week 1" in values or ("Noon" in values and len(values) == 4)
    want = {**want, "2024": 2} if "Week 1" in values else want
    with warnings.catch_warnings():
        warnings.simplefilter("ignore" if half else "error")
        assert classes(frame, values, [*want]) == want


def test_a_year_in_a_column_of_dates_as_text_is_the_year() -> None:
    """One whole date makes ``2024`` a partial date, and no name."""
    values = ["2024", "2025-02", "2024-03-09"]
    assert classes(pd.DataFrame, values, ["2024", "2025"]) == {"2024": 2, "2025": 1}


def test_a_partial_date_is_in_no_day_and_the_warning_says_it() -> None:
    values = ["2024-03", "2024-03-09", "2024-03-09T10:00", "2023"]
    with pytest.warns(ts.SummaryWarning, match="'2024-03'.*It is left out") as said:
        assert chosen(pd.DataFrame, values, "2024-03-09") == [2, 3]
    assert len(said) == 1
    with pytest.warns(ts.SummaryWarning, match="'2024-03'.*It stays in"):
        assert chosen(pd.DataFrame, values, "!=2024-03-09") == [1, 4]


def test_the_whole_column_says_if_it_holds_dates() -> None:
    """In group b no date is whole, and in group c there is none. All are 2024."""
    data = pd.DataFrame({
        "id": range(1, 7), "group": list("aabbcc"),
        "day": ["2024-03-09", "2023-01-01", "2024-05", "2024", "UNK", "UNK"],
    })  # fmt: skip
    for group, want in {"b": 2, "c": 0}.items():
        study = ts.subject_data(data, id="id", where={"group": group})
        table = study.table(levels={"day": {"In 2024": "2024", "May on": ">=2024-05"}})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            found = n_of(table.add_count("day"))
        assert found["In 2024"] == want
        assert found["May on"] == want // 2
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pages = ts.plot.bars(
            data, "day", id="id", pages="group", levels={"day": {"In 2024": "2024"}}
        )
        of_a_study = ts.subject_data(data, id="id").plot.bars(
            "day", pages="group", levels={"day": {"In 2024": "2024"}}
        )
        of_others = ts.plot.bars(
            data[["id"]].assign(term="Rash"), "term", id="id", subject_data=data,
            by="day",
            pages="group", levels={"day": {"In 2024": "2024"}},
        )  # fmt: skip
    assert pages.numbers["n"].to_list() == [1, 2, 0]
    assert of_a_study.numbers["n"].to_list() == [1, 2, 0]
    assert of_others.numbers["n"].to_list() == [1, 2]


def test_a_date_without_its_month_is_in_no_day() -> None:
    values = ["2024---09", "2024-03-09", "2023---09", "2024-07-01"]
    with pytest.warns(ts.SummaryWarning, match="1 value of day .*'2024---09'"):
        assert chosen(pd.DataFrame, values, "2024-03-09") == [2]
    assert chosen(pd.DataFrame, values, "2024") == [1, 2, 4]
    values = ["2024-03-09", "2024-12-30/2025-01-02", "2024-05-01/2024-05-03"]
    with pytest.warns(ts.SummaryWarning, match="1 value of day .*2025-01-02"):
        assert chosen(pd.DataFrame, values, "2024") == [1, 3]


def test_a_time_zone_is_no_second() -> None:
    """08:30Z can be after 08:30:30 or before it."""
    values = ["2024-03-09T08:30Z", "2024-03-09T08:31:00Z"]
    with pytest.warns(ts.SummaryWarning, match="1 value of day .*08:30Z"):
        assert chosen(pd.DataFrame, values, ">=2024-03-09 08:30:30") == [2]


def test_a_text_with_a_sign_beside_dates_hides_no_rule() -> None:
    values = ["<2024-01-01", "2024-03-09", "2024-05-01"]
    levels = {"Early": "<2024-01-01", "Later": ">=2024-01-01"}
    with pytest.warns(ts.SummaryWarning, match="no valid date"):
        assert classes(pd.DataFrame, values, levels) == {"Early": 1, "Later": 2}


def test_other_texts_are_not_this_day() -> None:
    values = ["2024-03-09T10:00", "2024-04-01", "Ongoing"]
    assert chosen(pd.DataFrame, values, "!=2024-03-09") == [2, 3]
    assert chosen(pd.DataFrame, values, "Ongoing") == [3]


# ---- what stops

NO_RULE = [
    ">=01/02/2024", ">=31JAN2024", ">=2024-1-5", ">=January", "<2O24-03-09",
    ">=2024-03-09 and <2024-07", "≥2024-03-09", "=2024-03-09",
]  # fmt: skip


@FRAMES
@pytest.mark.parametrize("values", [*MOMENTS.values(), *DAYS.values()])
@pytest.mark.parametrize("rule", NO_RULE)
def test_a_limit_that_is_no_date_stops(frame: Any, values: Any, rule: str) -> None:
    with pytest.raises(ts.InputError, match=r"levels=: .* is no rule for day") as said:
        classes(frame, values, {"x": rule})
    for shown in str(said.value).split("'")[3::2]:
        classes(frame, values, {"x": shown})
    with pytest.raises(ts.InputError, match=r"where=: .* is no rule for day"):
        chosen(frame, values, rule)


@pytest.mark.parametrize("values", CLOCKS.values(), ids=CLOCKS)
@pytest.mark.parametrize("rule", [">=noon", ">=8", "<8.30", ">=8:30 am"])
def test_a_limit_that_is_no_time_stops(values: Any, rule: str) -> None:
    with pytest.raises(ts.InputError, match="is no rule for day") as said:
        classes(pd.DataFrame, values, {"x": rule})
    shown = str(said.value).split("'")[3::2]
    assert len(shown) == 2
    for one in shown:
        classes(pd.DataFrame, values, {"x": one})


@pytest.mark.parametrize("values", [*MOMENTS.values(), *DAYS.values()])
@pytest.mark.parametrize("want", ["01/02/2024", "31JAN2024", "2024-1-5", "2024-02-30"])
def test_a_date_in_another_form_stops(values: Any, want: str) -> None:
    for call in (lambda: classes(pd.DataFrame, values, {"x": want}),
                 lambda: chosen(pd.DataFrame, values, want)):  # fmt: skip
        say = f"day holds dates, and {want!r} is none.*'2024-01-31'"
        with pytest.raises(ts.InputError, match=say):
            call()


@pytest.mark.parametrize(
    ("values", "want", "say"),
    [
        (TIMES, "12:00", "day holds dates, and '12:00' is a time"),
        (MOMENTS["text"], dt.time(12), "day holds dates, and '12:00:00' is a time"),
        (CLOCKS["clock"], "2024-03-09", "day holds times, and '2024-03-09' is a date"),
        (TIMES, 9, "day holds dates, and 9 is none"),
        (TIMES, "March", "day holds dates, and 'March' is none"),
        (CLOCKS["clock"], "noon", "day holds times, and 'noon' is none"),
    ],
)
def test_what_no_date_can_be_stops(values: Any, want: Any, say: str) -> None:
    for call in (lambda: classes(pd.DataFrame, values, {"x": want}),
                 lambda: chosen(pd.DataFrame, values, want)):  # fmt: skip
        with pytest.raises(ts.InputError, match=say):
            call()


def test_a_text_beside_dates_can_be_planned() -> None:
    assert classes(pd.DataFrame, MOMENTS["text"], {"Open": "Ongoing"}) == {"Open": 0}


# ---- large data


def test_each_value_is_read_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """Four classes, and the table and its text both need them."""
    from tabsummary import _data, _date_columns, _date_texts

    read: list[str] = []
    form_of = _date_texts.form_of

    def counted(text: str) -> Any:
        read.append(text)
        return form_of(text)

    for module in (_data, _date_columns, _date_texts):
        monkeypatch.setattr(module, "form_of", counted)
    values = [
        (TIMES[0] + dt.timedelta(minutes=i)).isoformat() for i in range(100)
    ]  # fmt: skip
    levels = {
        "A": "<2024-01-05 09:00", "B": "2024-01-05 09", "C": ">=2024-01-05 10:00",
        "D": ">=2024-01-06",
    }  # fmt: skip
    found = classes(pl.DataFrame, values, levels)
    assert found == {"A": 30, "B": 60, "C": 10, "D": 0}
    assert sorted(one for one in read if one in {*values}) == sorted(values)


def test_the_classes_are_worked_out_once(monkeypatch: pytest.MonkeyPatch) -> None:
    from tabsummary import _groups

    read: list[str] = []
    of_data = _groups._read_levels

    def counted(data: Any, name: str, levels: Any) -> Any:
        read.append(name)
        return of_data(data, name, levels)

    monkeypatch.setattr(_groups, "_read_levels", counted)
    levels = {"day": {"March": "2024-03", "Later": ">=2024-04"}}
    study = ts.subject_data(frame_of(pd.DataFrame, TIMES), id="id", levels=levels)
    str(study.table().add_count("day"))
    assert read.count("day") == 1


def test_a_list_with_times_of_the_data_counts_each_moment_once() -> None:
    """Midnight beside 08:30 of the same day is a moment, or 08:30 counts twice."""
    times = ["2024-03-09 00:00"] * 2 + ["2024-03-09 08:30"] * 3 + ["2024-03-10 00:00"]
    data = pd.to_datetime(times).to_series(index=range(6))
    midnight, morning, next_day = data.unique()
    both = {"Midnight": midnight, "Morning": morning}
    assert classes(pd.DataFrame, data, both) == {"Midnight": 2, "Morning": 3}
    days = {"First": midnight, "Next": next_day}  # only days: each is the whole day
    assert classes(pd.DataFrame, data, days) == {"First": 5, "Next": 1}
    frame = pd.DataFrame({"id": range(6), "t": data})
    table = ts.table(frame, id="id", levels={"t": [*data.unique()]}).add_count("t")
    assert "2 (33.3)" in str(table) and "5 (83.3)" not in str(table)
