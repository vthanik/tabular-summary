import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adeg = pl.read_csv("data/adeg.csv")
after = adeg.filter(pl.col("AVISITN") > 1, pl.col("CHG").is_not_null())
after = pl.concat([after.with_columns(AVISIT=pl.lit("Any visit")), after])
rows = {}
for limit in (450, 480, 500):
    could = after.filter(pl.col("BASE") <= limit)
    rows[f"New value above {limit} ms"] = could.with_columns(
        ABOVE=pl.col("AVAL") > limit
    )
for limit in (30, 60):
    rows[f"Increase above {limit} ms"] = after.with_columns(ABOVE=pl.col("CHG") > limit)
data = pl.concat(part.with_columns(LIMIT=pl.lit(name)) for name, part in rows.items())

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    safety.table(
        data,
        row_groups="AVISIT",
        denominator_by="LIMIT",
        levels={
            "AVISIT": ["Any visit", "Week 8", "Week 16", "Week 24"],
            "LIMIT": [*rows],
        },
        labels={"AVISIT": "Visit", "LIMIT": "Limit"},
    )
    .add_count("LIMIT", where={"ABOVE": True}, stats="n/N (%)")
    .add_comparison("p-value", reference="Placebo", tests="fisher")
    .add_footnote(
        "QTcF = QT interval corrected for heart rate by Fridericia's formula."
    )
    .title("Table 14.3.5.10", "QTcF: new values above the limits", "Safety population")
    .save(
        "ecg-limits-visits.pdf",
        "ecg-limits-visits.docx",
        "ecg-limits-visits.rtf",
        "ecg-limits-visits.xlsx",
    )
)
