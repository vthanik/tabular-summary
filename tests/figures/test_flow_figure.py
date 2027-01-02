"""The flow diagram: its counts, its boxes, and that all of it can be read."""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import polars as pl
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from looking import faults, texts

import tabsummary as ts
from tabsummary import InputError
from tabsummary.plot import flow
from tabsummary.plot._layout import Page
from tabsummary.plot._measure import plain

sys.path.insert(0, str(Path(__file__).parents[1] / "tables"))
from pilot import pilot

DATA = Path(__file__).parents[2] / "docs" / "examples" / "data"
FULL: dict[str, Any] = {
    "by": "arm", "id": "id", "excluded": "out", "received": {"got": "Y"},
    "not_received": "why_not", "lost": {"end": "Lost"}, "stopped": "end",
    "analyzed": {"used": "Y"},
}  # fmt: skip


def study(n: int = 60, groups: int = 2, seed: int = 1) -> pd.DataFrame:
    """Made-up subjects whose stages fit together."""
    rng = np.random.default_rng(seed)
    arms = [f"Group {i + 1}" for i in range(groups)]
    out = pd.DataFrame({"id": np.arange(1, n + 1)})
    inside = rng.random(n) < 0.8
    inside[:groups] = True
    out["arm"] = np.where(inside, rng.choice(arms, n), None)
    out.loc[: groups - 1, "arm"] = arms
    out["out"] = np.where(inside, None, rng.choice(["Declined", "Too ill"], n))
    out["got"] = np.where(inside, rng.choice(["Y", "N"], n, p=[0.9, 0.1]), "N")
    out["why_not"] = np.where(inside & (out["got"] == "N"), "Changed mind", None)
    left = inside & (rng.random(n) < 0.5)
    reasons = rng.choice(["Lost", "Side effect", "Own wish", "Other"], n)
    out["end"] = np.where(left, reasons, None)
    out["used"] = np.where(inside & (rng.random(n) < 0.8), "Y", "N")
    return out


def places(page: Page) -> list[tuple[float, float, float, float]]:
    """The boxes: left, low, right, top."""
    boxes = [b for b in page.boxes if b.part == "boxes"]
    return [(b.x, b.y, b.x + b.w, b.y + b.h) for b in boxes]


def drawn(page: Page) -> list[list[str]]:
    """The lines of each box, by where they stand."""
    out = []
    for x, y, right, top in places(page):
        inside = [
            t for t in page.texts
            if t.part == "data_labels" and x < t.x < right and y < t.y < top
        ]  # fmt: skip
        inside.sort(key=lambda t: -t.y)
        out.append([plain(t.line).replace("\N{NO-BREAK SPACE}", " ") for t in inside])
    return out


def counts(page: Page) -> list[dict[str, int]]:
    """The number of each line of each box, also of a line that is broken in two."""
    found = [re.findall(r"(.*?) \(n = (\d+)\) ?", " ".join(b)) for b in drawn(page)]
    return [{text: int(n) for text, n in lines} for lines in found]


def crossed(page: Page) -> Iterator[str]:
    """Texts out of their box, arrows through a box, and boxes on each other."""
    boxes = places(page)
    for t in page.texts:
        (a, b), (c, d) = t.corners.min(axis=0), t.corners.max(axis=0)
        if t.part == "data_labels" and not any(
            x <= a and y <= b and c <= right and d <= top for x, y, right, top in boxes
        ):
            yield f"{plain(t.line)} is not in a box"
    lines = [(*np.sort(m.x), *np.sort(m.y)) for m in page.marks if m.part == "arrows"]
    near = 0.05
    for x, y, right, top in boxes:
        for a, c, b, d in lines:
            if a < right - near and c > x + near and b < top - near and d > y + near:
                yield f"an arrow goes through the box at {x:.0f}, {y:.0f}"
    for i, (x, y, right, top) in enumerate(boxes):
        for a, b, c, d in boxes[:i]:
            if a < right and x < c and b < top and y < d:
                yield f"two boxes lie on each other at {x:.0f}, {y:.0f}"


# ---- the numbers


def expected(data: pd.DataFrame) -> list[dict[str, int]]:
    """The boxes, counted without the package."""
    inside, away = data[data["arm"].notna()], data[data["arm"].isna()]
    arms = [g for _, g in inside.groupby("arm")]
    out = [
        {"Assessed for eligibility": len(data)},
        {"Excluded": len(away), **away["out"].value_counts().to_dict()},
        {"Randomized": len(inside)},
    ]
    for g in arms:
        no = g[g["got"] == "N"]
        out.append(
            {f"Allocated to {g['arm'].iloc[0]}": len(g),
             "Received it": len(g) - len(no), "Did not receive it": len(no),
             **no["why_not"].value_counts().to_dict()}
        )  # fmt: skip
    for g in arms:
        ended = g[g["end"].notna() & (g["end"] != "Lost")]
        out.append(
            {"Lost to follow-up": int((g["end"] == "Lost").sum()),
             "Stopped treatment": len(ended), **ended["end"].value_counts().to_dict()}
        )  # fmt: skip
    for g in arms:
        used = int((g["used"] == "Y").sum())
        out.append({"Analyzed": used, "Excluded from analysis": len(g) - used})
    return out


@pytest.mark.filterwarnings("ignore:.*never holds")  # nobody was lost
@settings(max_examples=12, deadline=None)
@given(st.integers(1, 9999), st.integers(1, 4), st.integers(8, 200))
def test_every_box_holds_what_pandas_counts(seed: int, groups: int, n: int) -> None:
    data = study(n, groups, seed)
    assert counts(flow(data, **FULL)._layout_of()) == expected(data)


def test_the_counts_add_up_from_stage_to_stage() -> None:
    table = flow(study(300, 3), **FULL).numbers
    rows = table.set_index(["step", "group", "reason"])["subjects"].sort_index()
    assert rows["Assessed for eligibility", "", ""] == (
        rows["Excluded", "", ""] + rows["Randomized", "", ""]
    )
    arms = ["Group 1", "Group 2", "Group 3"]
    assert sum(rows["Allocated", a, ""] for a in arms) == rows["Randomized", "", ""]
    for a in arms:
        n = rows["Allocated", a, ""]
        assert rows["Received it", a, ""] + rows["Did not receive it", a, ""] == n
        assert rows["Analyzed", a, ""] + rows["Excluded from analysis", a, ""] == n
        ended = rows["Stopped treatment", a]
        assert ended[""] == ended.drop("").sum()
    assert table["step"].drop_duplicates().tolist() == [
        "Assessed for eligibility", "Excluded", "Randomized", "Allocated",
        "Received it", "Did not receive it", "Lost to follow-up", "Stopped treatment",
        "Analyzed", "Excluded from analysis",
    ]  # fmt: skip


def test_the_pilot_study() -> None:
    adsl = pilot("adsl")
    plot = flow(
        adsl, by="TRT01P", id="USUBJID", assessed=306, excluded={"Screen failure": 52},
        lost={"DCREASCD": "Lost to Follow-up"},
        stopped={"value": "DCREASCD", "where": {"DISCONFL": "Y"}},
        analyzed={"Efficacy": {"EFFFL": "Y"}, "Safety": {"SAFFL": "Y"}},
    )  # fmt: skip
    # The clinical study report: 58, 25 and 27 completed. Efficacy: 79, 81, 74.
    found = counts(plot._layout_of())
    done = [
        n - box["Lost to follow-up"] - box["Stopped treatment"]
        for n, box in zip((86, 84, 84), found[6:9], strict=True)
    ]
    completed = adsl[adsl["DCREASCD"] == "Completed"].groupby("TRT01PN").size()
    assert done == list(completed) and sum(done) == 110
    assert [box["Efficacy"] for box in found[9:]] == [79, 81, 74]
    assert found[1] == {"Excluded": 52, "Screen failure": 52}


def test_each_count_stands_in_the_box_of_its_group() -> None:
    data = study(80, 3)
    boxes = drawn(flow(data, **FULL)._layout_of())
    inside = data[data["arm"].notna()]
    assert boxes[0] == [f"Assessed for eligibility (n = {len(data)})"]
    assert boxes[1][0] == f"Excluded (n = {len(data) - len(inside)})"
    assert boxes[2] == [f"Randomized (n = {len(inside)})"]
    assert len(boxes) == 3 + 3 * 3
    for i, (arm, own) in enumerate(inside.groupby("arm")):
        assert boxes[3 + i][:2] == [
            f"Allocated to {arm} (n = {len(own)})",
            f"Received it (n = {(own['got'] == 'Y').sum()})",
        ]
        assert boxes[6 + i][0] == (
            f"Lost to follow-up (n = {(own['end'] == 'Lost').sum()})"
        )
        assert boxes[9 + i][0] == f"Analyzed (n = {(own['used'] == 'Y').sum()})"


def test_results_are_the_counts() -> None:
    plot = flow(study(), **FULL)
    assert set(plot.results["statistic"]) == {"n"}
    assert list(plot.results["value"]) == list(plot.numbers["subjects"])


def test_the_text_that_describes_it() -> None:
    plot = flow(
        pd.DataFrame({"arm": ["A", "B", "B"]}), one_row_per_subject=True, by="arm"
    )
    assert plot.alt == "Flow of 3 subjects: 3 randomized (A 1, B 2)"


# ---- each argument


def test_the_shortest_call_and_known_counts() -> None:
    data = study()
    inside = data[data["arm"].notna()]
    short = drawn(flow(inside, one_row_per_subject=True, by="arm")._layout_of())
    assert [b[0].split(" (")[0] for b in short] == [
        "Randomized", "Allocated to Group 1", "Allocated to Group 2",
    ]  # fmt: skip
    n = len(inside)
    known = flow(
        inside,
        one_row_per_subject=True,
        by="arm",
        assessed=n + 21,
        excluded={"Declined": 21},
    )
    assert drawn(known._layout_of())[1] == ["Excluded (n = 21)", "Declined (n = 21)"]


def test_rows_order_and_names() -> None:
    plot = flow(
        study(), by="arm", id="id", where={"arm": ["Group 1", "Group 2"]},
        levels={"arm": {"Drug": "Group 2", "Placebo": "Group 1"}},
    )  # fmt: skip
    boxes = drawn(plot._layout_of())
    assert boxes[1][0].startswith("Allocated to Drug")
    assert boxes[2][0].startswith("Allocated to Placebo")


def test_a_group_of_screen_failures_is_no_group() -> None:
    data = study()
    data["arm"] = data["arm"].fillna("Screen failure")
    page = flow(
        data, one_row_per_subject=True, by="arm", excluded={"arm": "Screen failure"}
    )._layout_of()
    assert len(places(page)) == 5
    assert "Screen failure" not in " ".join(texts(page))


def test_a_missing_reason_is_said() -> None:
    data = study()
    data.loc[data["out"].eq("Declined").idxmax(), "out"] = None
    box = counts(
        flow(data, one_row_per_subject=True, by="arm", excluded="out")._layout_of()
    )[1]
    assert [*box][-1] == "Reason not recorded" and box["Reason not recorded"] == 1
    assert box.pop("Excluded") == sum(box.values())


def test_several_analyses_and_left_out() -> None:
    data = study()
    data = data[data["arm"].notna()]
    two = flow(
        data,
        one_row_per_subject=True,
        by="arm",
        analyzed={"Safety": {"got": "Y"}, "All": {"id": ">0"}},
    )
    lines = drawn(two._layout_of())[-1]
    assert lines[0].startswith("Safety (n") and any(v.startswith("All") for v in lines)
    data = data.assign(why=np.where(data["used"] == "N", "No scan", None))
    one = flow(
        data,
        one_row_per_subject=True,
        by="arm",
        analyzed={"used": "Y"},
        excluded_from_analysis="why",
    )
    assert any("No scan" in v for v in drawn(one._layout_of())[-1])


def test_subject_data_polars_and_another_table() -> None:
    data = study()
    first = flow(data, by="arm", id="id", stopped="end").numbers
    subjects = ts.subject_data(data, id="id", by="arm")
    assert flow(subject_data=subjects, stopped="end").numbers.equals(first)
    other = flow(pl.from_pandas(data), by="arm", id="id", stopped="end").numbers
    assert isinstance(other, pl.DataFrame)
    assert other["subjects"].to_list() == list(first["subjects"])
    ends = data[["id", "end"]].dropna().assign(what="treatment")
    said = {"data": ends, "value": "end", "where": {"what": "treatment"}}
    assert flow(data, by="arm", id="id", stopped=said).numbers.equals(first)


def test_a_subject_in_lost_and_stopped_is_counted_once() -> None:
    data = study()
    data["gone"] = np.where(data["end"].isin(["Lost", "Other"]), "Y", None)
    plot = flow(data, by="arm", id="id", lost={"gone": "Y"}, stopped="end")
    n = int(data["gone"].notna().sum())
    assert f"{n} subjects lost to follow-up are not counted again" in plot.notes[0]
    sums = plot.numbers[plot.numbers["reason"] == ""].groupby("step")["subjects"].sum()
    assert sums["Lost to follow-up"] + sums["Stopped treatment"] == (
        data["end"].notna().sum()
    )


@pytest.mark.parametrize(
    ("options", "says"),
    [
        ({"assessed": 61}, "61 assessed, but"),
        ({"assessed": 12}, "12 assessed, but"),
        ({"assessed": "60"}, "write a number"),
        ({"excluded": {"Declined": 3}}, "already hold"),
        ({"analyzed": {"id": ">0"}}, "is in analyzed=, but in no group"),
        (
            {"analyzed": {"used": "Y"}, "excluded_from_analysis": {"id": ">0"}},
            "was analyzed",
        ),
        ({"received": {"got": "Y"}, "not_received": {"id": ">0"}}, "received the"),
        ({"stopped": {"B": {"id": 3}, "C": {"id": 3}}}, "two reasons"),
        ({"levels": {"arm": ["Group 1"]}}, "'Group 2' are in no group"),
        ({"stopped": "ends"}, "Did you mean 'end'"),
        ({"stopped": 3}, "write a variable, or who it was"),
        ({"stopped": {}}, "is empty"),
        ({"received": "got"}, "write who it was"),
        ({"excluded": {"id": ">0"}}, "but also in excluded="),
        ({"levels": {"end": ["Lost"]}, "stopped": "end"}, "Name all reasons"),
        ({"by": None}, 'by="group"'),
    ],
)
def test_what_does_not_fit_stops_with_help(options: Any, says: str) -> None:
    with pytest.raises(InputError, match=re.escape(says)):
        flow(study(), **{"by": "arm", "id": "id", **options})


# ---- the picture


@pytest.mark.parametrize("groups", [1, 2, 3, 5])
@pytest.mark.parametrize("wide", [3.5, 4.7, 7.2])
@pytest.mark.parametrize("letters", [5, 8, 12])
def test_all_of_it_can_be_read(groups: int, wide: float, letters: float) -> None:
    data = study(90, groups)
    data["end"] = data["end"].replace(
        "Own wish", "Withdrawal by the subject because of personal reasons"
    )
    plot = flow(data, **FULL).font(fontsize=letters).layout(width=wide)
    try:
        page = plot._layout_of()
    except InputError as error:
        assert (wide, letters) == (3.5, 12) or groups * letters / wide > 4.8
        size = re.search(r"\.layout\(width=([\d.]+)\)", str(error))
        assert size
        page = plot.layout(width=float(size[1]))._layout_of()
    assert faults(page) == [] and list(crossed(page)) == []


def test_eight_groups_and_a_name_of_many_letters() -> None:
    data = study(90, 8)
    long = "A very long name of a treatment with vandetanibhydrochloridemonohydrate"
    data["arm"] = data["arm"].replace("Group 1", long)
    plot = flow(data, **FULL)
    with pytest.raises(InputError, match="no room for their words") as e:
        plot._layout_of()
    size = re.search(r"width=([\d.]+)", str(e.value))
    assert size
    page = plot.layout(width=float(size[1]))._layout_of()
    assert faults(page) == [] and list(crossed(page)) == []
    assert len(places(page)) == 3 + 3 * 8
    assert all(right - x > 60 for x, _, right, _ in places(page))
    lines = [line for box in drawn(page) for line in box]
    assert not [v for v in lines if v.endswith(("(n", "="))]


def test_the_names_of_low_stages_are_whole() -> None:
    data = study(60, 3)
    inside = data[data["arm"].notna()]
    lost = {"end": "Lost"}
    for plot in (
        flow(inside, one_row_per_subject=True, by="arm"),
        flow(inside, one_row_per_subject=True, by="arm", stopped=lost),
        flow(inside, one_row_per_subject=True, by="arm", stopped=lost).layout(
            height=3.5
        ),
        flow(
            data,
            one_row_per_subject=True,
            by="arm",
            excluded="out",
            stopped=lost,
            analyzed={"used": "Y"},
        ),
    ):
        page = plot._layout_of()
        assert {"Enrollment", "Allocation"} <= set(texts(page, "panel_labels"))
        assert faults(page) == []


def test_boxes_of_a_row_are_equal_and_arrows_go_down_to_them() -> None:
    page = flow(study(90, 3), **FULL)._layout_of()
    boxes = places(page)
    for i in (3, 6, 9):
        row = boxes[i : i + 3]
        assert len({(round(b[1], 6), round(b[3], 6)) for b in row}) == 1
        assert len({round(b[2] - b[0], 6) for b in row}) == 1
        for x, _, right, top in row:
            assert any(
                m.caps and m.x[1] == pytest.approx((x + right) / 2)
                and m.y[1] == pytest.approx(top) for m in page.marks
            )  # fmt: skip


def test_a_higher_page_has_longer_arrows_and_a_lower_one_a_clear_error() -> None:
    plot = flow(study(), **FULL)
    usual, high = plot._layout_of(), plot.layout(height=8)._layout_of()
    assert high.height == pytest.approx(8 * 72) and faults(high) == []
    for one, two in zip(places(usual), places(high), strict=True):
        assert two[3] - two[1] == pytest.approx(one[3] - one[1])
    with pytest.raises(InputError, match=r"no room below.*\.layout\(height=") as e:
        plot.layout(height=2)._layout_of()
    size = re.search(r"height=([\d.]+)", str(e.value))
    assert size
    assert faults(plot.layout(height=float(size[1]))._layout_of()) == []


def test_the_color_of_a_group_is_for_its_boxes() -> None:
    plot = flow(study(), **FULL)
    colored = plot.group("Group 1", color="#102A5C").group("Group 2", color="pink")
    page = colored._layout_of()
    looks = [b.look["color"] for b in page.boxes if b.part == "boxes"]
    assert looks[3:5] == ["#102A5C", "pink"] and looks[0] == "white"
    letters = {plain(t.line).split(" (")[0]: t.font.color for t in page.texts}
    assert letters["Allocated to Group 1"] == "#FFFFFF"  # white on dark
    assert letters["Allocated to Group 2"] == letters["Randomized"] != "pink"


def test_a_hidden_group_has_no_column() -> None:
    plot = flow(study(90, 3), **FULL).group("Group 2", visible=False)
    page = plot._layout_of()
    assert len(places(page)) == 3 + 3 * 2
    assert not [t for t in texts(page) if "Group 2" in t]
    assert faults(page) == [] and list(crossed(page)) == []


def test_each_part_can_be_changed() -> None:
    plot = flow(study(), **FULL)
    page = (
        plot.boxes(color="#EEEEEE", linewidth=2).arrows(color="gray")
        .data_labels(fontsize=7, color="navy").panel_labels(fontsize=6)
        .stripes(color="lightblue").replace_text({"Randomized": "Randomised"})
        .title("Participants")._layout_of()
    )  # fmt: skip
    looks = {b.part: b.look for b in page.boxes}
    assert (looks["boxes"]["color"], looks["boxes"]["linewidth"]) == ("#EEEEEE", 2)
    assert looks["stripes"]["color"] == "lightblue"
    fonts = {t.part: t.font for t in page.texts}
    assert (fonts["data_labels"].size, fonts["data_labels"].color) == (7, "navy")
    assert fonts["panel_labels"].size == 6
    assert any(t.startswith("Randomised") for t in texts(page))
    assert faults(page) == [] and list(crossed(page)) == []


def test_the_words_of_one_subject() -> None:
    plot = flow(
        pd.DataFrame({"arm": ["A"], "ok": "Y"}),
        one_row_per_subject=True,
        by="arm",
        analyzed={"ok": "Y"},
    )
    said = {"Randomized": "Randomised", "Analyzed": "Analysed", "Analysis": "End"}
    page = plot.replace_text(said)._layout_of()
    assert {"Randomised", "Analysed"} <= {k for box in counts(page) for k in box}
    assert "End" in texts(page, "panel_labels")
    assert plot.alt == "Flow of 1 subject: 1 randomized (A 1)"
    with pytest.raises(InputError, match="Did you mean 'Randomized"):
        plot.replace_text({"Randomised": "x"}).notes  # noqa: B018


def test_the_words_of_all_groups_change_together() -> None:
    plot = flow(study(), **FULL)
    page = plot.replace_text(
        {"Allocated to": "Planned for", "Group 1": "Drug"}
    )._layout_of()
    said = " ".join(line for box in drawn(page) for line in box)
    assert "Planned for Drug (n" in said and "Planned for Group 2 (n" in said
    one = plot.replace_text({"Allocated to": "In", "Allocated to Group 1": "Untreated"})
    said = " ".join(line for box in drawn(one._layout_of()) for line in box)
    assert "Untreated (n" in said and "In Group 2 (n" in said
    with pytest.raises(InputError, match="Did you mean 'Allocated to"):
        plot.replace_text({"Alocated to": "In"}).notes  # noqa: B018


def test_parts_can_be_hidden() -> None:
    plot = flow(study(), **FULL)
    bare = plot.boxes(visible=False).arrows(visible=False).stripes(visible=False)
    page = bare.panel_labels(visible=False)._layout_of()
    assert page.boxes == [] and page.marks == []
    assert {t.part for t in page.texts} == {"data_labels"}
    assert faults(page) == []


def test_a_sheet_has_no_axes() -> None:
    plot = flow(study(), **FULL)
    for say in (
        lambda: plot.x_axis(label="Days"), lambda: plot.add_refline(x=3),
        lambda: plot.add_text("a", x=1, y=1), lambda: plot.add_line(x=[1], y=[2]),
    ):  # fmt: skip
        with pytest.raises(InputError, match="a flow plot has no axes"):
            say()
    assert "x_axis" not in dir(plot) and "add_line" not in dir(plot)


def test_the_names_of_its_parts() -> None:
    names = flow(study(), **FULL).show(names=True)
    assert {"boxes", "arrows", "data_labels", "stripes", "panel_labels"} <= {
        i.key for i in names._items
    }


def test_the_trial_with_three_arms(tmp_path: Path) -> None:
    subjects = pd.read_csv(DATA / "adsl.csv")
    plot = flow(
        subjects, id="USUBJID", by="TRT01P", assessed=306,
        levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
        excluded={"Screening failure": 52}, received={"SAFFL": "Y"},
        stopped="DCSREAS", analyzed={"SAFFL": "Y"},
    )  # fmt: skip
    for wide in (4.7, 7.2):
        page = plot.layout(width=wide)._layout_of()
        assert faults(page) == [] and list(crossed(page)) == []
    boxes = drawn(plot.layout(width=7.2)._layout_of())
    stopped = subjects[subjects["DCSREAS"].notna()].groupby("TRT01P").size()
    assert [b[0] for b in boxes[6:9]] == [
        f"Stopped treatment (n = {stopped[a]})"
        for a in ("Placebo", "Xanomeline Low Dose", "Xanomeline High Dose")
    ]
    for kind in ("png", "svg", "pdf"):
        plot.save(path := tmp_path / f"flow.{kind}")
        assert path.stat().st_size > 1000
