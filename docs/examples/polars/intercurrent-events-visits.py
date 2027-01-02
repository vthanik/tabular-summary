import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
# one row for each subject and state, with its days
adice = pl.read_csv("data/adice.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
randomized = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"RANDFL": "Y"}, levels={"TRT01P": arms}
)
visits = {"Week 8": 56, "Week 16": 112, "Week 24": 168}
events = adice.filter(pl.col("SEQN") > 0)
first, last = pl.col("ASTDY"), pl.col("AENDY")
# all events that began up to the day of the visit
so_far = pl.concat(
    events.filter(first <= day).with_columns(VISIT=pl.lit(visit))
    for visit, day in visits.items()
)
# the state on the day of the visit
today = pl.concat(
    adice.filter(first <= day, last >= day).with_columns(VISIT=pl.lit(visit))
    for visit, day in visits.items()
)
(
    randomized.table(
        so_far,
        pages="VISIT",
        levels={
            "VISIT": [*visits],
            "STATE": [
                "No intercurrent event",
                "Treatment stopped",
                "Rescue medication",
                "Death",
            ],
        },
        labels={"VISIT": "Visit"},
    )
    .add_count(
        label="Event up to the visit",
        rows={
            "Any event": {},
            "Treatment stopped": {"STATE": "Treatment stopped"},
            "Rescue medication": {"STATE": "Rescue medication"},
            "Death": {"STATE": "Death"},
        },
    )
    .add_count("STATE", label="State at the visit", data=today)
    .title("Table 14.2.7.2", "Intercurrent events", "All randomized patients")
    .save(
        "intercurrent-events-visits.pdf",
        "intercurrent-events-visits.docx",
        "intercurrent-events-visits.rtf",
        "intercurrent-events-visits.xlsx",
    )
)
