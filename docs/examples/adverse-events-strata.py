"""Adverse events of several studies, risk difference by study

If the ratio of drug to placebo differs between studies, the simple percentages of all patients can mislead.
`strata` compares the treatments within each study and then joins the results (Mantel-Haenszel). Our data have one
study, so the stage of the disease stands in the place of the study. With your data, write `strata=["STUDYID"]`. The
layout follows Table 12.4 of the PHUSE paper on adverse events, but without percentages that are adjusted for the
size of the studies. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["New drug", "Chemotherapy"]},
    labels={"AEDECOD": "Preferred term", "STAGE": "stage of the disease"},
)
(
    safety.table(adae)
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", at_least="5%", sort_by="New drug")
    .add_comparison("difference (ci)", reference="Chemotherapy", strata=["STAGE"])
    .title(
        "Table 14.3.1.56",
        "Common adverse events, with a stratified risk difference",
        "Safety population",
    )
    .save(
        "adverse-events-strata.pdf",
        "adverse-events-strata.docx",
        "adverse-events-strata.rtf",
        "adverse-events-strata.xlsx",
    )
)
