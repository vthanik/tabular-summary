"""ECG: change from baseline compared with placebo, from one model

One model with all visits of the subjects (MMRM) gives the adjusted mean change of each treatment and its
difference from placebo at each visit. Studies of the QT interval use the 90% confidence interval, and ask if
its upper limit stays below 10 ms. The layout follows the tables on pages 22 to 24 of the PHUSE paper WP-038 on
such studies, without their one-sided p-value. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adeg = pd.read_csv("data/adeg.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={
        "TRT01A": "treatment",
        "AVISIT": "visit",
        "BASE": "value at baseline",
        "CHG": "change",
    },
)
(
    safety.table(
        adeg,
        where={"AVISITN": ">1"},
        levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
    )
    .add_model(
        "mmrm",
        value="CHG",
        time="AVISIT",
        predictors=["TRT01A*AVISIT", "BASE*AVISIT"],
        reference={"TRT01A": "Placebo"},
        stats=["n", "mean (se)", "estimate (se)", "estimate (90% ci)"],
    )
    .add_footnote(
        "QTcF = QT interval corrected for heart rate by Fridericia's formula."
    )
    .title(
        "Table 14.3.5.9",
        "QTcF (ms): change from baseline compared with placebo",
        "Safety population",
    )
    .save(
        "ecg-difference.pdf",
        "ecg-difference.docx",
        "ecg-difference.rtf",
        "ecg-difference.xlsx",
    )
)
