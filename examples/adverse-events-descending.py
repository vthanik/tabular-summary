"""Adverse events by descending frequency

The term that most patients had, over all treatments, comes first: this is `sort="frequency"`. With the
name of a treatment, such as `sort_by="Xanomeline High Dose"`, its most frequent term comes first. 100% is N. More
about the order: [Sort the rows](../guide/events.md#sort-the-rows-by-descending-frequency).
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        adae, where={"TRTEMFL": "Y"}, total=True, labels={"AEDECOD": "Preferred term"}
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="5%", sort="frequency")
    .title(
        "Table 14.3.1.12", "Adverse events by descending frequency", "Safety population"
    )
    .save(
        "adverse-events-descending.pdf",
        "adverse-events-descending.docx",
        "adverse-events-descending.rtf",
        "adverse-events-descending.xlsx",
    )
)
