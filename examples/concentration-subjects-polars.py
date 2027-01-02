import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adpc = pl.read_csv("data/adpc.csv").join(adsl.select("USUBJID", "TRT01A"), on="USUBJID")
subjects = adpc.select("USUBJID", "TRT01A").unique().sort("USUBJID")
first = subjects.group_by("TRT01A").head(5)
some = adpc.join(first, on="USUBJID", how="semi")
lines = [
    "Table 14.4.1",
    "Drug concentrations (ug/mL) of each subject",
    "Pharmacokinetic population",
]
# The single values come from Polars, because a table of tabsummary has only statistics.
# AVALC is "" where a concentration was measured.
measured = pl.col("AVAL").map_elements("{:#.3g}".format, return_dtype=pl.String)
text = pl.when(pl.col("AVALC") == "").then(measured).otherwise(pl.col("AVALC"))
some = some.with_columns(TEXT=text)
values = some.sort("HOUR").pivot("HOUR", index=["TRT01A", "USUBJID"], values="TEXT")
values = values.rename({name: f"{float(name):g}" for name in values.columns[2:]})
doses = pl.Enum(["Xanomeline Low Dose", "Xanomeline High Dose"])
values = values.sort(pl.col("TRT01A").cast(doses), "USUBJID")
hours = values.columns[2:]
listing = (
    tr.Report(values, row_labels="USUBJID", row_groups="TRT01A")
    .row_labels(header="Subject")
    .column_headers({"Hours after the dose": {hour: hour for hour in hours}})
    .add_footnote(
        "Sample taken 25 minutes late", rows={"USUBJID": "01-701-1111"}, columns="4"
    )
    .add_footnote(
        "Vomited after the dose",
        rows={"USUBJID": "01-701-1133"},
        columns=[hour for hour in hours if float(hour) >= 2],
    )
    .add_footnote("BLQ = below the limit of quantification.")
    .title(*lines)
)
# The statistics, without the samples after a subject vomited
vomited = (pl.col("USUBJID") == "01-701-1133") & (pl.col("HOUR") >= 2)
treated = ts.subject_data(
    first,
    id="USUBJID",
    by="TRT01A",
    levels={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
statistics = (
    treated.table(
        some.filter(~vomited),
        columns="HOUR",
        row_groups="TRT01A",
        labels={"TRT01A": "Treatment", "HOUR": "Hours after the dose", "AVAL": ""},
    )
    .add_summary("AVAL", stats=["n", "mean", "sd", "median", "min", "max"])
    .precision(".3g")
    .title(*lines)
)
tr.Report([listing, statistics]).save(
    "concentration-subjects.pdf",
    "concentration-subjects.docx",
    "concentration-subjects.rtf",
    "concentration-subjects.xlsx",
)
