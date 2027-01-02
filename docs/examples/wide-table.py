"""A table that is too wide for one page

Three treatments with three columns each leave no room for the row labels. `column_groups` prints each treatment
on its own page and repeats the row labels. A subject counts once in each row, with the most severe event.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        adae,
        columns=["TRT01A", "AESEV"],
        where={"TRTEMFL": "Y"},
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        levels={"AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}},
        labels={
            "AEBODSYS": "System organ class",
            "AEDECOD": "Preferred term",
            "AESEV": "Severity",
        },
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="10%", sort="frequency")
    .page_breaks(
        column_groups=[["Placebo"], ["Xanomeline Low Dose"], ["Xanomeline High Dose"]]
    )
    .page_header(right="Page {page} of {pages}")
    .title(
        "Table 14.3.1.11", "Frequent adverse events by severity", "Safety population"
    )
    .save("wide-table.pdf", "wide-table.docx", "wide-table.rtf", "wide-table.xlsx")
)
