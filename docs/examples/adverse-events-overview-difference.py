"""Overview of adverse events with risk differences

Serious events, events that changed the treatment, and all events by highest grade. The last column is the
risk difference: the percentage with the new drug minus the percentage with chemotherapy, with its 95%
confidence interval. A subject can have several actions, but only one highest grade. If your data have a
variable for each reason why an event was serious, such as `AESHOSP` for a stay in hospital, add a row for
each. The data are simulated.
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
table = safety.table(
    adae,
    levels={"AETOXGR": {f"Grade {grade}": grade for grade in range(1, 6)}},
    labels={"AETOXGR": "Highest grade"},
)
serious = {
    "Any serious event": {"AESER": "Y"},
    "Fatal": {"AESER": "Y", "AEOUT": "Fatal"},
}
changes = {
    "Drug withdrawn": {"AEACN": "Drug withdrawn"},
    "Drug interrupted": {"AEACN": "Drug interrupted"},
    "Dose reduced": {"AEACN": "Dose reduced"},
}
(
    ts.concat(
        {
            "Serious adverse events": table.add_count(rows=serious),
            "Adverse events that changed the treatment": table.add_count(rows=changes),
            "All adverse events": table.add_count(rows="Any event").add_count(
                "AETOXGR", per_subject={"AETOXGR": "highest"}
            ),
        }
    )
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .title(
        "Table 14.3.1.41",
        "Overview of adverse events with risk differences",
        "Safety population",
    )
    .save(
        "adverse-events-overview-difference.pdf",
        "adverse-events-overview-difference.docx",
        "adverse-events-overview-difference.rtf",
        "adverse-events-overview-difference.xlsx",
    )
)
