import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
first_days = {"Days\n1 to 60": 1, "Days\n61 to 120": 61, "Days\n121 to 180": 121}
# one row for each patient and block that the patient entered
entered = pl.concat(
    adsl.filter(pl.col("TRTDURD") >= first).with_columns(BLOCK=pl.lit(block))
    for block, first in first_days.items()
)
events = pl.concat(
    adae.filter(pl.col("ASTDY").is_between(first, first + 59)).with_columns(
        BLOCK=pl.lit(block)
    )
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
        events.join(
            entered.select("USUBJID", "TRT01A", "BLOCK"), on=["USUBJID", "BLOCK"]
        ),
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
