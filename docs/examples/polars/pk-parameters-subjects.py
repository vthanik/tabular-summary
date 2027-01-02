import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adpp = pl.read_csv("data/adpp.csv").join(adsl.select("USUBJID", "TRT01A"), on="USUBJID")
doses = ["Xanomeline Low Dose", "Xanomeline High Dose"]
parameters = {
    "AUCLST": "AUC (h*ug/mL)",
    "CMAX": "Cmax (ug/mL)",
    "LAMZHL": "Half-life (h)",
    "TMAX": "Tmax (h)",
}
subjects = adpp.pivot("PARAMCD", index=["TRT01A", "USUBJID"], values="AVAL")
subjects = subjects.sort("USUBJID")
first = pl.concat(subjects.filter(pl.col("TRT01A") == dose).head(5) for dose in doses)
listing = (
    tr.Report(
        first.select("TRT01A", "USUBJID", *parameters),
        row_labels="USUBJID",
        row_groups="TRT01A",
    )
    .row_labels(header="Subject")
    .column_headers(parameters)
    .precision("#.3g")
    .title(
        "Listing 16.2.6.1", "Parameters of each subject", "Pharmacokinetic population"
    )
)

treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": doses},
    levels={"TRT01A": doses},
)
means = ["mean (sd)", "cv", "geometric mean", "geometric cv"]
statistics = (
    treated.table(
        adpp,
        columns="PARAMCD",
        row_groups="TRT01A",
        levels={"PARAMCD": {name: code for code, name in parameters.items()}},
        labels={"AVAL": "", "PARAMCD": "Parameter", "TRT01A": "Treatment"},
    )
    .add_summary("AVAL", stats="n")
    .add_summary("AVAL", stats=means, where={"PARAMCD": ["AUCLST", "CMAX", "LAMZHL"]})
    .add_summary("AVAL", stats=["median", "min, max"])
    .precision(".3g")
    .replace_text({"NE": ""})
    .title("Table 14.4.7", "Pharmacokinetic parameters", "Pharmacokinetic population")
)
tr.Report([listing, statistics]).save(
    "pk-parameters-subjects.pdf",
    "pk-parameters-subjects.docx",
    "pk-parameters-subjects.rtf",
    "pk-parameters-subjects.xlsx",
)
