"""Exposure: dose, duration and patient-years

Days on treatment as a number and in classes, the total dose, the average daily dose, and the sum of the
patient-years. `levels` makes the classes, and `add_summary` still uses the days themselves. 100% is the
patients with a known duration.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adsl = adsl[adsl["TRTDURD"].notna()]  # one patient has no end date
adsl["YEARS"] = adsl["TRTDURD"] / 365.25
# In the high dose group, the first two weeks and all days after week 24 have 54 mg,
# the others 81 mg.
adsl["DAILY"] = 54.0
high = adsl["TRT01A"] == "Xanomeline High Dose"
days = adsl["TRTDURD"]
at_81 = days.clip(upper=168) - days.clip(upper=14)
adsl.loc[high, "DAILY"] = 54 + 27 * at_81[high] / days[high]
adsl["TOTALDOSE"] = adsl["DAILY"] * days
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    treated.table(
        levels={
            "TRTDURD": {
                "Less than 4 weeks": "<28",
                "4 weeks to less than 12 weeks": ">=28, <84",
                "12 weeks to less than 24 weeks": ">=84, <168",
                "24 weeks or more": ">=168",
            }
        },
        labels={
            "TRTDURD": "Days on treatment",
            "TOTALDOSE": "Total dose (mg)",
            "DAILY": "Average daily dose (mg)",
            "YEARS": "Patient-years",
        },
    )
    .add_summary("TRTDURD")
    .add_count("TRTDURD")
    .add_summary("TOTALDOSE", "DAILY")
    .add_summary("YEARS", stats="sum")
    .precision(".0f", rows="Total dose (mg)")
    .precision(".1f", rows="Average daily dose (mg)")
    .precision(".1f", rows="Patient-years")
    .add_footnote(
        "One patient of the low dose group without an end date is not included."
    )
    .title("Table 14.1.8.1", "Exposure to the study drug", "Treated patients")
    .save(
        "exposure-dose.pdf",
        "exposure-dose.docx",
        "exposure-dose.rtf",
        "exposure-dose.xlsx",
    )
)
