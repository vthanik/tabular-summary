import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
calcium = adlb.filter(pl.col("PARAMCD") == "CA").join(
    adsl.select("USUBJID", "TRT01A"), on="USUBJID"
)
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
    some = calcium.filter(pl.col("ANRIND") == flag)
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
