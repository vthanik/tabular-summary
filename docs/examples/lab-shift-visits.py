"""Laboratory shift at each visit, one page for each treatment

The rows show the category at baseline and the columns the category at the visit. `Total` is Low, Normal and High
together. It stands in `levels` as one more category, once for the rows and once for the columns. 100% is the
patients with a value of this test at the visit, so Low, Normal and High of one visit add up to 100.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}, levels={"TRT01A": arms}
)
categories = {
    "Low": "LOW",
    "Normal": "NORMAL",
    "High": "HIGH",
    "Total": ["LOW", "NORMAL", "HIGH"],
}
(
    safety.table(
        adlb,
        columns="ANRIND",
        row_groups=["PARAM", "AVISIT"],
        pages="TRT01A",
        where={
            "PARAMCD": ["ALT", "BILI", "CREAT"],
            "AVISITN": ">1",
            "ANRIND": "not missing",
        },
        denominator_by="AVISIT",
        levels={
            "AVISIT": "AVISITN",
            "BNRIND": categories,
            "ANRIND": categories,
        },
        labels={
            "TRT01A": "Treatment",
            "PARAM": "Test",
            "AVISIT": "Visit",
            "BNRIND": "Baseline",
            "ANRIND": "At the visit",
        },
        count_stats="n/N (%)",
        layout="tabular",
    )
    .add_count("BNRIND")
    .page_breaks(keep_together="PARAM")
    .title(
        "Table 14.3.4.12",
        "Laboratory shift from baseline at each visit",
        "Safety population",
    )
    .save(
        "lab-shift-visits.pdf",
        "lab-shift-visits.docx",
        "lab-shift-visits.rtf",
        "lab-shift-visits.xlsx",
    )
)
