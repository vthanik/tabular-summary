"""Figure: ECG, difference from placebo at each visit

The adjusted change of each dose minus placebo with its 90% confidence interval. The question is if every
interval stays below 10 ms. The numbers come from the model of a table: `.numbers` has the estimates and their
limits, and `ts.plot.Figure` draws them. The layout follows the second figure on page 20 of the PHUSE paper
WP-038 on studies of the QT interval. The data are simulated.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adeg = pd.read_csv("data/adeg.csv")
visits = ["Week 8", "Week 16", "Week 24"]
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
model = safety.table(
    adeg, where={"AVISITN": ">1"}, levels={"AVISIT": visits}
).add_model(
    "mmrm",
    value="CHG",
    time="AVISIT",
    predictors=["TRT01A*AVISIT", "BASE*AVISIT"],
    reference={"TRT01A": "Placebo"},
    stats=["n", "estimate (90% ci)"],
)
effects = model.numbers[model.numbers["kind"] == "effect"]
estimates = effects.pivot(
    index=["level", "within"], columns="statistic", values="value"
).reset_index()
estimates["WEEK"] = estimates["within"].str.extract(r"(\d+)").astype(int)

figure = (
    ts.plot.Figure(
        estimates,
        x="WEEK",
        by="level",
        levels={"level": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
        labels={"level": "Treatment"},
    )
    .add_points(y="difference", low="difference ci low", high="difference ci high")
    .add_refline(y=0)
    .add_refline(y=10, label="10 ms")
    .x_axis(label="Week", ticks=[8, 16, 24], limits=(4, 28))
    .y_axis(label="Difference from placebo (ms)")
)
(
    tr.Report(figure)
    .add_footnote("Mixed model for repeated measures. Bars = 90% confidence intervals.")
    .title("Figure 14.3.5.4", "QTcF: difference from placebo", "Safety population")
    .save(
        "figure-ecg-difference.pdf",
        "figure-ecg-difference.docx",
        "figure-ecg-difference.rtf",
        "figure-ecg-difference.xlsx",
    )
)
