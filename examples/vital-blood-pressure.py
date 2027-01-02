"""Blood pressure: highest value by category, and low values

The first two blocks use the highest value of each patient after baseline. A patient with 165 mmHg counts in
the rows for 90, 120, 140 and 160, so the rows do not add up. The last block counts the patients with a low
value at any visit after baseline. 100% is the patients with a value after baseline.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
)
after = advs[advs["AVISITN"] > 1]
highest = after.groupby(["USUBJID", "PARAMCD"], as_index=False)["AVAL"].max()

(
    safety.table(highest, denominator="with_record", count_stats="n/N (%)")
    .add_count(
        label="Highest systolic value (mmHg)",
        where={"PARAMCD": "SYSBP"},
        rows={
            "Below 90": {"AVAL": "<90"},
            "90 or higher": {"AVAL": ">=90"},
            "120 or higher": {"AVAL": ">=120"},
            "140 or higher": {"AVAL": ">=140"},
            "160 or higher": {"AVAL": ">=160"},
            "180 or higher": {"AVAL": ">=180"},
        },
    )
    .add_count(
        label="Highest diastolic value (mmHg)",
        where={"PARAMCD": "DIABP"},
        rows={
            "Below 60": {"AVAL": "<60"},
            "60 or higher": {"AVAL": ">=60"},
            "80 or higher": {"AVAL": ">=80"},
            "90 or higher": {"AVAL": ">=90"},
            "110 or higher": {"AVAL": ">=110"},
            "120 or higher": {"AVAL": ">=120"},
        },
    )
    .add_count(
        label="Any low value (mmHg)",
        data=after,
        rows={
            "Systolic below 90": {"PARAMCD": "SYSBP", "AVAL": "<90"},
            "Diastolic below 60": {"PARAMCD": "DIABP", "AVAL": "<60"},
        },
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .title("Table 14.3.5.21", "Blood pressure after baseline", "Safety population")
    .save(
        "vital-blood-pressure.pdf",
        "vital-blood-pressure.docx",
        "vital-blood-pressure.rtf",
        "vital-blood-pressure.xlsx",
    )
)
