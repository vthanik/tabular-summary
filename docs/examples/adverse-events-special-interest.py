"""Adverse events of special interest, with confidence intervals

Three levels of rows: category, system organ class and preferred term. `inside` lists the two outer
ones, the outermost first. Beside each percentage stands its exact 95% confidence interval. 100% is N.
The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
blood = adae["AEBODSYS"].str.startswith("Blood")
adae["CATEGORY"] = adae["AESI"].mask(blood, "Low blood count")
(
    safety.table(
        adae,
        columns="TRT01A",
        stats_in_columns=True,
        where={"CATEGORY": ["Immune-mediated", "Low blood count"]},
        labels={
            "CATEGORY": "Category",
            "AEBODSYS": "System organ class",
            "AEDECOD": "Preferred term",
        },
        count_stats=["n (%)", "exact ci"],
    )
    .add_count(rows="Any event of special interest")
    .add_count("AEDECOD", inside=["CATEGORY", "AEBODSYS"], sort="frequency")
    .title("Table 14.3.1.16", "Adverse events of special interest", "Safety population")
    .save(
        "adverse-events-special-interest.pdf",
        "adverse-events-special-interest.docx",
        "adverse-events-special-interest.rtf",
        "adverse-events-special-interest.xlsx",
    )
)
