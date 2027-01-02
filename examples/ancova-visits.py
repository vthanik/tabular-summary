"""Change from baseline by visit, with adjusted means (ANCOVA)

At each visit: the statistics of the change from baseline, and its adjusted mean in an analysis of
covariance (ANCOVA) with the baseline score and the site group. Each dose is compared with placebo. Each
visit has its own model. A comparison needs the treatments in the columns, so the statistics are rows.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
visits = ["Week 8", "Week 16", "Week 24"]
efficacy = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"EFFFL": "Y"}, levels={"TRT01P": arms}
)
(
    efficacy.table(
        adqs,
        row_groups="AVISIT",
        where={"AVISIT": visits},
        levels={"AVISIT": visits},
        labels={
            "CHG": "Change from baseline",
            "AVISIT": "Visit",
            "BASE": "baseline score",
            "SITEGR1": "site group",
        },
    )
    .add_summary("CHG", stats=["n", "mean", "sd", "median"])
    .add_comparison(
        "adjusted mean (se)",
        "difference (ci)",
        "p-value",
        reference="Placebo",
        covariates=["BASE", "SITEGR1"],
    )
    .title("Table 14.2.5", "ADAS-Cog (11): change from baseline", "Efficacy population")
    .save(
        "ancova-visits.pdf",
        "ancova-visits.docx",
        "ancova-visits.rtf",
        "ancova-visits.xlsx",
    )
)
