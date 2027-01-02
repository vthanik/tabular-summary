"""Table 7 of the guide

A subject can be in several rows, but has only one highest grade. If your data have a variable for
each reason why an event was serious, add a row for each.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
arms = ["New drug", "Chemotherapy"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": arms,
        "AETOXGR": {f"Grade {grade}": grade for grade in range(1, 6)},
    },
).theme("fda")
(
    safety.table(adae)
    .add_count(
        rows={
            "SAE": {"AESER": "Y"},
            "SAE with an outcome of death": {"AESER": "Y", "AEOUT": "Fatal"},
        }
    )
    .add_count(
        rows={
            "AE leading to permanent discontinuation": {"AEACN": "Drug withdrawn"},
            "AE leading to interruption": {"AEACN": "Drug interrupted"},
            "AE leading to dose reduction": {"AEACN": "Dose reduced"},
        }
    )
    .add_count("AETOXGR", rows="Any AE", per_subject={"AETOXGR": "highest"})
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .row_labels(header="Adverse event category")
    .column_headers({"difference (ci)": "Risk difference\n% (95% CI)"})
    .title("Table 7", "Overview of adverse events, safety population")
    .add_footnote("Source: ADSL and ADAE.")
    .add_footnote({"AE": "adverse event", "SAE": "serious adverse event"})
    .save(
        "adverse-events-overview-difference-fda.pdf",
        "adverse-events-overview-difference-fda.docx",
        "adverse-events-overview-difference-fda.rtf",
        "adverse-events-overview-difference-fda.xlsx",
    )
)
