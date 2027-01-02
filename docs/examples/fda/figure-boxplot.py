"""Figure 10 of the guide

The median and the quartiles at each visit, with the numbers below the axis.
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
    labels={"TRT01A": "Treatment"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
).theme("fda")

figure = safety.plot.boxplot(
    advs,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "SYSBP"},
    levels={"AVISIT": "AVISITN"},
    labels={"AVISIT": "Visit", "AVAL": "Systolic blood pressure (mmHg)"},
).axis_table("mean", "n")
(
    tr.Report(figure)
    .title(
        "Figure 10",
        "Box plot: median and interquartile range of systolic blood pressure over time by "
        "treatment arm, safety population",
    )
    .add_footnote("Source: ADSL and ADVS.")
    .save(
        "figure-boxplot-fda.pdf",
        "figure-boxplot-fda.docx",
        "figure-boxplot-fda.rtf",
        "figure-boxplot-fda.xlsx",
    )
)
