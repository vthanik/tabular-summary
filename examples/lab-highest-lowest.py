"""Highest and lowest laboratory values, with the change from baseline

For each test the baseline value, the highest value later and the change, and then the same for the lowest
value. An analysis of covariance (ANCOVA) with the baseline value compares each dose with placebo. It gives the
same difference for the value and for its change. The layout follows Table 6.2 of the PHUSE paper WP-068 on
laboratory values. For several studies together, add the variable with the study to `covariates`.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
later = adlb[(adlb["AVISITN"] > 1) & adlb["CHG"].notna()]
each = later.sort_values("AVAL").groupby(["USUBJID", "PARAM"])
both = pd.concat(
    [
        each.tail(1).assign(TAKE="Highest value after baseline"),
        each.head(1).assign(TAKE="Lowest value after baseline"),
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
