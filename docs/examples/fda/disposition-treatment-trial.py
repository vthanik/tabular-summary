"""Table 5 of the guide

The reasons stand indented below each first row, without a line of their own above them.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adds = pd.read_csv("data/adds.csv")  # one row for each subject and period
left = adds[adds["STATUS"] == "Withdrawn"]
treatment = left[left["PERIOD"] != "Follow-up"]
arms = ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table(treatment)
    .add_count("REASON", rows="Discontinued treatment", sort="frequency")
    .add_count("REASON", rows="Discontinued trial", sort="frequency", data=left)
    .row_labels(header="Reasons for discontinuation")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "Xanomeline Low Dose": "Xanomeline\nLow Dose",
        }
    )
    .title("Table 5", "Discontinuation of treatment or trial, safety population")
    .add_footnote("Source: ADSL and ADDS.")
    .save(
        "disposition-treatment-trial-fda.pdf",
        "disposition-treatment-trial-fda.docx",
        "disposition-treatment-trial-fda.rtf",
        "disposition-treatment-trial-fda.xlsx",
    )
)
