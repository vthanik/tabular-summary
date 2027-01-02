"""ECG: categories of the increase, treatments below each other

The classes of the increase stand in columns, and each visit has one row for each treatment. 100% is the
subjects of the row, those with a change from baseline at this visit. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adeg = pd.read_csv("data/adeg.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        adeg,
        columns="CHG",
        row_groups="AVISIT",
        where={"AVISITN": ">1", "CHG": "not missing"},
        denominator="row_total",
        levels={
            "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
            "AVISIT": "AVISITN",
            "CHG": {
                "30 ms or less": "<=30",
                "More than 30 to 60 ms": ">30, <=60",
                "More than 60 ms": ">60",
            },
        },
        labels={"TRT01A": "Treatment", "AVISIT": "Visit", "CHG": "Increase in QTcF"},
        count_stats="n/N (%)",
        layout="tabular",
    )
    .add_count("TRT01A")
    .column_headers(n=False)
    .add_footnote(
        "QTcF = QT interval corrected for heart rate by Fridericia's formula."
    )
    .title("Table 14.3.5.8", "Increase in QTcF from baseline", "Safety population")
    .save(
        "ecg-increase-rows.pdf",
        "ecg-increase-rows.docx",
        "ecg-increase-rows.rtf",
        "ecg-increase-rows.xlsx",
    )
)
