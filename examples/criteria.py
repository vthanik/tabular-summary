"""Inclusion and exclusion criteria not met

The first row counts the patients with any criterion, and a block for each kind of criterion follows. A
patient can have several criteria and counts once in each row. 100% is N, all screened patients of the
column. Those who were not randomized have a column of their own. The criteria that were not met are
simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adscreen = pd.read_csv("data/adscreen.csv")
adie = pd.read_csv("data/adie.csv")  # one row for each criterion that was not met
# Patients who were not randomized are not in adsl
everybody = adscreen[["USUBJID"]].merge(adsl, how="left")
everybody["TRT01P"] = everybody["TRT01P"].fillna("Not randomized")
screened = ts.subject_data(
    everybody,
    id="USUBJID",
    by="TRT01P",
    levels={
        "TRT01P": [
            "Not randomized",
            "Placebo",
            "Xanomeline Low Dose",
            "Xanomeline High Dose",
        ]
    },
)
(
    screened.table(
        adie,
        total=True,
        levels={"IECAT": ["Inclusion criterion not met", "Exclusion criterion met"]},
    )
    .add_count(rows="Any criterion")
    .add_count("IETEST", row_groups="IECAT", label=False, sort="frequency")
    .title(
        "Table 14.1.5.1",
        "Inclusion and exclusion criteria not met",
        "All screened patients",
    )
    .save("criteria.pdf", "criteria.docx", "criteria.rtf", "criteria.xlsx")
)
