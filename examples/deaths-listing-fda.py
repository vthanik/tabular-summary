"""Table 9 of the guide

One row for each subject who died, with the columns of the guide and the drug before placebo. If your data have the words of the investigator, add
them as a last column.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
deaths = adsl[adsl["DTHFL"] == "Y"].copy()
deaths = deaths.sort_values(["TRT01AN", "USUBJID"], ascending=[False, True])
deaths["DEATHDAY"] = deaths["TRTDURD"] + deaths["LDDTHELD"]
safety = ts.subject_data(deaths, id="USUBJID", by="TRT01A").theme("fda")
(
    safety.listing(
        columns=["TRT01A", "USUBJID", "AGE", "SEX", "TRTDURD", "DEATHDAY", "DTHCAUS"],
        labels={
            "TRT01A": "Treatment arm",
            "USUBJID": "Unique subject ID",
            "AGE": "Age",
            "SEX": "Sex",
            "TRTDURD": "Dosing duration\n(days)",
            "DEATHDAY": "Study day\nof death",
            "DTHCAUS": "MedDRA PT",
        },
    )
    .title("Table 9", "All individual subject deaths, safety population")
    .add_footnote("Source: ADSL.")
    .add_footnote({"PT": "preferred term"})
    .save(
        "deaths-listing-fda.pdf",
        "deaths-listing-fda.docx",
        "deaths-listing-fda.rtf",
        "deaths-listing-fda.xlsx",
    )
)
