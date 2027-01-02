"""Figure 5 of the guide

The subjects who remain at each visit, with and without a result. A subject remains if the last dose was on the planned
day of the visit or later, or if there is a result of this visit. The guide also has a bar for baseline, where nobody is
missing here, and it prints the numbers below the figure.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
).theme("fda")
# One row for each subject and planned visit: still on treatment, or with a result
planned = pd.DataFrame(
    {"AVISIT": ["Week 8", "Week 16", "Week 24"], "DAY": [56, 112, 168]}
)
visits = adsl[["USUBJID", "TRTDURD"]].merge(planned, how="cross")
tested = adlb.loc[
    (adlb["PARAMCD"] == "ALT") & adlb["AVAL"].notna(), ["USUBJID", "AVISIT"]
]
visits = visits.merge(tested, how="left", indicator="FOUND")
found = visits["FOUND"] == "both"
visits["RESULT"] = found.map({True: "Yes", False: "No"})
visits = visits[found | (visits["TRTDURD"] >= visits["DAY"])]

figure = safety.plot.bars(
    visits,
    "AVISIT",
    stack="RESULT",
    panels="TRT01A",
    levels={"AVISIT": list(planned["AVISIT"]), "RESULT": ["Yes", "No"]},
    labels={"AVISIT": "Visit", "RESULT": "ALT result"},
).y_axis(label="Subjects remaining (%)", limits=(0, 100))
(
    tr.Report(figure)
    .title(
        "Figure 5",
        "Proportion of subjects remaining at each visit by availability of ALT results, "
        "safety population",
    )
    .add_footnote("Source: ADSL and ADLB.")
    .save(
        "figure-lab-available-fda.pdf",
        "figure-lab-available-fda.docx",
        "figure-lab-available-fda.rtf",
        "figure-lab-available-fda.xlsx",
    )
)
