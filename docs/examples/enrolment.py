"""Enrollment by country and site

The sites stand below their country, the largest first. 100% is all randomized patients of the treatment.
`randomized.table()` without data counts the subjects themselves.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
randomized = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"RANDFL": "Y"}, levels={"TRT01P": arms}
)
(
    randomized.table(
        total="All patients", labels={"COUNTRY": "Country", "SITEID": "Site"}
    )
    .add_count("SITEID", inside="COUNTRY", sort="frequency")
    .title("Table 14.1.1", "Enrollment by country and site", "All randomized patients")
    .save("enrolment.pdf", "enrolment.docx", "enrolment.rtf", "enrolment.xlsx")
)
