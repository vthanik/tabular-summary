"""Table 18 of the guide

First the event of interest with its terms, then its highest grade, then the serious events.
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
    safety.table(adae, where={"AESI": "Immune-mediated"})
    .add_count("AEDECOD", rows="Immune-mediated adverse event")
    .add_count("AETOXGR", label="Maximum severity", per_subject={"AETOXGR": "highest"})
    .add_count(
        rows={
            "SAE": {"AESER": "Y"},
            "Resulting in treatment discontinuation": {"AEACN": "Drug withdrawn"},
        }
    )
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .row_labels(header="AE of interest assessment")
    .column_headers({"difference (ci)": "Risk difference\n% (95% CI)"})
    .title("Table 18", "Immune-mediated adverse events, safety population")
    .add_footnote("Source: ADSL and ADAE.")
    .add_footnote({"AE": "adverse event", "SAE": "serious adverse event"})
    .save(
        "adverse-events-interest-difference-fda.pdf",
        "adverse-events-interest-difference-fda.docx",
        "adverse-events-interest-difference-fda.rtf",
        "adverse-events-interest-difference-fda.xlsx",
    )
)
