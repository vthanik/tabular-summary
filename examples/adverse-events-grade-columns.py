"""Adverse events with one column for each grade

One page for each treatment. Each subject counts once in each row, in the column of the highest grade. A
grade can be part of several columns, so there is also one for grade 3 or higher, and a total. 100% is
all subjects of the treatment. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
)
grades = {f"Grade {grade}": grade for grade in range(1, 6)}
(
    safety.table(
        adae,
        columns="AETOXGR",
        pages="TRT01A",
        per_subject={"AETOXGR": "highest"},
        levels={
            "AETOXGR": {**grades, "Grade 3-5": [3, 4, 5], "Total": [1, 2, 3, 4, 5]}
        },
        labels={
            "AEBODSYS": "System organ class",
            "AEDECOD": "Preferred term",
        },
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", sort="frequency")
    .title(
        "Table 14.3.1.6",
        "Adverse events by class, term and highest grade",
        "Safety population",
    )
    .save(
        "adverse-events-grade-columns.pdf",
        "adverse-events-grade-columns.docx",
        "adverse-events-grade-columns.rtf",
        "adverse-events-grade-columns.xlsx",
    )
)
