import polars as pl
import tabreport as tr

adsl = pl.read_csv("data/cancer_adsl.csv")
adae = pl.read_csv("data/cancer_adae.csv")
fatal = adae.filter(pl.col("AEOUT") == "Fatal")
cause = (
    pl.when(pl.col("USUBJID").is_in(fatal["USUBJID"].to_list()))
    .then(pl.lit("Adverse event"))
    .otherwise(pl.lit("Disease under study"))
)
table = (
    adsl.filter(pl.col("SAFFL") == "Y", pl.col("DTHMONTH").is_not_null())
    .group_by("TRT01A", CAUSE=cause)
    .agg(n=pl.len(), SUBJECTS=pl.col("USUBJID").str.join(", "))
    .sort("CAUSE", "TRT01A")
)
(
    tr.Report(table, row_labels="TRT01A", row_groups="CAUSE", layout="tabular")
    .row_labels(header="Treatment")
    .column_headers({"CAUSE": "Cause of death", "n": "Deaths", "SUBJECTS": "Subjects"})
    .cells(columns="SUBJECTS", width=5)
    .title("Table 14.3.2.3", "Deaths and their causes", "Safety population")
    .save(
        "deaths-subjects.pdf",
        "deaths-subjects.docx",
        "deaths-subjects.rtf",
        "deaths-subjects.xlsx",
    )
)
