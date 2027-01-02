"""Deaths by time and cause, with risk differences

All deaths, then the time of death, the cause, and the adverse events with a fatal outcome. The last column is
the percentage with the new drug minus the percentage with chemotherapy, with its 95% confidence interval. A
plan must say when the treatment phase ends: here it is 3 months after the last dose. The layout joins Table 11.2
of the PHUSE paper on adverse events and Table 8 of the FDA guide. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
fatal = adae[adae["AEOUT"] == "Fatal"]
adsl["DIED"] = adsl["DTHMONTH"].notna()
adsl["AFTER"] = adsl["DTHMONTH"] - adsl["TRTDURM"]
adsl["FATALAE"] = adsl["USUBJID"].isin(fatal["USUBJID"])
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["New drug", "Chemotherapy"]},
    labels={"AEDECOD": "Preferred term"},
)
deaths = (
    safety.table()
    .add_count(rows="All deaths", where={"DIED": True})
    .add_count(
        label="Time of death",
        rows={
            "Death in the treatment phase": {"AFTER": "<=3"},
            "Death in the follow-up": {"AFTER": ">3"},
        },
    )
    .add_count(
        label="Cause of death",
        rows={
            "Death from an adverse event": {"DIED": True, "FATALAE": True},
            "Death from the disease under study": {"DIED": True, "FATALAE": False},
        },
    )
)
events = (
    safety.table(fatal).add_count(rows="Any fatal adverse event").add_count("AEDECOD")
)
(
    ts.concat({"": deaths, "Adverse events with a fatal outcome": events})
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .title("Table 14.3.2.4", "Deaths with risk differences", "Safety population")
    .save(
        "deaths-compared.pdf",
        "deaths-compared.docx",
        "deaths-compared.rtf",
        "deaths-compared.xlsx",
    )
)
