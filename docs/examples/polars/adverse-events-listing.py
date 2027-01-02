import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv").sort("USUBJID", "ASTDY", maintain_order=True)
adae = adae.with_columns(DURATION=pl.col("AENDY") - pl.col("ASTDY") + 1)
serious = adae.filter(AESER="Y")["USUBJID"]
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
(
    safety.listing(
        adae.filter(pl.col("USUBJID").is_in(serious.to_list())),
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
