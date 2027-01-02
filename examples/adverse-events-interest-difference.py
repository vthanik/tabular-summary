"""One adverse event of interest, with risk differences

Everything about one kind of event on one page: how many subjects had it, its highest grade, how many events
were serious, and how many ended the treatment. `where` selects the events, here those of the immune system.
A list of terms works too, such as `where={"AEDECOD": ["Rash", "Pruritus"]}`. 100% is N. The data are
simulated.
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
    levels={"TRT01A": ["New drug", "Chemotherapy"]},
)
(
    safety.table(
        adae,
        where={"AESI": "Immune-mediated"},
        per_subject={"AETOXGR": "highest"},
        levels={"AETOXGR": {f"Grade {grade}": grade for grade in range(1, 6)}},
        labels={"AETOXGR": "Highest grade"},
    )
    .add_count(rows="Immune-mediated adverse event")
    .add_count("AETOXGR")
    .add_count(
        label="Serious adverse events",
        rows={
            "Any serious event": {"AESER": "Y"},
            "Fatal": {"AESER": "Y", "AEOUT": "Fatal"},
        },
    )
    .add_count(
        label="Effect on the treatment",
        rows={"Drug withdrawn": {"AEACN": "Drug withdrawn"}},
    )
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .title(
        "Table 14.3.1.44",
        "Immune-mediated adverse events with risk differences",
        "Safety population",
    )
    .save(
        "adverse-events-interest-difference.pdf",
        "adverse-events-interest-difference.docx",
        "adverse-events-interest-difference.rtf",
        "adverse-events-interest-difference.xlsx",
    )
)
