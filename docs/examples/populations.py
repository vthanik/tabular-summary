"""Analysis populations

The number of randomized patients in each population. Each row is a condition on `adsl`, and 100% is all
randomized patients of the treatment.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
randomized = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"RANDFL": "Y"}, levels={"TRT01P": arms}
)
(
    randomized.table(total="All patients")
    .add_count(
        rows={
            "Randomized": {},
            "Safety population": {"SAFFL": "Y"},
            "Efficacy population": {"EFFFL": "Y"},
            "Not in the efficacy population": {"EFFFL": "N"},
            "Completed the study": {"EOSSTT": "COMPLETED"},
        }
    )
    .title("Table 14.1.4", "Analysis populations", "All randomized patients")
    .save("populations.pdf", "populations.docx", "populations.rtf", "populations.xlsx")
)
