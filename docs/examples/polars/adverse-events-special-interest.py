import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/cancer_adsl.csv")
adae = pl.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
blood = pl.col("AEBODSYS").str.starts_with("Blood")
adae = adae.with_columns(
    CATEGORY=pl.when(blood).then(pl.lit("Low blood count")).otherwise(pl.col("AESI"))
)
(
    safety.table(
        adae,
        columns="TRT01A",
        stats_in_columns=True,
        where={"CATEGORY": ["Immune-mediated", "Low blood count"]},
        labels={
            "CATEGORY": "Category",
            "AEBODSYS": "System organ class",
            "AEDECOD": "Preferred term",
        },
        count_stats=["n (%)", "exact ci"],
    )
    .add_count(rows="Any event of special interest")
    .add_count("AEDECOD", inside=["CATEGORY", "AEBODSYS"], sort="frequency")
    .title("Table 14.3.1.16", "Adverse events of special interest", "Safety population")
    .save(
        "adverse-events-special-interest.pdf",
        "adverse-events-special-interest.docx",
        "adverse-events-special-interest.rtf",
        "adverse-events-special-interest.xlsx",
    )
)
