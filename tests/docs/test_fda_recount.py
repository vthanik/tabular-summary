"""Cells of the tables in the layout of the FDA guide, counted again with pandas.

The prints in ``printed/fda/`` come from the programs, so a mistake in a program is in
its print too. Nothing here uses tabsummary. Not every table is here. The others, and
most figures, were counted again once by hand.
"""

from __future__ import annotations

import math
import re
from statistics import NormalDist

import pandas as pd
from test_printed import EXAMPLES, PRINTED

DRUG, LOW, PLACEBO = "Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"
ADSL = pd.read_csv(EXAMPLES / "data/adsl.csv")
ADSL = ADSL[ADSL["SAFFL"] == "Y"]
OF = ADSL[["USUBJID", "TRT01A", "TRTDURD"]]
N = ADSL["TRT01A"].value_counts()
ADAE = pd.read_csv(EXAMPLES / "data/adae.csv").merge(OF)
ADAE = ADAE[ADAE["TRTEMFL"] == "Y"]


def printed(name: str) -> str:
    text = (PRINTED / f"fda/{name}.txt").read_text("utf-8")
    return "\n".join(re.sub(r"\s+", " ", line).strip() for line in text.splitlines())


def lab(name: str) -> pd.DataFrame:
    data = pd.read_csv(EXAMPLES / f"data/{name}.csv").merge(OF)
    return data[data["AVAL"].notna()]


def subjects(data: pd.DataFrame, *arms: str) -> list[int]:
    return [data.loc[data["TRT01A"] == arm, "USUBJID"].nunique() for arm in arms]


def n_pct(n: int, of: int) -> str:
    return f"{n} ({100 * n / of:.1f})"


def difference(a: int, m: int, b: int, n: int) -> str:
    """The interval of Newcombe, from two Wilson intervals."""
    z = NormalDist().inv_cdf(0.975)

    def wilson(x: int, of: int) -> tuple[float, float]:
        p, wide = x / of, 1 + z * z / of
        half = z * math.sqrt(p * (1 - p) / of + z * z / (4 * of * of)) / wide
        return (p + z * z / (2 * of)) / wide - half, (
            p + z * z / (2 * of)
        ) / wide + half

    (p, q), (l1, u1), (l2, u2) = (a / m, b / n), wilson(a, m), wilson(b, n)
    low = p - q - math.hypot(p - l1, u2 - q)
    high = p - q + math.hypot(u1 - p, q - l2)
    return f"{100 * (p - q):.1f} ({100 * low:.1f}, {100 * high:.1f})"


def compared(data: pd.DataFrame) -> str:
    a, b = subjects(data, DRUG, PLACEBO)
    m, n = N[DRUG], N[PLACEBO]
    return f"{n_pct(a, m)} {n_pct(b, n)} {difference(a, m, b, n)}"


def test_table_2() -> None:
    two = ADSL[ADSL["TRT01A"].isin([DRUG, PLACEBO])]
    groups = [two[two["TRT01A"] == DRUG], two[two["TRT01A"] == PLACEBO], two]
    ages = [f"{g['AGE'].mean():.1f} ({g['AGE'].std():.2f})" for g in groups]
    assert f"Mean (SD) {' '.join(ages)}" in printed("demographics")


def test_table_6() -> None:
    weeks = ADSL.assign(WEEKS=ADSL["TRTDURD"] / 7).groupby("TRT01A")["WEEKS"]
    text, arms = printed("exposure-patient-years"), [DRUG, LOW, PLACEBO]
    assert "\nn " + " ".join(str(weeks.count()[arm]) for arm in arms) + "\n" in text
    means = [f"{weeks.mean()[arm]:.1f} ({weeks.std()[arm]:.1f})" for arm in arms]
    assert f"Mean (SD) {' '.join(means)}" in text


def test_table_14() -> None:
    text = printed("adverse-events-risk-difference")
    assert f"Any adverse event {compared(ADAE)}" in text
    for term in ("Application site pruritus", "Diarrhoea"):
        assert f"\n{term} {compared(ADAE[ADAE['AEDECOD'] == term])}\n" in text


def test_table_16() -> None:
    """The time at risk ends with the first event."""
    cells = []
    for arm in (DRUG, PLACEBO):
        days = OF[(OF["TRT01A"] == arm) & OF["TRTDURD"].notna()].set_index("USUBJID")
        events = ADAE[
            (ADAE["AEDECOD"] == "Dizziness") & ADAE["USUBJID"].isin(days.index)
        ]
        first = events.groupby("USUBJID")["ASTDY"].min()
        at_risk = pd.concat([days["TRTDURD"], first], axis=1).min(axis=1)
        years = at_risk.sum() / 365.25
        cells.append(f"{len(first)} ({100 * len(first) / years:.1f})")
    assert f"\nDizziness {' '.join(cells)} " in printed(
        "adverse-events-rate-difference"
    )


def test_tables_21_and_46() -> None:
    """Two rows that count the subjects of the rows beside them once."""
    liver = lab("adlbhy")
    liver = liver[liver["AVISITN"] > 1] if "AVISITN" in liver else liver
    times = {"BILI": 2, "ALT": 3, "AST": 3}
    own = liver[liver["PARAMCD"].isin(times)]
    beyond = own[own["AVAL"] > own["PARAMCD"].map(times) * own["ANRHI"]]
    cells = [
        f"{x}/{n} ({100 * x / n:.1f})"
        for x, n in zip(
            subjects(beyond, DRUG, PLACEBO), subjects(own, DRUG, PLACEBO), strict=True
        )
    ]
    for start, name in (
        ("Total", "liver-quadrants"),
        ("Subjects with ≥1 criterion", "lab-liver"),
    ):
        assert f"\n{start} {' '.join(cells)}" in printed(name)


def test_table_51() -> None:
    women = ADSL[ADSL["SEX"] == "F"]
    of = subjects(women, DRUG, PLACEBO)
    with_event = subjects(women[women["USUBJID"].isin(ADAE["USUBJID"])], DRUG, PLACEBO)
    cells = [
        f"{x}/{n} ({100 * x / n:.1f})" for x, n in zip(with_event, of, strict=True)
    ]
    assert f"\nFemale {' '.join(cells)}\n" in printed("adverse-events-demographics")


def test_table_52() -> None:
    """A value after the last dose is not a value on treatment."""
    values = lab("adlb")
    values = values[(values["AVISITN"] > 1) & (values["ADY"] <= values["TRTDURD"])]
    last = values.sort_values("AVISITN").groupby(["USUBJID", "PARAMCD"]).tail(1)
    potassium = last[last["PARAMCD"] == "K"]
    low = subjects(potassium[potassium["AVAL"] < 3.4], DRUG, PLACEBO)
    of = subjects(potassium, DRUG, PLACEBO)
    cells = [
        f"{x}/{n} ({100 * x / n:.1f})" if x else f"0/{n}"
        for x, n in zip(low, of, strict=True)
    ]
    assert f"(<3.4 mmol/L) {' '.join(cells)} " in printed("lab-last-value")


def test_figure_5_has_every_subject_with_a_result() -> None:
    values = lab("adlb")
    values = values[(values["PARAMCD"] == "ALT") & (values["AVISITN"] > 1)]
    text = printed("figure-lab-available")
    for (arm, visit), own in values.groupby(["TRT01A", "AVISIT"]):
        n = own["USUBJID"].nunique()
        assert f"{arm} | {visit} | {arm} | Yes | {n} | {N[arm]} |" in text
