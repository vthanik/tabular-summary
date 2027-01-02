"""Exposure-adjusted incidence by highest grade

For each grade three columns: the subjects with this grade as their highest one, the years on treatment
of all subjects, and the subjects per 100 years. 100% is N. Only events during treatment count, because
the years are years on treatment. `per_subject` chooses the highest grade, for each term again. The data
are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
adsl["DAYS"] = adsl["TRTDURM"] * 30.4375  # a month has 365.25 / 12 days
# Only the events during treatment
last_day = adae["USUBJID"].map(adsl.set_index("USUBJID")["DAYS"])
adae = adae[adae["ASTDY"] <= last_day]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    where={"SAFFL": "Y", "TRT01A": "New drug"},
)
rate = {
    "count": "subjects",
    "time": "DAYS",
    "time_unit": "days",
    "per": "100 years",
    "stats": ["n (%)", "{years:.0f}", "{rate:.1f}"],
}
(
    safety.table(
        adae,
        columns="AETOXGR",
        stats_in_columns=True,
        per_subject={"AETOXGR": "highest"},
        levels={
            "AETOXGR": {"Grade 1": 1, "Grade 2": 2, "Grade 3": 3, "Grade 4-5": ">=4"}
        },
        labels={"AEDECOD": "Preferred term", "AETOXGR": "Highest grade"},
    )
    .add_rate(rows="Any adverse event", **rate)
    .add_rate("AEDECOD", **rate)
    .title(
        "Table 14.3.1.15",
        "Adverse events per 100 years on treatment, by highest grade",
        "Safety population",
        "Treatment: New drug",
    )
    .save(
        "adverse-events-exposure-grade.pdf",
        "adverse-events-exposure-grade.docx",
        "adverse-events-exposure-grade.rtf",
        "adverse-events-exposure-grade.xlsx",
    )
)
