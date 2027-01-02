"""Exposure-adjusted incidence with rate differences

Each cell has the patients with the event and the rate per 100 patient-years at risk. The last column is the
rate with the high dose minus the rate with placebo, with its 95% confidence interval. The largest rate
difference stands first: the first table gives the order, and `levels` uses it in the second one.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
    labels={"AEDECOD": "Preferred term", "TRTDURD": "time on treatment"},
)


def compared(levels=None, at_least=None):
    return (
        safety.table(adae, where={"TRTEMFL": "Y"}, levels=levels)
        .add_rate(
            "AEDECOD",
            count="subjects",
            time="TRTDURD",
            time_unit="days",
            until="ASTDY",
            per="100 years",
            stats="{n} ({rate:.1f})",
            at_least=at_least,
        )
        .add_comparison("rate difference (ci)", reference="Placebo")
        .precision(difference=".1f")
    )


numbers = compared().numbers
largest = numbers[numbers["statistic"] == "rate difference"].sort_values(
    "value", ascending=False, kind="stable"
)
(
    compared({"AEDECOD": list(largest["level"])}, at_least="8%")
    .title(
        "Table 14.3.1.46",
        "Adverse events per 100 patient-years, by rate difference",
        "Safety population",
    )
    .save(
        "adverse-events-rate-difference.pdf",
        "adverse-events-rate-difference.docx",
        "adverse-events-rate-difference.rtf",
        "adverse-events-rate-difference.xlsx",
    )
)
