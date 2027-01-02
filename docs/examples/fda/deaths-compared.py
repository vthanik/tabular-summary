"""Table 8 of the guide

All deaths with their causes, then the adverse events with a fatal outcome. The simulated data have no cause of death, so
the program makes it: a death without a fatal event counts as the disease under study.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
fatal = adae[adae["AEOUT"] == "Fatal"]
adsl["DIED"] = adsl["DTHMONTH"].notna()
adsl["CAUSE"] = (
    adsl["USUBJID"]
    .isin(fatal["USUBJID"])
    .map({True: "Adverse event", False: "Disease under study"})
)
arms = ["New drug", "Chemotherapy"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table()
    .add_count("CAUSE", rows="All deaths", where={"DIED": True})
    .add_count(
        "AEDECOD",
        rows="Adverse events with an outcome of death",
        data=fatal,
    )
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .row_labels(header="Deaths")
    .column_headers({"difference (ci)": "Risk difference\n% (95% CI)"})
    .title("Table 8", "Deaths, safety population")
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "deaths-compared-fda.pdf",
        "deaths-compared-fda.docx",
        "deaths-compared-fda.rtf",
        "deaths-compared-fda.xlsx",
    )
)
