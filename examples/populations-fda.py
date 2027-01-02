"""Table 4 of the guide

The drug stands before the control, and the guide has no column for all subjects. It also has rows for the intent-to-treat,
the modified intent-to-treat and the per-protocol population. Our data have the safety and the efficacy population.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
arms = ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]
randomized = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"RANDFL": "Y"}, levels={"TRT01P": arms}
).theme("fda")
(
    randomized.table()
    .add_count(
        rows={
            "Subjects randomized": {},
            "Safety population": {"SAFFL": "Y"},
            "Efficacy population": {"EFFFL": "Y"},
        }
    )
    .row_labels(header="Population")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "Xanomeline Low Dose": "Xanomeline\nLow Dose",
        }
    )
    .title("Table 4", "Subject populations, randomized population")
    .add_footnote("Source: ADSL.")
    .save(
        "populations-fda.pdf",
        "populations-fda.docx",
        "populations-fda.rtf",
        "populations-fda.xlsx",
    )
)
