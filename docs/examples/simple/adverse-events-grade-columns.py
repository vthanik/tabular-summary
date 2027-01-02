import pandas as pd

import tabsummary as ts

# The data: one row for each subject in adsl, one row for each event in adae
adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
)

# What stands where
table = safety.table(
    adae,
    pages="TRT01A",  # one page for each treatment
    columns="AETOXGR",  # one column for each grade
    per_subject={"AETOXGR": "highest"},
    levels={
        "AETOXGR": {
            "Grade 1": 1,
            "Grade 2": 2,
            "Grade 3": 3,
            "Grade 4": 4,
            "Grade 5": 5,
            "Grade 3-5": [3, 4, 5],
            "Total": [1, 2, 3, 4, 5],
        }
    },
    labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
)

# The rows: first all subjects with an event, then the terms in their class
table = table.add_count(rows="Any adverse event")
table = table.add_count("AEDECOD", inside="AEBODSYS", sort="frequency")

table = table.title(
    "Table 14.3.1.6",
    "Adverse events by class, term and highest grade",
    "Safety population",
)
table.save(
    "adverse-events-grade-columns.pdf",
    "adverse-events-grade-columns.docx",
    "adverse-events-grade-columns.rtf",
    "adverse-events-grade-columns.xlsx",
)
