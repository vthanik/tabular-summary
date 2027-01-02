import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/cancer_adsl.csv")
adae = pl.read_csv("data/cancer_adae.csv")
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
