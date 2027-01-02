"""Survival at 12 and 24 months

Deaths, median survival and the percentage alive at two times, by treatment. The intervals use the log-log method, as SAS
does. `survfit` in R uses the log method, so its limits differ.
"""

import pandas as pd

import tabsummary as ts

trial = pd.read_csv("data/trial.csv")
treated = ts.subject_data(
    trial,
    id="patient",
    by="trt",
    labels={
        "trt": "Treatment",
        "age": "Age (years)",
        "marker": "Marker level (ng/mL)",
        "stage": "T stage",
        "grade": "Grade",
        "response": "Tumor response",
        "ttdeath": "Survival (months)",
    },
)
(
    treated.table()
    .add_survival(
        time="ttdeath", time_unit="months", event={"death": 1}, times=[12, 24]
    )
    .add_comparison("hazard ratio (ci)", "p-value", reference="Drug A")
    .precision(median=".1f", q1=".1f", q3=".1f")
    .theme("journal")
    .title("Table 6", "Survival by treatment")
    .save(
        "trial-survival.pdf",
        "trial-survival.docx",
        "trial-survival.rtf",
        "trial-survival.xlsx",
    )
)
