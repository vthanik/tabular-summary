"""Overview of adverse events, with serious events in their own block

Two blocks: all adverse events, and the serious ones. Each block is one step, and its `label` is the line
above the rows. `where` in the second step keeps only the serious events, for this step alone. So the row
"Fatal" counts the events that are serious and fatal. 100% is N, also in this block. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(adae, total=True)
    .add_count(
        label="Adverse events",
        rows={
            "Any adverse event": {},
            "Related to study treatment": {"AEREL": "Y"},
            "Leading to discontinuation of treatment": {"AEACN": "Drug withdrawn"},
            "Leading to dose reduction": {"AEACN": "Dose reduced"},
            "Leading to dose interruption": {"AEACN": "Drug interrupted"},
            "Medically attended": {"MEDATT": "Y"},
        },
    )
    .add_count(
        label="Serious adverse events",
        rows={
            "Any serious adverse event": {},
            "Related to study treatment": {"AEREL": "Y"},
            "Fatal": {"AEOUT": "Fatal"},
            "Fatal and related to study treatment": {"AEOUT": "Fatal", "AEREL": "Y"},
        },
        where={"AESER": "Y"},
    )
    .title("Table 14.3.1.1", "Overview of adverse events", "Safety population")
    .save(
        "adverse-events-overview-serious.pdf",
        "adverse-events-overview-serious.docx",
        "adverse-events-overview-serious.rtf",
        "adverse-events-overview-serious.xlsx",
    )
)
