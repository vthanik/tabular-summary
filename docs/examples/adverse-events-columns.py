"""Adverse events: patients and events in separate columns

Each treatment has two columns: the patients with the event, and the number of events. A patient counts
once in each row, but every event counts in the second column. `stats_in_columns=True` puts the two
side by side. 100% is N.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        adae,
        columns="TRT01A",
        stats_in_columns=True,
        where={"TRTEMFL": "Y"},
        labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
        count_stats=["n (%)", "events"],
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="8%", sort="frequency")
    .column_headers(
        {
            "Xanomeline Low Dose": "Xanomeline\nLow Dose",
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
        }
    )
    .title("Table 14.3.1.3", "Adverse events: patients and events", "Safety population")
    .save(
        "adverse-events-columns.pdf",
        "adverse-events-columns.docx",
        "adverse-events-columns.rtf",
        "adverse-events-columns.xlsx",
    )
)
