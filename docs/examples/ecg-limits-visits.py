"""ECG: new values above the limits, at each visit and overall

A subject counts if QTcF is above the limit and was not above it at baseline. 100% is the subjects who could
have a new value: not above this limit at baseline, and with an ECG at the visit. So each row has its own copy
of the data, and `denominator_by` names the variable with the row. The layout follows the table on page 26 of the
PHUSE paper WP-038 on studies of the QT interval. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adeg = pd.read_csv("data/adeg.csv")
after = adeg[(adeg["AVISITN"] > 1) & adeg["CHG"].notna()]
after = pd.concat([after.assign(AVISIT="Any visit"), after])
rows = {}
for limit in (450, 480, 500):
    could = after[after["BASE"] <= limit]
    rows[f"New value above {limit} ms"] = could.assign(ABOVE=could["AVAL"] > limit)
for limit in (30, 60):
    rows[f"Increase above {limit} ms"] = after.assign(ABOVE=after["CHG"] > limit)
data = pd.concat([part.assign(LIMIT=name) for name, part in rows.items()])

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    safety.table(
        data,
        row_groups="AVISIT",
        denominator_by="LIMIT",
        levels={
            "AVISIT": ["Any visit", "Week 8", "Week 16", "Week 24"],
            "LIMIT": [*rows],
        },
        labels={"AVISIT": "Visit", "LIMIT": "Limit"},
    )
    .add_count("LIMIT", where={"ABOVE": True}, stats="n/N (%)")
    .add_comparison("p-value", reference="Placebo", tests="fisher")
    .add_footnote(
        "QTcF = QT interval corrected for heart rate by Fridericia's formula."
    )
    .title("Table 14.3.5.10", "QTcF: new values above the limits", "Safety population")
    .save(
        "ecg-limits-visits.pdf",
        "ecg-limits-visits.docx",
        "ecg-limits-visits.rtf",
        "ecg-limits-visits.xlsx",
    )
)
