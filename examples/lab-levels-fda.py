"""Table 20 of the guide

The levels add up: a subject beyond level 3 is also beyond levels 1 and 2. The limits are
those of Table 56 of the guide. Its Table 20 has the kidney tests only, and this one has potassium and ALT too.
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
).theme("fda")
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
            "Level 1 (≥1.5x baseline)": {"AVAL": ">=1.5*BASE"},
            "Level 2 (≥2.0x baseline)": {"AVAL": ">=2*BASE"},
            "Level 3 (≥3.0x baseline)": {"AVAL": ">=3*BASE"},
        },
    )
    .add_count(
        label="Potassium, low (mmol/L)",
        where={"PARAMCD": "K"},
        rows={
            "Level 1 (<3.6)": {"AVAL": "<3.6"},
            "Level 2 (<3.4)": {"AVAL": "<3.4"},
            "Level 3 (<3.0)": {"AVAL": "<3"},
        },
    )
    .add_count(
        label="ALT, high",
        where={"PARAMCD": "ALT"},
        rows={
            "Level 1 (>3x ULN)": {"AVAL": ">3*ANRHI"},
            "Level 2 (>5x ULN)": {"AVAL": ">5*ANRHI"},
            "Level 3 (>10x ULN)": {"AVAL": ">10*ANRHI"},
        },
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .row_labels(header="Parameter")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title(
        "Table 20",
        "Subjects with laboratory values exceeding specified levels, safety population",
    )
    .add_footnote("Subject counts are cumulative for each threshold.")
    .add_footnote("Source: ADSL and ADLB.")
    .add_footnote({"ULN": "upper limit of normal"})
    .save(
        "lab-levels-fda.pdf",
        "lab-levels-fda.docx",
        "lab-levels-fda.rtf",
        "lab-levels-fda.xlsx",
    )
)
