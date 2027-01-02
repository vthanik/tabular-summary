"""Characteristics of two treatment groups

Medians and percentages by treatment, with all patients beside them and a p-value. With `denominator="with_value"`, 100%
is the patients with a value: nobody knows the tumor response of 7 patients. The data are simulated. The R package
gtsummary has the same data, and its medians, percentages and p-values are the same.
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
    treated.table(total="Overall", denominator="with_value")
    .add_summary("age", "marker", stats="median (q1, q3)")
    .add_count("stage", "grade")
    .add_count(rows="Tumor response", where={"response": 1})
    .add_comparison("p-value")
    .theme("journal")
    .title("Table 1", "Patient characteristics")
    .save(
        "trial-characteristics.pdf",
        "trial-characteristics.docx",
        "trial-characteristics.rtf",
        "trial-characteristics.xlsx",
    )
)
