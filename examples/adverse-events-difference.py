"""Adverse events compared with placebo

The high dose is compared with placebo: the difference in percentage points with its 95% confidence
interval, and the p-value of Fisher's exact test. `groups` leaves the low dose out of the comparison.
Each row has its own test, and nothing corrects for the number of tests, so a single small p-value is
weak evidence.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(adae, where={"TRTEMFL": "Y"}, labels={"AEDECOD": "Preferred term"})
    .add_count("AEDECOD", at_least="10%", sort="frequency")
    .add_comparison(
        "difference (ci)",
        "p-value",
        reference="Placebo",
        groups="Xanomeline High Dose",
        tests="fisher",
    )
    .title(
        "Table 14.3.1.6",
        "Adverse events, high dose compared with placebo",
        "Safety population",
    )
    .save(
        "adverse-events-difference.pdf",
        "adverse-events-difference.docx",
        "adverse-events-difference.rtf",
        "adverse-events-difference.xlsx",
    )
)
