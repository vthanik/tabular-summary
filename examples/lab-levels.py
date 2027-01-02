"""Laboratory values beyond three levels, with risk differences

The patients with a value beyond each level at any visit after baseline. A patient beyond level 3 is also
beyond levels 1 and 2, so the rows do not add up. A limit can be a value, a multiple of the baseline, or a
multiple of the upper limit of normal (ULN). 100% is the patients with a value of this test after baseline.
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
)
(
    safety.table(
        adlb,
        where={"AVISITN": ">1", "AVAL": "not missing"},
        denominator="with_record",
        count_stats="n/N (%)",
    )
    .add_count(
        label="Creatinine, high",
        where={"PARAMCD": "CREAT"},
        rows={
            "Level 1 (at least 1.5 x baseline)": {"AVAL": ">=1.5*BASE"},
            "Level 2 (at least 2 x baseline)": {"AVAL": ">=2*BASE"},
            "Level 3 (at least 3 x baseline)": {"AVAL": ">=3*BASE"},
        },
    )
    .add_count(
        label="Potassium, low (mmol/L)",
        where={"PARAMCD": "K"},
        rows={
            "Level 1 (below 3.6)": {"AVAL": "<3.6"},
            "Level 2 (below 3.4)": {"AVAL": "<3.4"},
            "Level 3 (below 3.0)": {"AVAL": "<3"},
        },
    )
    .add_count(
        label="Potassium, high (mmol/L)",
        where={"PARAMCD": "K"},
        rows={
            "Level 1 (above 5.5)": {"AVAL": ">5.5"},
            "Level 2 (above 6.0)": {"AVAL": ">6"},
            "Level 3 (above 6.5)": {"AVAL": ">6.5"},
        },
    )
    .add_count(
        label="ALT, high",
        where={"PARAMCD": "ALT"},
        rows={
            "Level 1 (above 3 x ULN)": {"AVAL": ">3*ANRHI"},
            "Level 2 (above 5 x ULN)": {"AVAL": ">5*ANRHI"},
            "Level 3 (above 10 x ULN)": {"AVAL": ">10*ANRHI"},
        },
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .add_footnote({"ULN": "upper limit of normal"})
    .title("Table 14.3.4.21", "Laboratory values beyond limits", "Safety population")
    .save("lab-levels.pdf", "lab-levels.docx", "lab-levels.rtf", "lab-levels.xlsx")
)
