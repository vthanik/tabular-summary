"""Tables 36 to 38 of the guide

The guide has three tables. Here they stand below each other.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
after = advs[advs["AVISITN"] > 1]
highest = after.groupby(["USUBJID", "PARAMCD"], as_index=False)["AVAL"].max()
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table(highest, denominator="with_record", count_stats="n/N (%)")
    .add_count(
        label="Maximum systolic blood pressure (mm Hg)",
        where={"PARAMCD": "SYSBP"},
        rows={
            "<90": {"AVAL": "<90"},
            "≥90": {"AVAL": ">=90"},
            "≥120": {"AVAL": ">=120"},
            "≥140": {"AVAL": ">=140"},
            "≥160": {"AVAL": ">=160"},
            "≥180": {"AVAL": ">=180"},
        },
    )
    .add_count(
        label="Maximum diastolic blood pressure (mm Hg)",
        where={"PARAMCD": "DIABP"},
        rows={
            "<60": {"AVAL": "<60"},
            "≥60": {"AVAL": ">=60"},
            "≥80": {"AVAL": ">=80"},
            "≥90": {"AVAL": ">=90"},
            "≥110": {"AVAL": ">=110"},
            "≥120": {"AVAL": ">=120"},
        },
    )
    .add_count(
        label="Any low blood pressure (mm Hg)",
        data=after,
        rows={
            "SBP <90": {"PARAMCD": "SYSBP", "AVAL": "<90"},
            "DBP <60": {"PARAMCD": "DIABP", "AVAL": "<60"},
        },
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .row_labels(header="Blood pressure")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title("Table 36", "Subjects by category of blood pressure, safety population")
    .add_footnote("Subject counts are cumulative for each threshold.")
    .add_footnote("Source: ADSL and ADVS.")
    .add_footnote({"DBP": "diastolic blood pressure", "SBP": "systolic blood pressure"})
    .save(
        "vital-blood-pressure-fda.pdf",
        "vital-blood-pressure-fda.docx",
        "vital-blood-pressure-fda.rtf",
        "vital-blood-pressure-fda.xlsx",
    )
)
