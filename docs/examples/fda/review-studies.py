"""Table 1 of the guide

A table of text, one row for each trial. Your own words stand in each cell, and `\\n` starts a new line.
"""

import pandas as pd
import tabreport as tr

adsl = pd.read_csv("data/adsl.csv")
n = adsl["TRT01P"].value_counts()
trials = pd.DataFrame(
    {
        "Trial\nidentifier": ["Pilot study"],
        "Trial population": ["Subjects with mild to moderate Alzheimer's disease"],
        "Trial design": ["Randomized, double-blind,\nplacebo-controlled"],
        "Regimen (number randomized), duration": [
            f"Xanomeline 81 mg (N={n['Xanomeline High Dose']}), 26 weeks\n"
            f"Xanomeline 54 mg (N={n['Xanomeline Low Dose']}), 26 weeks\n"
            f"Placebo (N={n['Placebo']}), 26 weeks"
        ],
        "Subjects\nrandomized": [len(adsl)],
        "Centers and\ncountries": [
            f"Centers: {adsl['SITEID'].nunique()}\nCountries: {adsl['COUNTRY'].nunique()}"
        ],
    }
)
(
    tr.Report(trials)
    .theme("fda")
    .title("Table 1", "Clinical trials submitted in support of safety")
    .add_footnote("Source: ADSL.")
    .add_footnote({"N": "number of subjects in the treatment arm"})
    .save(
        "review-studies-fda.pdf",
        "review-studies-fda.docx",
        "review-studies-fda.rtf",
        "review-studies-fda.xlsx",
    )
)
