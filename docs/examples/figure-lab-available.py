"""Figure: Patients with and without a laboratory result at each visit

The height of a bar is the percentage of patients who were still on treatment on the planned day of the visit, or who
have a result of this visit. The light part has an ALT result, and the dark part has none. Many missing results at a
visit make its mean less reliable. Use the end of the study in place of the last dose if your plan asks for it.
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
)
# One row for each patient and planned visit: still on treatment, or with a result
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
).y_axis(label="Patients at the visit (%)", limits=(0, 100))

(
    tr.Report(figure)
    .title("Figure 14.3.4.3", "ALT results at each visit", "Safety population")
    .save(
        "figure-lab-available.pdf",
        "figure-lab-available.docx",
        "figure-lab-available.rtf",
        "figure-lab-available.xlsx",
    )
)
