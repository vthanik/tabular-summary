"""Figure: Baseline against the highest value, a panel for each treatment

Each point is one patient. A star is a patient whose ALT was not above the normal range at baseline and was
above it later. The panels have the same scale. Lines for the limits are left out, because the limits differ
between the patients. The layout follows Figure 6.3 of the PHUSE paper WP-068 on laboratory values. For its
Figure 6.4, the lowest values, write `per_subject="lowest"`.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl, id="USUBJID", where={"SAFFL": "Y"}, levels={"TRT01A": arms}
)
figure = (
    safety.plot.shift(
        adlb,
        "AVAL",
        baseline="BASE",
        where={"PARAMCD": "ALT", "AVISITN": ">1"},
        uln="ANRHI",
        panels="TRT01A",
        labels={"AVAL": "ALT (U/L)"},
    )
    .reflines(visible=False)
    .shading(visible=False)
    .x_axis(scale="log")
    .add_footnote("Star = above the normal range later, but not at baseline.")
)
# The numbers behind the figure have one row for each patient
points = figure.numbers
became = points[
    (points["baseline"] <= points["uln"]) & (points["later"] > points["uln"])
]
for arm in arms:
    figure = figure.add_points(
        became[became["panel"] == arm],
        x="baseline",
        y="later",
        marker="star",
        markersize=9,
        color="red",
        panel=arm,
    )

(
    tr.Report(figure)
    .title(
        "Figure 14.3.4.12",
        "ALT: baseline against the highest value",
        "Safety population",
    )
    .save(
        "figure-shift-panels.pdf",
        "figure-shift-panels.docx",
        "figure-shift-panels.rtf",
        "figure-shift-panels.xlsx",
    )
)
