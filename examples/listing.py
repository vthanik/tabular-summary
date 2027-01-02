"""Listing of adverse events

A listing shows individual records and counts nothing. `.listing()` joins the events with the subjects, so the
treatment is there too. `row_groups` prints each patient only once, in a column at the left.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv").sort_values(["USUBJID", "ASTDY"])
adae["AEREL"] = adae["AEREL"].str.capitalize()
adae["AEOUT"] = adae["AEOUT"].str.capitalize()
adae["AENDY"] = [f"{day:.0f}" if day > 0 else "Ongoing" for day in adae["AENDY"]]
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
(
    safety.listing(
        adae,
        columns=["AEDECOD", "ASTDY", "AENDY", "AEREL", "AEOUT"],
        row_groups=["USUBJID", "TRT01A"],
        where={"AESEV": "SEVERE", "TRTEMFL": "Y"},
        labels={
            "USUBJID": "Patient",
            "TRT01A": "Treatment",
            "AEDECOD": "Adverse event",
            "ASTDY": "First day",
            "AENDY": "Last day",
            "AEREL": "Related",
            "AEOUT": "Outcome",
        },
    )
    .page(width="100%", fontsize=8)
    .page_breaks(keep_together="USUBJID")
    .title("Listing 16.2.7.1", "Severe adverse events", "Safety population")
    .save("listing.pdf", "listing.docx", "listing.rtf", "listing.xlsx")
)
