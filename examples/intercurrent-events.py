"""Intercurrent events

Events after the start of treatment that change what the endpoint means: the subjects with each event, the
order of the events, and the time in each state. 100% is all subjects of the treatment. The last step adds up
the patient-years with the statistic `sum`. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
# one row for each subject and state, with its days
adice = pd.read_csv("data/adice.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
randomized = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"RANDFL": "Y"}, levels={"TRT01P": arms}
)
kinds = ["Treatment stopped", "Rescue medication", "Death"]
states = ["No intercurrent event", *kinds]
events = adice[adice["SEQN"] > 0]
# one row for each subject, with the first and the second event
order = events.pivot(index="USUBJID", columns="SEQN", values="STATE").reset_index()
order.columns = ["USUBJID", "FIRST", "SECOND"]
order["SECOND"] = order["SECOND"].fillna("No other event")
adice["YEARS"] = (adice["AENDY"] - adice["ASTDY"] + 1) / 365.25
(
    randomized.table(
        adice,
        levels={
            "FIRST": kinds,
            "STATE": {"All states": states, **{state: state for state in states}},
        },
        labels={"YEARS": ""},
    )
    .add_count(
        label="Subjects with an intercurrent event",
        rows={
            "Any event": {"STATE": kinds},
            "Treatment stopped": {"STATE": "Treatment stopped"},
            "Rescue medication": {"STATE": "Rescue medication"},
            "Death": {"STATE": "Death"},
        },
    )
    .add_count(
        "SECOND",
        inside="FIRST",
        label="First event, and the event after it",
        data=order,
        sort="frequency",
    )
    .add_summary(
        "YEARS",
        label="Patient-years in each state",
        row_groups="STATE",
        per_subject={"YEARS": "each"},
        stats={"": "{sum:.1f}"},
    )
    .title(
        "Table 14.2.7.1", "Intercurrent events up to week 24", "All randomized patients"
    )
    .save(
        "intercurrent-events.pdf",
        "intercurrent-events.docx",
        "intercurrent-events.rtf",
        "intercurrent-events.xlsx",
    )
)
