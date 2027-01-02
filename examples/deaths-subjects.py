"""Deaths: number and list of the subjects

For each cause and treatment, the number of deaths and the subjects who died. pandas makes the rows, and
`tr.Report` of the package tabreport prints them. The data are simulated.
"""

import pandas as pd
import tabreport as tr

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
deaths = adsl[(adsl["SAFFL"] == "Y") & adsl["DTHMONTH"].notna()].copy()
fatal = adae.loc[adae["AEOUT"] == "Fatal", "USUBJID"]
deaths["CAUSE"] = (
    deaths["USUBJID"]
    .isin(fatal)
    .map({True: "Adverse event", False: "Disease under study"})
)
table = deaths.groupby(["CAUSE", "TRT01A"], as_index=False).agg(
    n=("USUBJID", "size"), SUBJECTS=("USUBJID", ", ".join)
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
