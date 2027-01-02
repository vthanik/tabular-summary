"""Overview of adverse events by age, in columns

Only the patients who took the drug, both doses together. Each column is one age group, and each row one kind of
adverse event. A difference between the columns does not show an effect of the drug, because there is no placebo
in this table. European regulators often ask for it. The layout follows Table 12.12 of the PHUSE paper on adverse
events.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="AGE",
    where={"SAFFL": "Y", "TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
    levels={
        "AGE": {
            "Below 65 years": "<65",
            "65 to 74 years": ">=65, <75",
            "75 to 84 years": ">=75, <85",
            "85 years or older": ">=85",
        }
    },
)
(
    treated.table(adae, where={"TRTEMFL": "Y"})
    .add_count(
        rows={
            "Any adverse event": {},
            "Any severe adverse event": {"AESEV": "SEVERE"},
            "Any serious adverse event": {"AESER": "Y"},
            "Any adverse event leading to death": {"AEOUT": "FATAL"},
        }
    )
    .add_count(
        label="Events of interest",
        rows={
            "Any fall or fracture": {
                "AEDECOD": ["Fall", "Hip fracture", "Facial bones fracture"]
            },
            "Any of: cardiac disorders": {"AEBODSYS": "Cardiac disorders"},
            "Any of: infections and infestations": {
                "AEBODSYS": "Infections and infestations"
            },
            "Any of: nervous system disorders": {
                "AEBODSYS": "Nervous system disorders"
            },
            "Any of: psychiatric disorders": {"AEBODSYS": "Psychiatric disorders"},
            "Any of: vascular disorders": {"AEBODSYS": "Vascular disorders"},
        },
    )
    .title(
        "Table 14.3.1.51",
        "Overview of adverse events by age",
        "Patients who took the drug",
    )
    .save(
        "adverse-events-age-columns.pdf",
        "adverse-events-age-columns.docx",
        "adverse-events-age-columns.rtf",
        "adverse-events-age-columns.xlsx",
    )
)
