"""Pharmacokinetic parameters: each subject, and the statistics of each dose

Two tables with a column for each parameter. The first one lists the subjects, and the second one has the
statistics. Tmax is a planned sampling time, so it has only n, the median and the range. The layouts follow
Figures 7-2 and 7-8 of the PHUSE paper WP-040 on pharmacokinetics. To keep the page short, only the first five
subjects of each dose are listed.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpp = pd.read_csv("data/adpp.csv").merge(adsl[["USUBJID", "TRT01A"]])
doses = ["Xanomeline Low Dose", "Xanomeline High Dose"]
parameters = {
    "AUCLST": "AUC (h*ug/mL)",
    "CMAX": "Cmax (ug/mL)",
    "LAMZHL": "Half-life (h)",
    "TMAX": "Tmax (h)",
}
subjects = adpp.pivot(
    index=["TRT01A", "USUBJID"], columns="PARAMCD", values="AVAL"
).reset_index()
first = pd.concat([subjects[subjects["TRT01A"] == dose].head(5) for dose in doses])
listing = (
    tr.Report(
        first[["TRT01A", "USUBJID", *parameters]],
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
