"""Drug concentrations: each subject

Two tables: every single value, and the statistics of each dose. `<BLQ` is a value below the limit of
quantification. The raised letters mark two reasons, which are made up here: a sample that was taken
late still counts, and the samples after a subject vomited do not. To keep the page short, only the
first five subjects of each dose are shown.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpc = pd.read_csv("data/adpc.csv").merge(adsl[["USUBJID", "TRT01A"]])
subjects = adpc.drop_duplicates("USUBJID").sort_values("USUBJID")
first = subjects.groupby("TRT01A").head(5)["USUBJID"]
some = adpc[adpc["USUBJID"].isin(first)]
lines = [
    "Table 14.4.1",
    "Drug concentrations (ug/mL) of each subject",
    "Pharmacokinetic population",
]
# The single values come from pandas, because a table of tabsummary has only statistics.
# AVALC is empty where a concentration was measured.
measured = some["AVAL"].map("{:#.3g}".format)
some = some.assign(TEXT=some["AVALC"].where(some["AVALC"].notna(), measured))
values = some.pivot(index=["TRT01A", "USUBJID"], columns="HOUR", values="TEXT")
values = (
    values.loc[["Xanomeline Low Dose", "Xanomeline High Dose"]]
    .rename(columns="{:g}".format)
    .reset_index()
)
hours = [name for name in values.columns if name not in ("TRT01A", "USUBJID")]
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
vomited = (some["USUBJID"] == "01-701-1133") & (some["HOUR"] >= 2)
treated = ts.subject_data(
    some.drop_duplicates("USUBJID")[["USUBJID", "TRT01A"]],
    id="USUBJID",
    by="TRT01A",
    levels={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
statistics = (
    treated.table(
        some[~vomited],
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
