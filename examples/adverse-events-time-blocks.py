"""Adverse events in blocks of time

Does the risk change during the treatment? Each block has 60 days, and its 100% is the patients who were still
on treatment at its start. A patient can count in several blocks, because an event counts in the block in which it
starts. The blocks must have the same length. The layout follows Table 7.4 of the PHUSE paper on safety topics of
interest, which has blocks of 90 days.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
first_days = {"Days\n1 to 60": 1, "Days\n61 to 120": 61, "Days\n121 to 180": 121}
# one row for each patient and block that the patient entered
entered = pd.concat(
    adsl[adsl["TRTDURD"] >= first].assign(BLOCK=block)
    for block, first in first_days.items()
)
events = pd.concat(
    adae[adae["ASTDY"].between(first, first + 59)].assign(BLOCK=block)
    for block, first in first_days.items()
)
arms = ["Placebo", "Xanomeline High Dose"]
safety = ts.subject_data(
    entered,
    id="USUBJID",
    by=["TRT01A", "BLOCK"],
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms, "BLOCK": list(first_days)},
    crossover=True,
)
(
    safety.table(
        events.merge(entered[["USUBJID", "TRT01A", "BLOCK"]]),
        where={"TRTEMFL": "Y"},
        labels={"AEDECOD": "Preferred term"},
    )
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="8%", sort="frequency")
    .add_footnote("One patient without an end date of the treatment is not included.")
    .title(
        "Table 14.3.1.52",
        "Adverse events that started in each 60 days of treatment",
        "Safety population",
    )
    .save(
        "adverse-events-time-blocks.pdf",
        "adverse-events-time-blocks.docx",
        "adverse-events-time-blocks.rtf",
        "adverse-events-time-blocks.xlsx",
    )
)
