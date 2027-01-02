"""Frequencies with cumulative percentages

The frequency of each category, the most frequent first, with the same four statistics as PROC FREQ in SAS.
`stats_in_columns=True` puts them beside each other. 100% is the subjects with a value, and `levels` sets the
order and combines the rare reasons.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
safety = ts.subject_data(adsl, id="USUBJID", where={"SAFFL": "Y"})
stats = ["n", "%", "cumulative n", "cumulative %"]
(
    safety.table(
        stats_in_columns=True,
        denominator="with_value",
        levels={
            "RACE": {
                "White": "White",
                "Black or African American": "Black or African American",
                "Other": "American Indian or Alaska Native",
            },
            "DCSREAS": {
                "Adverse event": "Adverse event",
                "Withdrawal by subject": "Withdrawal by subject",
                "Study terminated by sponsor": "Study terminated by sponsor",
                "Protocol violation": "Protocol violation",
                "Other": [
                    "Lack of efficacy",
                    "Death",
                    "Physician decision",
                    "Lost to follow-up",
                ],
            },
        },
        labels={"RACE": "Race", "DCSREAS": "Reason for discontinuation"},
    )
    .add_count("RACE", "DCSREAS", stats=stats)
    .title("Table 14.1.11", "Race and reason for discontinuation", "Safety population")
    .save("frequency.pdf", "frequency.docx", "frequency.rtf", "frequency.xlsx")
)
