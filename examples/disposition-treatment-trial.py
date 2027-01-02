"""Discontinuation of the treatment and of the trial

Two blocks of rows, each with its own reasons. The first has the patients who stopped the treatment early, the
second all patients who left the trial early, also during the follow-up. A patient can be in both. Each block
is a small table with its own data, and `ts.concat` puts them below each other. 100% is N. The layout follows
Table 5 of the FDA guide. The data of the periods are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adds = pd.read_csv("data/adds.csv")  # one row for each patient and period
left = adds[adds["STATUS"] == "Withdrawn"]
treatment = left[left["PERIOD"] != "Follow-up"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
    labels={"REASON": "Reason"},
)
(
    ts.concat(
        {
            "Treatment": safety.table(treatment)
            .add_count(rows="Discontinued the treatment")
            .add_count("REASON", sort="frequency"),
            "Trial": safety.table(left)
            .add_count(rows="Discontinued the trial")
            .add_count("REASON", sort="frequency"),
        }
    )
    .title(
        "Table 14.1.2.6",
        "Discontinuation of the treatment and of the trial",
        "Safety population",
    )
    .save(
        "disposition-treatment-trial.pdf",
        "disposition-treatment-trial.docx",
        "disposition-treatment-trial.rtf",
        "disposition-treatment-trial.xlsx",
    )
)
