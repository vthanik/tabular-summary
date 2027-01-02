"""Figure 7 of the guide

The highest bilirubin against the highest ALT, as multiples of the upper limit of normal.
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

figure = safety.plot.hys_law(
    adlb,
    "AVAL",
    parameter="PARAMCD",
    liver="ALT",
    bilirubin="BILI",
    uln="ANRHI",
    time="ADY",
    where={"AVISITN": ">1"},
)
(
    tr.Report(figure)
    .title(
        "Figure 7",
        "Hepatocellular drug-induced liver injury screening plot, safety population",
    )
    .add_footnote("Source: ADSL and ADLB.")
    .save(
        "figure-liver-fda.pdf",
        "figure-liver-fda.docx",
        "figure-liver-fda.rtf",
        "figure-liver-fda.xlsx",
    )
)
