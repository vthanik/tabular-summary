"""Table 54 of the guide

One row for each subject and test with a value beyond level 2: the baseline value, the first value beyond the limit and
its day. The limits are those of Table 56 of the guide.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
low_potassium = (adlb["PARAMCD"] == "K") & (adlb["AVAL"] < 3.4)
high_alt = (adlb["PARAMCD"] == "ALT") & (adlb["AVAL"] > 5 * adlb["ANRHI"])
beyond = adlb[(low_potassium | high_alt) & (adlb["AVISITN"] > 1)]
first = beyond.sort_values(["USUBJID", "ADY"]).groupby(["USUBJID", "PARAM"]).head(1)
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}).theme(
    "fda"
)
(
    safety.listing(
        first,
        columns=["USUBJID", "TRT01A", "PARAM", "BASE", "AVAL", "ADY"],
        labels={
            "USUBJID": "Unique subject\nidentifier",
            "TRT01A": "Treatment arm",
            "PARAM": "Parameter",
            "BASE": "Baseline\nlab value",
            "AVAL": "Value beyond\nlevel 2",
            "ADY": "Study day\nof onset",
        },
    )
    .title(
        "Table 54",
        "Listing of subjects with a laboratory value beyond level 2, safety population",
    )
    .add_footnote("Level 2: potassium below 3.4 mmol/L, ALT above 5x ULN.")
    .add_footnote("Source: ADSL and ADLB.")
    .add_footnote({"ULN": "upper limit of normal"})
    .save(
        "lab-listing-fda.pdf",
        "lab-listing-fda.docx",
        "lab-listing-fda.rtf",
        "lab-listing-fda.xlsx",
    )
)
