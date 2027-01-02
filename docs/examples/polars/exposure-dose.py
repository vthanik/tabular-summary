import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adsl = adsl.drop_nulls("TRTDURD")  # one patient has no end date
# In the high dose group, the first two weeks and all days after week 24 have 54 mg,
# the others 81 mg.
days = pl.col("TRTDURD")
at_81 = days.clip(upper_bound=168) - days.clip(upper_bound=14)
high = pl.col("TRT01A") == "Xanomeline High Dose"
adsl = adsl.with_columns(
    YEARS=days / 365.25,
    DAILY=pl.when(high).then(54 + 27 * at_81 / days).otherwise(54.0),
)
adsl = adsl.with_columns(TOTALDOSE=pl.col("DAILY") * days)
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    treated.table(
        levels={
            "TRTDURD": {
                "Less than 4 weeks": "<28",
                "4 weeks to less than 12 weeks": ">=28, <84",
                "12 weeks to less than 24 weeks": ">=84, <168",
                "24 weeks or more": ">=168",
            }
        },
        labels={
            "TRTDURD": "Days on treatment",
            "TOTALDOSE": "Total dose (mg)",
            "DAILY": "Average daily dose (mg)",
            "YEARS": "Patient-years",
        },
    )
    .add_summary("TRTDURD")
    .add_count("TRTDURD")
    .add_summary("TOTALDOSE", "DAILY")
    .add_summary("YEARS", stats="sum")
    .precision(".0f", rows="Total dose (mg)")
    .precision(".1f", rows="Average daily dose (mg)")
    .precision(".1f", rows="Patient-years")
    .add_footnote(
        "One patient of the low dose group without an end date is not included."
    )
    .title("Table 14.1.8.1", "Exposure to the study drug", "Treated patients")
    .save(
        "exposure-dose.pdf",
        "exposure-dose.docx",
        "exposure-dose.rtf",
        "exposure-dose.xlsx",
    )
)
