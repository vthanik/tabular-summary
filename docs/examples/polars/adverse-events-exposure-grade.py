import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/cancer_adsl.csv")
adae = pl.read_csv("data/cancer_adae.csv")
# A month has 365.25 / 12 days
adsl = adsl.with_columns(DAYS=pl.col("TRTDURM") * 30.4375)
# Only the events during treatment
adae = adae.join(adsl.select("USUBJID", "DAYS"), on="USUBJID")
adae = adae.filter(pl.col("ASTDY") <= pl.col("DAYS")).drop("DAYS")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    where={"SAFFL": "Y", "TRT01A": "New drug"},
)
rate = {
    "count": "subjects",
    "time": "DAYS",
    "time_unit": "days",
    "per": "100 years",
    "stats": ["n (%)", "{years:.0f}", "{rate:.1f}"],
}
(
    safety.table(
        adae,
        columns="AETOXGR",
        stats_in_columns=True,
        per_subject={"AETOXGR": "highest"},
        levels={
            "AETOXGR": {"Grade 1": 1, "Grade 2": 2, "Grade 3": 3, "Grade 4-5": ">=4"}
        },
        labels={"AEDECOD": "Preferred term", "AETOXGR": "Highest grade"},
    )
    .add_rate(rows="Any adverse event", **rate)
    .add_rate("AEDECOD", **rate)
    .title(
        "Table 14.3.1.15",
        "Adverse events per 100 years on treatment, by highest grade",
        "Safety population",
        "Treatment: New drug",
    )
    .save(
        "adverse-events-exposure-grade.pdf",
        "adverse-events-exposure-grade.docx",
        "adverse-events-exposure-grade.rtf",
        "adverse-events-exposure-grade.xlsx",
    )
)
