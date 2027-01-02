"""Treatment started again after a liver event

What were the liver values before the treatment started again, and what happened then? In the first row, 100%
is all subjects of the treatment. All other rows describe only the subjects who started again, and 100% is
those with a value. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adliver = pd.read_csv("data/adliver.csv")
arms = ["Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y", "TRT01A": arms}
)
(
    safety.table(
        adliver,
        where={"RESTART": "Yes"},
        denominator="with_value",
        levels={
            "RESTDOSE": ["Same dose", "Reduced dose"],
            "PEAK": {
                "3 to less than 5 times ULN": ">=3, <5",
                "5 to less than 8 times ULN": ">=5, <8",
                "8 times ULN or more": ">=8",
            },
            "PEAKBILI": {"Less than 2 times ULN": "<2", "2 times ULN or more": ">=2"},
            "RESULT": ["Restarted without a new rise", "New rise, stopped again"],
        },
        labels={
            "RESTDOSE": "Dose",
            "PEAK": "Highest ALT before the restart",
            "PEAKBILI": "Highest bilirubin before the restart",
            "RESULT": "After the restart",
        },
        count_stats="n/N (%)",
    )
    .add_count(rows="Subjects who started again", denominator="column_n")
    .add_count("RESTDOSE", "PEAK", "PEAKBILI", "RESULT")
    .add_footnote({"ALT": "alanine aminotransferase", "ULN": "upper limit of normal"})
    .title(
        "Table 14.3.4.22",
        "Treatment started again after a liver event",
        "Safety population",
    )
    .save(
        "liver-restart.pdf",
        "liver-restart.docx",
        "liver-restart.rtf",
        "liver-restart.xlsx",
    )
)
