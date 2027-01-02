"""Narrow and broad terms beside each other, with risk differences

Two blocks of columns: the events with a narrow term of the topic, and the events with a narrow or a broad term.
An event with a narrow term belongs to both blocks, so it gets a second row in the data. The risk difference is
calculated in each block. The layout follows Table 17 of the FDA guide, where the topics are the OCMQs of the FDA.
We made up the topics and the terms in this program.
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
scopes = {"Narrow terms": narrow, "Narrow and broad terms": broad}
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
)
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
    .title(
        "Table 14.3.1.50",
        "Adverse events by topic, narrow and broad terms",
        "Safety population",
    )
    .save(
        "adverse-events-narrow-broad.pdf",
        "adverse-events-narrow-broad.docx",
        "adverse-events-narrow-broad.rtf",
        "adverse-events-narrow-broad.xlsx",
    )
)
