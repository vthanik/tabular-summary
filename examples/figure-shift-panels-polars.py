import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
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
became = points.filter(
    pl.col("baseline") <= pl.col("uln"), pl.col("later") > pl.col("uln")
)
for arm in arms:
    figure = figure.add_points(
        became.filter(pl.col("panel") == arm),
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
