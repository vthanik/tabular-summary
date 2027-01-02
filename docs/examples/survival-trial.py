"""Overall survival

Median survival with its confidence interval, survival at 12 and 24 months, and the hazard ratio. The
comparison is stratified by disease stage, so patients are compared within the same stage.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
efficacy = ts.subject_data(adsl, id="USUBJID", by="TRT01P", where={"ITTFL": "Y"})
(
    efficacy.table(
        adtte,
        where={"PARAMCD": "OS"},
        labels={"AVAL": "Survival (months)", "STAGE": "stage"},
    )
    .add_survival(time="AVAL", time_unit="months", event={"CNSR": 0}, times=[12, 24])
    .add_comparison(
        "hazard ratio (ci)", "p-value", reference="Chemotherapy", strata=["STAGE"]
    )
    .title("Table 14.2.2", "Overall survival", "Full analysis set")
    .save(
        "survival-trial.pdf",
        "survival-trial.docx",
        "survival-trial.rtf",
        "survival-trial.xlsx",
    )
)
