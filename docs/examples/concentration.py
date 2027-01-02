"""Pharmacokinetic parameters

AUC and Cmax are usually summarized by the geometric mean and its coefficient of variation (CV),
because they are compared as ratios. `.3g` prints three significant figures, for 0.0123 as well as for
1234. The AUC and Cmax of the high dose are simulated: 1.5 times those in the public file.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpp = pd.read_csv("data/adpp.csv")
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    treated.table(
        adpp,
        row_groups="PARAM",
        where={"PARAMCD": ["AUCLST", "CMAX", "LAMZHL"]},
        labels={"PARAM": "Parameter", "AVAL": ""},
    )
    .add_summary(
        "AVAL", stats=["n", "geometric mean (geometric cv)", "median (min, max)"]
    )
    .precision(".3g")
    .title("Table 14.4.1", "Pharmacokinetic parameters")
    .save(
        "concentration.pdf",
        "concentration.docx",
        "concentration.rtf",
        "concentration.xlsx",
    )
)
