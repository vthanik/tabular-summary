"""Figure 15 of the guide

The value at baseline against the highest value after it.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
).theme("fda")

figure = safety.plot.shift(
    adlb,
    "AVAL",
    baseline={"AVISIT": "Baseline"},
    where={"PARAMCD": "ALT"},
    uln="ANRHI",
    labels={"AVAL": "ALT (U/L)"},
).x_axis(scale="log")
(
    tr.Report(figure)
    .title(
        "Figure 15",
        "Baseline vs. maximum postbaseline ALT by treatment arm, safety population",
    )
    .add_footnote("Source: ADSL and ADLB.")
    .save(
        "figure-shift-fda.pdf",
        "figure-shift-fda.docx",
        "figure-shift-fda.rtf",
        "figure-shift-fda.xlsx",
    )
)
