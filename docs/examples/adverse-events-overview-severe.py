"""Overview of adverse events, all and severe

Each treatment has two columns: the subjects with any event, and those with a severe one. A subject with
a mild and a severe event counts in both columns. `per_subject={"AESEV": "each"}` allows this. An event
with a missing relationship counts as related. 100% is N.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
related = {"AEREL": ["PROBABLE", "POSSIBLE", None]}
(
    safety.table(
        adae,
        columns=["TRT01A", "AESEV"],
        where={"TRTEMFL": "Y"},
        per_subject={"AESEV": "each"},
        levels={"AESEV": {"All": ["MILD", "MODERATE", "SEVERE"], "Severe": "SEVERE"}},
    )
    .add_count(
        rows={
            "Any adverse event": {},
            "Any drug-related adverse event": related,
            "Any serious adverse event": {"AESER": "Y"},
            "Any serious drug-related adverse event": {"AESER": "Y", **related},
            "Any adverse event leading to death": {"AEOUT": "FATAL"},
        }
    )
    .column_headers(
        {
            "Xanomeline Low Dose": "Xanomeline\nLow Dose",
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
        }
    )
    .title(
        "Table 14.3.1.2", "Overview of adverse events by severity", "Safety population"
    )
    .save(
        "adverse-events-overview-severe.pdf",
        "adverse-events-overview-severe.docx",
        "adverse-events-overview-severe.rtf",
        "adverse-events-overview-severe.xlsx",
    )
)
