"""Table 35 of the guide

Each treatment has the subjects with a value and the mean change from baseline, and the last column compares the
changes. The guide also prints a row for baseline, the mean at each visit and the percentage of subjects with a value. The
usual layout above has the baseline and the means.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
    labels={
        "PARAM": "Parameter",
        "AVISIT": "Study visit",
        "CHG": "Change from baseline",
    },
).theme("fda")
(
    safety.table(
        adlb,
        columns="TRT01A",
        stats_in_columns=True,
        row_groups=["PARAM", "AVISIT"],
        where={"AVISITN": ">1"},
        levels={"AVISIT": "AVISITN"},
        layout="tabular",
    )
    .add_summary("CHG", stats=["n", "mean"])
    .add_comparison("difference (ci)", reference="Placebo")
    .stat_labels({"mean": "Mean change"})
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Difference in\nmean change\n(95% CI)",
        }
    )
    .title(
        "Table 35",
        "Mean change from baseline for laboratory data over time, safety population",
    )
    .add_footnote("Source: ADSL and ADLB.")
    .save(
        "lab-by-visit-fda.pdf",
        "lab-by-visit-fda.docx",
        "lab-by-visit-fda.rtf",
        "lab-by-visit-fda.xlsx",
    )
)
