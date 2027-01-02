import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
# one row for each subject and state, with its days
adice = pl.read_csv("data/adice.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
randomized = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"RANDFL": "Y"}, levels={"TRT01P": arms}
)
kinds = ["Treatment stopped", "Rescue medication", "Death"]
states = ["No intercurrent event", *kinds]
events = adice.filter(pl.col("SEQN") > 0)
# one row for each subject, with the first and the second event
order = (
    events.pivot("SEQN", index="USUBJID", values="STATE")
    .rename({"1": "FIRST", "2": "SECOND"})
    .with_columns(pl.col("SECOND").fill_null("No other event"))
)
adice = adice.with_columns(YEARS=(pl.col("AENDY") - pl.col("ASTDY") + 1) / 365.25)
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
