import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/cancer_adsl.csv")
adex = pl.read_csv("data/cancer_adex.csv")  # one row for each subject and cycle
# A missed cycle has the dose 0. It counts as planned, but not as given.
given = adex.group_by("USUBJID").agg(
    pl.col("DOSE", "PLANNED").sum(), CYCLES=(pl.col("DOSE") > 0).sum()
)
given = given.with_columns(
    PER_CYCLE=pl.col("DOSE") / pl.col("CYCLES"),
    INTENSITY=100 * pl.col("DOSE") / pl.col("PLANNED"),
)
safety = ts.subject_data(
    adsl.join(given, on="USUBJID"), id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}
)
(
    safety.table(
        total=True,
        levels={
            "CYCLES": {"1 to 2": "<3", "3 to 6": ">=3, <=6", "More than 6": ">6"},
            "INTENSITY": {
                "Less than 80%": "<80",
                "80% to less than 90%": ">=80, <90",
                "90% or more": ">=90",
            },
        },
        labels={
            "CYCLES": "Number of cycles given",
            "DOSE": "Total dose (mg)",
            "PER_CYCLE": "Dose for each cycle (mg)",
            "INTENSITY": "Relative dose intensity (%)",
        },
        summary_stats=["n", "mean (sd)", "median", "min, max"],
    )
    .add_summary("CYCLES")
    .add_count("CYCLES")
    .add_summary("DOSE", "PER_CYCLE", "INTENSITY")
    .add_count("INTENSITY")
    .precision(".0f", rows="Total dose (mg)")
    .precision(".1f", rows="Dose for each cycle (mg)")
    .precision(".1f", rows="Relative dose intensity (%)")
    .title("Table 14.1.8.2", "Exposure to study treatment", "Safety population")
    .save(
        "exposure-cycles.pdf",
        "exposure-cycles.docx",
        "exposure-cycles.rtf",
        "exposure-cycles.xlsx",
    )
)
