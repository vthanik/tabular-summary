"""Table 39 of the guide

The guide lists the events that led to stopping the treatment. Our adverse events have no variable with the action
taken, so this table has the severe events.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv").sort_values(["USUBJID", "ASTDY"])
adae["AESEV"] = adae["AESEV"].str.capitalize()
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A").theme("fda")
(
    safety.listing(
        adae,
        columns=[
            *("TRT01A", "USUBJID", "AGE", "SEX", "ASTDY"),
            *("TRTDURD", "AEDECOD", "AESER", "AESEV"),
        ],
        where={"AESEV": "Severe", "TRTEMFL": "Y"},
        labels={
            "TRT01A": "Treatment arm",
            "USUBJID": "Unique subject\nidentifier",
            "AGE": "Age",
            "SEX": "Sex",
            "ASTDY": "AE day\nof onset",
            "TRTDURD": "Study day of\nlast study drug",
            "AEDECOD": "MedDRA PT",
            "AESER": "Serious",
            "AESEV": "Severity",
        },
    )
    .title(
        "Table 39", "Listing of subjects with severe adverse events, safety population"
    )
    .add_footnote("Source: ADSL and ADAE.")
    .add_footnote({"AE": "adverse event", "PT": "preferred term"})
    .save(
        "listing-fda.pdf",
        "listing-fda.docx",
        "listing-fda.rtf",
        "listing-fda.xlsx",
    )
)
