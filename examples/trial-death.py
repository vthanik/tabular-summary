"""Treatment, grade and age as predictors of death

One Cox model with the treatment, the grade and the age. A hazard ratio of 1.79 for grade III means a risk of death that is
79% higher at any time than with grade I, with the same treatment and age.
"""

import pandas as pd

import tabsummary as ts

trial = pd.read_csv("data/trial.csv")
table = ts.table(
    trial,
    id="patient",
    labels={"trt": "Treatment", "age": "Age (years)", "grade": "Grade"},
)
(
    table.add_model(
        "cox",
        time="ttdeath",
        event={"death": 1},
        predictors=["trt", "grade", "age"],
        reference={"trt": "Drug A", "grade": "I"},
    )
    .theme("journal")
    .title("Table 5", "Predictors of death")
    .save("trial-death.pdf", "trial-death.docx", "trial-death.rtf", "trial-death.xlsx")
)
