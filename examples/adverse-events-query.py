"""Adverse events of a query, narrow and broad terms

A standardised MedDRA query (SMQ) is a list of preferred terms for one medical topic. Its narrow terms fit the
topic closely, and its broad terms may belong to it. The patients with any of the terms stand first, then the
narrow terms and the broad terms. The layout follows Table 11.10 of the PHUSE paper on adverse events. We made up
the two lists in this program: use the lists of your MedDRA version.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
scopes = {
    "Narrow terms": ["Rash", "Rash pruritic", "Urticaria", "Drug eruption"],
    "Broad terms": ["Erythema", "Pruritus", "Skin irritation", "Blister"],
}
scope_of = {term: scope for scope, terms in scopes.items() for term in terms}
adae["SCOPE"] = adae["AEDECOD"].map(scope_of)
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": arms},
)
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y", "SCOPE": list(scopes)},
        levels={"SCOPE": list(scopes)},
        labels={"AEDECOD": "Preferred term"},
    )
    .add_count(
        rows={
            "Any narrow term": {"SCOPE": "Narrow terms"},
            "Any narrow or broad term": {},
        }
    )
    .add_count("AEDECOD", row_groups="SCOPE", sort="frequency")
    .add_comparison("difference (ci)", reference="Placebo")
    .title("Table 14.3.1.48", "Adverse events of the skin query", "Safety population")
    .save(
        "adverse-events-query.pdf",
        "adverse-events-query.docx",
        "adverse-events-query.rtf",
        "adverse-events-query.xlsx",
    )
)
