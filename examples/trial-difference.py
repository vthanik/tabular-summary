"""Difference between two treatments

The difference in means and in percentages, each with its 95% confidence interval and p-value. A minus sign means
that Drug A has the lower value.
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
    treated.table(denominator="with_value")
    .add_summary("age", "marker", stats="mean (sd)")
    .add_count(rows="Tumor response", where={"response": 1})
    .add_comparison("difference (ci)", "p-value", reference="Drug B")
    .theme("journal")
    .title("Table 2", "Differences between the treatments")
    .save(
        "trial-difference.pdf",
        "trial-difference.docx",
        "trial-difference.rtf",
        "trial-difference.xlsx",
    )
)
