import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adds = pl.read_csv("data/adds.csv")  # one row for each patient and period
left = adds.filter(pl.col("STATUS") == "Withdrawn")
treatment = left.filter(pl.col("PERIOD") != "Follow-up")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
    labels={"REASON": "Reason"},
)
(
    ts.concat(
        {
            "Treatment": safety.table(treatment)
            .add_count(rows="Discontinued the treatment")
            .add_count("REASON", sort="frequency"),
            "Trial": safety.table(left)
            .add_count(rows="Discontinued the trial")
            .add_count("REASON", sort="frequency"),
        }
    )
    .title(
        "Table 14.1.2.6",
        "Discontinuation of the treatment and of the trial",
        "Safety population",
    )
    .save(
        "disposition-treatment-trial.pdf",
        "disposition-treatment-trial.docx",
        "disposition-treatment-trial.rtf",
        "disposition-treatment-trial.xlsx",
    )
)
