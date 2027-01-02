"""Laboratory: change to low, normal or high

Compared with the normal range, a value can become low, become high, or stay as it was (or come back to
normal). 100% is the patients of the row, those with a value at the visit. The variable `CHANGE` is made from the
category at baseline and the category at the visit.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
same = adlb["ANRIND"] == adlb["BNRIND"]
adlb["CHANGE"] = adlb["ANRIND"].mask(same | (adlb["ANRIND"] == "NORMAL"), "SAME")
(
    safety.table(
        adlb,
        columns="CHANGE",
        row_groups=["PARAM", "AVISIT"],
        where={
            "PARAMCD": ["ALT", "BILI", "CREAT"],
            "AVISITN": ">1",
            "CHANGE": "not missing",
        },
        denominator="row_total",
        levels={
            "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
            "AVISIT": "AVISITN",
            "CHANGE": {
                "To low": "LOW",
                "To normal or no change": "SAME",
                "To high": "HIGH",
            },
        },
        labels={
            "TRT01A": "Treatment",
            "PARAM": "Test",
            "AVISIT": "Visit",
            "CHANGE": "Change from baseline",
        },
        count_stats="n/N (%)",
        layout="tabular",
    )
    .add_count("TRT01A")
    .column_headers(n=False)
    .page_breaks(keep_together="PARAM")
    .title(
        "Table 14.3.4.10",
        "Laboratory: change against the normal range",
        "Safety population",
    )
    .save(
        "lab-change-range.pdf",
        "lab-change-range.docx",
        "lab-change-range.rtf",
        "lab-change-range.xlsx",
    )
)
