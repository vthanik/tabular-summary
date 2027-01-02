"""Liver findings: adverse events, laboratory tests, or both

Four rows give a first look at the liver safety of a drug. pandas gives each patient a Y or N for an adverse
event of the liver, and for a test above its limit. 100% is all patients of the treatment. The second
`add_comparison` compares the two doses with each other. The layout follows Table 1 of the PHUSE paper WP-091 on
liver safety.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adlbhy = pd.read_csv("data/adlbhy.csv")
# A short list for this example. Use the SMQ or the medical query of your plan.
terms = ["Hyperbilirubinaemia", "Blood alkaline phosphatase increased"]
events = adae[(adae["TRTEMFL"] == "Y") & adae["AEDECOD"].isin(terms)]
# R2ANRHI is the value divided by the upper limit of normal
limits = adlbhy["PARAMCD"].map({"ALT": 3, "AST": 3, "BILI": 2, "ALKPH": 2})
tests = adlbhy[adlbhy["R2ANRHI"] > limits]
adsl["EVENT"] = adsl["USUBJID"].isin(events["USUBJID"]).map({True: "Y", False: "N"})
adsl["TEST"] = adsl["USUBJID"].isin(tests["USUBJID"]).map({True: "Y", False: "N"})
adsl["ANY"] = (adsl[["EVENT", "TEST"]] == "Y").any(axis=1).map({True: "Y", False: "N"})

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    safety.table()
    .add_count(
        rows={
            "Any liver finding": {"ANY": "Y"},
            "Any adverse event of the liver": {"EVENT": "Y"},
            "Any liver test above its limit": {"TEST": "Y"},
            "Both an adverse event and a test": {"EVENT": "Y", "TEST": "Y"},
        }
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .add_comparison(
        "difference (ci)",
        reference="Xanomeline Low Dose",
        groups="Xanomeline High Dose",
    )
    .add_footnote(
        "Limits: ALT and AST above 3 x ULN, bilirubin and alkaline phosphatase above 2 x ULN."
    )
    .add_footnote({"ULN": "upper limit of normal"})
    .title("Table 14.3.4.27", "Overview of liver findings", "Safety population")
    .save(
        "liver-overview.pdf",
        "liver-overview.docx",
        "liver-overview.rtf",
        "liver-overview.xlsx",
    )
)
