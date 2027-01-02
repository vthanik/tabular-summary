"""Serious adverse events: subjects, events, related and fatal

Five rows for each preferred term: the subjects with a serious event, then the number of events, of related
events, of fatal events, and of fatal events that are related. Only the first row counts subjects, so only
this row has a percentage. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})

# the rows with the number of events
events = {
    "Number of serious events": {},
    "Number of related serious events": {"AEREL": "Y"},
    "Number of fatal serious events": {"AEOUT": "Fatal"},
    "Number of related fatal serious events": {"AEREL": "Y", "AEOUT": "Fatal"},
}
(
    ts.concat(
        {
            "Any serious adverse event": safety.table(
                adae, where={"AESER": "Y"}, total=True
            )
            .add_count(rows="Number of subjects with serious events")
            .add_count(rows=events, stats="events"),
            "": safety.table(
                adae,
                where={"AESER": "Y"},
                total=True,
                row_groups=["AEBODSYS", "AEDECOD"],
            )
            .add_count(rows="Number of subjects with serious events")
            .add_count(rows=events, stats="events"),
        }
    )
    .row_labels(header="System organ class, preferred term")
    .title(
        "Table 14.3.2.2",
        "Serious adverse events by system organ class and preferred term",
        "Safety population",
    )
    .save(
        "serious-adverse-events.pdf",
        "serious-adverse-events.docx",
        "serious-adverse-events.rtf",
        "serious-adverse-events.xlsx",
    )
)
