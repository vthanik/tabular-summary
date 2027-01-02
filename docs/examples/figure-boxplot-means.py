"""Figure: Box plot above the means

The change of the systolic blood pressure from baseline. The upper figure shows every patient, and its whiskers
end at the 5th and 95th percentile. The lower figure shows the means with their 95% confidence intervals, so
that the trend of each treatment is easier to see. The layout follows Figure 6.2 of the PHUSE paper WP-068 on
laboratory values.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
# The visit as a number, so that both figures have the same axis
advs["WEEK"] = advs["AVISIT"].map({"Week 8": 8, "Week 16": 16, "Week 24": 24})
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
