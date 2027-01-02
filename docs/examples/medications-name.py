"""Concomitant medications by name

One row for each medication, the most frequent with any dose of the drug first. Each medication stands in one row
only, and a patient counts once in each row. In `levels`, a treatment can belong to several columns, here to its own
and to "Any dose". The layout follows Table 7.5 of the PHUSE paper on demographics, disposition and medication. For
prior medications (Table 7.4), select them with `where`.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adcm = pd.read_csv("data/adcm.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        adcm,
        total=True,
        levels={
            "TRT01A": {
                "Placebo": "Placebo",
                "Xanomeline Low Dose": "Xanomeline Low Dose",
                "Xanomeline High Dose": "Xanomeline High Dose",
                "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
            }
        },
        labels={"CMDECOD": "Medication"},
    )
    .add_count(rows="Any concomitant medication")
    .add_count("CMDECOD", at_least=2, sort_by="Any dose")
    .title(
        "Table 14.1.7.1",
        "Concomitant medications of at least 2 patients in a group",
        "Safety population",
    )
    .save(
        "medications-name.pdf",
        "medications-name.docx",
        "medications-name.rtf",
        "medications-name.xlsx",
    )
)
