"""Change from baseline at week 24 (ANCOVA)

A primary endpoint of the public CDISC pilot study: a cognitive score, where a lower value is better.
The analysis of covariance (ANCOVA) compares each dose with placebo as if all patients had the same
score at baseline and came from the same mix of sites. N is the efficacy population with the planned
treatment.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
efficacy = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"EFFFL": "Y"}, levels={"TRT01P": arms}
)
(
    efficacy.table(
        adqs,
        where={"AVISIT": "Week 24"},
        labels={
            "CHG": "Change from baseline",
            "BASE": "baseline score",
            "SITEGR1": "site group",
        },
    )
    .add_summary("CHG", stats=["n", "mean (sd)"])
    .add_comparison(
        "adjusted mean (se)",
        "difference (ci)",
        "p-value",
        reference="Placebo",
        covariates=["BASE", "SITEGR1"],
    )
    .title(
        "Table 14.2.4",
        "ADAS-Cog (11): change from baseline at week 24",
        "Efficacy population",
    )
    .save("ancova.pdf", "ancova.docx", "ancova.rtf", "ancova.xlsx")
)
