"""Cross table of two variables

The rows are one variable and the columns another, and each cell has the number of patients with both. The p-value is of
the chi-square test.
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
    treated.table(total=True, count_stats="n")
    .add_count("stage")
    .add_comparison("p-value")
    .theme("journal")
    .title("Table 3", "T stage by treatment")
    .save("trial-cross.pdf", "trial-cross.docx", "trial-cross.rtf", "trial-cross.xlsx")
)
