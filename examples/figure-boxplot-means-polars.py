import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
advs = pl.read_csv("data/advs.csv")
# The visit as a number, so that both figures have the same axis
week_of = {"Week 8": 8, "Week 16": 16, "Week 24": 24}
advs = advs.with_columns(WEEK=pl.col("AVISIT").replace_strict(week_of, default=None))
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"TRT01A": "Treatment", "WEEK": "Week"},
)
change = {"y": "CHG", "x": "WEEK", "where": {"PARAMCD": "SYSBP", "AVISITN": ">1"}}
weeks = {"ticks": [8, 16, 24], "limits": (4, 28)}

boxes = (
    safety.plot.boxplot(advs, whiskers="p5, p95", **change)
    .points(alpha=0.4)
    .means()
    .add_refline(y=0)
    .x_axis(**weeks)
    .y_axis(label="Change (mmHg)")
    .legend(visible=False)
)
means = (
    safety.plot.means(advs, stats="mean (95% ci)", **change)
    .axis_table(visible=False)
    .x_axis(**weeks)
    .y_axis(label="Mean (95% CI)")
)
figure = ts.plot.combine([[boxes], [means]], height_ratios=[3, 2]).layout(height=7)

(
    tr.Report(figure)
    .page(orientation="portrait")
    .title(
        "Figure 14.3.5.3",
        "Systolic blood pressure: change from baseline",
        "Safety population",
    )
    .save(
        "figure-boxplot-means.pdf",
        "figure-boxplot-means.docx",
        "figure-boxplot-means.rtf",
        "figure-boxplot-means.xlsx",
    )
)
