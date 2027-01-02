"""Figure: Box plot with values outside the normal range

Calcium at each visit. The dashed lines are the limits of normal, and the red triangles are the values above or
below them. The square in each box is the mean. The layout follows Figure 7.1 of the PHUSE paper WP-041 on
laboratory values. It draws limits only if the same limits hold for all patients. For the change from baseline,
write `"CHG"` in place of `"AVAL"` and leave out the limits and the red points.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
calcium = adlb[adlb["PARAMCD"] == "CA"].merge(adsl[["USUBJID", "TRT01A"]])
outside = {
    "Above the normal range": ("HIGH", "triangle"),
    "Below the normal range": ("LOW", "triangle down"),
}
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"TRT01A": "Treatment"},
)

figure = (
    safety.plot.boxplot(
        calcium,
        "AVAL",
        x="AVISIT",
        notches=True,
        levels={"AVISIT": "AVISITN"},
        labels={"AVISIT": "Visit", "AVAL": "Calcium (mmol/L)"},
    )
    .means(marker="square")
    .add_refline(y=2.1)
    .add_refline(y=2.57)
    .axis_table("n", "mean", "sd", "min", "q1", "median", "q3", "max", beside=True)
    .layout(width=9, height=6)
)
for name, (flag, marker) in outside.items():
    some = calcium[calcium["ANRIND"] == flag]
    figure = figure.add_points(some, y="AVAL", label=name, color="red", marker=marker)

(
    tr.Report(figure)
    .title("Figure 14.3.4.11", "Calcium by visit", "Safety population")
    .save(
        "figure-boxplot-limits.pdf",
        "figure-boxplot-limits.docx",
        "figure-boxplot-limits.rtf",
        "figure-boxplot-limits.xlsx",
    )
)
