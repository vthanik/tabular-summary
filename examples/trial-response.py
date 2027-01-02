"""Predictors of tumor response

"Crude" has one model for each predictor, and "Adjusted" one model with all of them.
`options={"ci": "profile"}` takes the profile likelihood for the intervals, as `confint` in R does for a `glm`.
"""

import pandas as pd

import tabsummary as ts

trial = pd.read_csv("data/trial.csv")
table = ts.table(
    trial,
    id="patient",
    labels={
        "trt": "Treatment",
        "age": "Age (years)",
        "grade": "Grade",
        "response": "Tumor response",
    },
)
(
    table.add_model(
        "logistic",
        event={"response": 1},
        predictors=["trt", "grade", "age"],
        reference={"trt": "Drug A", "grade": "I"},
        estimates=["crude", "adjusted"],
        options={"ci": "profile"},
    )
    .theme("journal")
    .title("Table 4", "Predictors of tumor response")
    .save(
        "trial-response.pdf",
        "trial-response.docx",
        "trial-response.rtf",
        "trial-response.xlsx",
    )
)
