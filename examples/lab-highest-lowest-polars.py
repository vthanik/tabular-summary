import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
later = adlb.filter(pl.col("AVISITN") > 1, pl.col("CHG").is_not_null())
each = later.sort("AVAL").group_by("USUBJID", "PARAM")
both = pl.concat(
    [
        each.tail(1).with_columns(TAKE=pl.lit("Highest value after baseline")),
        each.head(1).with_columns(TAKE=pl.lit("Lowest value after baseline")),
    ]
)
arms = ["Xanomeline Low Dose", "Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}, levels={"TRT01A": arms}
)
(
    safety.table(
        both,
        row_groups=["PARAM", "TAKE"],
        where={"PARAMCD": ["ALT", "CA", "CREAT"]},
        labels={
            "PARAM": "Test",
            "TAKE": "Value",
            "BASE": "Baseline",
            "AVAL": "Value later",
            "CHG": "Change",
        },
    )
    .add_count(rows="Patients with a value", stats="n")
    .add_summary("BASE", "AVAL", "CHG", stats="mean (sd)")
    .add_comparison("difference (ci)", reference="Placebo", covariates="BASE")
    .page_breaks(keep_together="PARAM")
    .page(fontsize=8)
    .title(
        "Table 14.3.4.25",
        "Highest and lowest laboratory values after baseline",
        "Safety population",
    )
    .save(
        "lab-highest-lowest.pdf",
        "lab-highest-lowest.docx",
        "lab-highest-lowest.rtf",
        "lab-highest-lowest.xlsx",
    )
)
