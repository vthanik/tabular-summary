"""Table 17 of the guide

The guide has the OCMQs of the FDA in the rows, below their organ systems. We made up the topics and the terms in this
program, so the rows are our topics.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
narrow = {
    "Rash": "Rash",
    "Rash pruritic": "Rash",
    "Urticaria": "Rash",
    "Dizziness": "Dizziness",
    "Vertigo": "Dizziness",
    "Sinus bradycardia": "Slow heart rate",
    "Bradycardia": "Slow heart rate",
}
broad = narrow | {
    "Erythema": "Rash",
    "Blister": "Rash",
    "Syncope": "Dizziness",
    "Balance disorder": "Dizziness",
    "Atrioventricular block first degree": "Slow heart rate",
    "Atrioventricular block second degree": "Slow heart rate",
}
scopes = {"Narrow terms": narrow, "Broad terms": broad}
events = pd.concat(
    adae.assign(SCOPE=scope, TOPIC=adae["AEDECOD"].map(terms))
    for scope, terms in scopes.items()
)
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table(
        events[events["TOPIC"].notna()],
        columns=["SCOPE", "TRT01A"],
        where={"TRTEMFL": "Y"},
        per_subject={"SCOPE": "each"},
        levels={"SCOPE": list(scopes)},
        labels={"TOPIC": "Topic"},
    )
    .add_count("TOPIC")
    .add_comparison("difference (ci)", reference="Placebo")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title("Table 17", "Subjects with adverse events by topic, safety population")
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "adverse-events-narrow-broad-fda.pdf",
        "adverse-events-narrow-broad-fda.docx",
        "adverse-events-narrow-broad-fda.rtf",
        "adverse-events-narrow-broad-fda.xlsx",
    )
)
