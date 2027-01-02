"""Vital signs: categories of the change, treatments below each other

One table for the change in blood pressure at each visit. The categories of the change stand beside each other,
and `add_count("TRT01A")` puts the treatments below each other. 100% is the subjects of the row, those with a
value at this visit.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        advs,
        columns="CHG",
        row_groups=["PARAM", "AVISIT"],
        where={"PARAMCD": ["SYSBP", "DIABP"], "AVISITN": ">1", "CHG": "not missing"},
        denominator="row_total",
        levels={
            "PARAM": {
                "Systolic blood pressure": "Systolic Blood Pressure (mmHg)",
                "Diastolic blood pressure": "Diastolic Blood Pressure (mmHg)",
            },
            "CHG": {
                "Decrease of 20 or more": "<=-20",
                "Less than 20 up or down": ">-20, <20",
                "Increase of 20 or more": ">=20",
            },
        },
        labels={
            "TRT01A": "Treatment",
            "PARAM": "Measurement",
            "AVISIT": "Visit",
            "CHG": "Change from baseline (mmHg)",
        },
        count_stats="n/N (%)",
        layout="tabular",
    )
    .add_count("TRT01A")
    .column_headers(n=False)
    .page(fontsize=8)
    .title(
        "Table 14.3.6.6", "Change in blood pressure by category", "Safety population"
    )
    .save(
        "vital-change-rows.pdf",
        "vital-change-rows.docx",
        "vital-change-rows.rtf",
        "vital-change-rows.xlsx",
    )
)
