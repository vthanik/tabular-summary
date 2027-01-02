"""Table 2 of the guide

The drug stands before the control, and the last column has all subjects of these two groups. The guide prints mean
and SD in one row, and median, minimum and maximum in one row.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={
        "TRT01A": arms,
        "SEX": {"Male": "M", "Female": "F"},
        "AGEGR1": {"18 to 64": "18-64", "65 or older": ">64"},
    },
    labels={
        "AGE": "Age, years",
        "AGEGR1": "Age groups (years)",
        "SEX": "Sex",
        "RACE": "Race",
        "ETHNIC": "Ethnicity",
        "BMIBL": "Body mass index, kg/m²",
    },
).theme("fda")
(
    safety.table(total="Total population")
    .add_count("SEX")
    .add_summary("AGE", stats=["mean (sd)", "median (min, max)"])
    .add_count("AGEGR1", "RACE", "ETHNIC")
    .add_summary("BMIBL", stats=["mean (sd)", "median (min, max)"])
    .row_labels(header="Characteristic")
    .column_headers({"Xanomeline High Dose": "Xanomeline\nHigh Dose"})
    .title("Table 2", "Demographics and baseline characteristics, safety population")
    .add_footnote("Source: ADSL.")
    .save(
        "demographics-fda.pdf",
        "demographics-fda.docx",
        "demographics-fda.rtf",
        "demographics-fda.xlsx",
    )
)
