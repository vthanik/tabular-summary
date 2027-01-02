"""Vital signs, statistics in columns and treatments below each other

The columns at the left name the test, the treatment with its N, and the visit. `row_groups` lists these three, and
`stats_in_columns=True` gives each statistic its own column. `levels` adds a block with all patients.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
(
    safety.table(
        advs,
        stats_in_columns=True,
        row_groups=["PARAM", "TRT01A", "AVISIT"],
        where={"PARAMCD": ["SYSBP", "DIABP"]},
        levels={
            "TRT01A": {**{arm: arm for arm in arms}, "Total": arms},
        },
        labels={
            "AVAL": "",
            "PARAM": "Test",
            "TRT01A": "Treatment",
            "AVISIT": "Visit",
        },
        layout="tabular",
    )
    .add_summary("AVAL", stats=["n", "mean", "sd", "median", "min", "max"])
    .page_breaks(keep_together="TRT01A")
    .title("Table 14.3.5.6", "Vital signs by treatment and visit", "Safety population")
    .save(
        "vital-statistics.pdf",
        "vital-statistics.docx",
        "vital-statistics.rtf",
        "vital-statistics.xlsx",
    )
)
