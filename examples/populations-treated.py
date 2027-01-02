"""Analysis populations with a column for all treated subjects

`levels` adds a column that joins treatments, here everybody who was treated, with the drug or with placebo.
Screened subjects without treatment have their own column, so the last column counts everybody.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adscreen = pd.read_csv("data/adscreen.csv")
screened = adscreen[["USUBJID"]].merge(adsl, how="left")
screened["TRT01A"] = screened["TRT01A"].fillna("Not treated")
columns = {
    "Not treated": "Not treated",
    "Placebo": "Placebo",
    "Xanomeline Low Dose": "Xanomeline Low Dose",
    "Xanomeline High Dose": "Xanomeline High Dose",
    "All treated": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
}
everybody = ts.subject_data(
    screened, id="USUBJID", by="TRT01A", levels={"TRT01A": columns}
)
(
    everybody.table(total=True)
    .add_count(
        rows={
            "Screened": {},
            "Randomized": {"RANDFL": "Y"},
            "Safety population": {"SAFFL": "Y"},
            "Efficacy population": {"EFFFL": "Y"},
        }
    )
    .row_labels(header="Population")
    .title("Table 14.1.4.2", "Analysis populations", "All screened subjects")
    .save(
        "populations-treated.pdf",
        "populations-treated.docx",
        "populations-treated.rtf",
        "populations-treated.xlsx",
    )
)
