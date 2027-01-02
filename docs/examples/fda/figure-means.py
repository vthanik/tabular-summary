"""Figure 9 of the guide

The mean change from baseline with its 95% confidence interval. Figure 6 is the same for laboratory tests.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
).theme("fda")

figure = safety.plot.means(
    advs,
    "CHG",
    x="AVISIT",
    panels="PARAM",
    levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
    labels={"AVISIT": "Visit", "CHG": "Change from baseline"},
)
(
    tr.Report(figure)
    .title(
        "Figure 9",
        "Mean vital sign data change from baseline over time by treatment arm, "
        "safety population",
    )
    .add_footnote("Source: ADSL and ADVS.")
    .save(
        "figure-means-fda.pdf",
        "figure-means-fda.docx",
        "figure-means-fda.rtf",
        "figure-means-fda.xlsx",
    )
)
