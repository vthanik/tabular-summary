"""Listing of adverse events with several variables in one column

All adverse events of the patients who had a serious one. A list inside `columns` or `row_groups` is one column: its
variables stand below each other, in the cells and in the label. So 14 variables have room in six columns. The patient
prints once, and again at the top of each new page. A slash shows where a value ends, also on two lines. Each variable
is still one of its own for the later steps: `.cells(columns="AENDY", ...)` changes only the last day.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv").sort_values(["USUBJID", "ASTDY"])
adae["DURATION"] = adae["AENDY"] - adae["ASTDY"] + 1
serious = adae.loc[adae["AESER"] == "Y", "USUBJID"]
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
(
    safety.listing(
        adae[adae["USUBJID"].isin(serious)],
        row_groups=[["USUBJID", "TRT01A"], ["AGE", "SEX", "RACE"]],
        columns=[
            ["AEBODSYS", "AEDECOD"],
            ["ASTDY", "AENDY", "DURATION"],
            ["AESEV", "AESER"],
            ["AEREL", "AEOUT"],
        ],
        labels={
            "USUBJID": "Patient",
            "TRT01A": "Treatment",
            "AGE": "Age",
            "SEX": "Sex",
            "RACE": "Race",
            "AEBODSYS": "System organ class",
            "AEDECOD": "Preferred term",
            "ASTDY": "First day",
            "AENDY": "Last day",
            "DURATION": "Days",
            "AESEV": "Severity",
            "AESER": "Serious",
            "AEREL": "Related",
            "AEOUT": "Outcome",
        },
    )
    .cells(columns="AENDY", when="missing", text="Ongoing")
    .page(width="100%", fontsize=8)
    .page_header(right="Page {page} of {pages}")
    .add_footnote("Day 1 is the day of the first dose.")
    .title(
        "Listing 16.2.7.3",
        "All adverse events of patients with a serious event",
        "Safety population",
    )
    .save(
        "adverse-events-listing.pdf",
        "adverse-events-listing.docx",
        "adverse-events-listing.rtf",
        "adverse-events-listing.xlsx",
    )
)
