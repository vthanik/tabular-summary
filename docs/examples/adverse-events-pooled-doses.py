"""Adverse events of each dose and of all doses together

Each dose is compared with placebo, and so are both doses together. `levels` makes the group "Any dose", and
`groups` names the columns to compare. The term that is most frequent with any dose stands first. `page` makes the
letters and the margins smaller, so that all columns fit on one page. The layout follows Table 11.3 of the
PHUSE paper on adverse events.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": {
            "Xanomeline Low Dose": "Xanomeline Low Dose",
            "Xanomeline High Dose": "Xanomeline High Dose",
            "Placebo": "Placebo",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
    labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
)
(
    safety.table(adae, where={"TRTEMFL": "Y"})
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="10%", sort_by="Any dose")
    .add_comparison(
        "difference (ci)",
        reference="Placebo",
        groups=["Xanomeline Low Dose", "Xanomeline High Dose", "Any dose"],
    )
    .page(fontsize=8, margins=0.75)
    .row_labels(width=1.9)
    .title(
        "Table 14.3.1.47",
        "Adverse events in at least 10% of a group, each dose and all doses",
        "Safety population",
    )
    .save(
        "adverse-events-pooled-doses.pdf",
        "adverse-events-pooled-doses.docx",
        "adverse-events-pooled-doses.rtf",
        "adverse-events-pooled-doses.xlsx",
    )
)
