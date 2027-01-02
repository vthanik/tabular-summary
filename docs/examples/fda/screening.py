"""Table 3 of the guide

The guide has a column for each trial. Our data have one trial, so there is one column. They do not say who
was enrolled, so the row "Subjects enrolled" is missing.
"""

import pandas as pd

import tabsummary as ts

adscreen = pd.read_csv("data/adscreen.csv")
adscreen["RANDFL"] = adscreen["RANDDT"].notna()
(
    ts.table(adscreen, id="USUBJID")
    .add_count(
        rows={
            "Subjects screened": {},
            "Screening failures": {"RANDFL": False},
            "Subjects randomized": {"RANDFL": True},
        }
    )
    .theme("fda")
    .row_labels(header="Disposition")
    .column_headers({"All subjects": "Pilot study"})
    .title("Table 3", "Subject screening and enrollment, screening population")
    .add_footnote("Source: ADSCREEN.")
    .save(
        "screening-fda.pdf",
        "screening-fda.docx",
        "screening-fda.rtf",
        "screening-fda.xlsx",
    )
)
