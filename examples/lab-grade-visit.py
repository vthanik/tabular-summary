"""Laboratory grade at each visit by baseline grade

One page for each treatment. The rows show the grade at baseline and the columns the grade at the visit.

The column N is the number of patients with this baseline grade who have a record of the test at this visit. It is the
100% of the row. It can be smaller than the N beside the treatment, for example if a patient left the study before the
visit.
`.add_denominator()` prints this column and takes the number from `denominator_by="START"`. Patients whose value is missing
have a column of their own, and they count in N.

The grades are derived from the value and the upper limit of normal (ULN), with the limits of the CTCAE for
patients with a normal baseline.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
# the upper limits of grade 0, 1, 2 and 3, as a multiple of ULN
times_uln = {"ALT": [1, 3, 5, 20], "BILI": [1, 1.5, 3, 10]}
for test, limits in times_uln.items():
    rows = adlb["PARAMCD"] == test
    for value, grade in {"AVAL": "GRADE", "BASE": "START"}.items():
        ratio = adlb.loc[rows, value] / adlb.loc[rows, "ANRHI"]
        adlb.loc[rows, grade] = pd.cut(ratio, [-1, *limits, 1e9], labels=range(5))
grades = {f"Grade {i}": i for i in range(5)}
(
    safety.table(
        adlb,
        columns="GRADE",
        row_groups=["PARAMCD", "AVISIT"],
        pages="TRT01A",
        where={"PARAMCD": [*times_uln], "AVISITN": ">1"},
        denominator_by="START",
        levels={
            "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
            "AVISIT": "AVISITN",
            "START": {"Grade 0": 0, "Grade 1": 1, "Grade 2": 2, "Any grade": [0, 1, 2]},
            "GRADE": grades,
        },
        labels={
            "TRT01A": "Treatment",
            "PARAMCD": "Test",
            "AVISIT": "Visit",
            "START": "Baseline grade",
            "GRADE": "Grade at the visit",
        },
        layout="tabular",
    )
    .add_count("START")
    .add_denominator()
    .add_footnote("ALT = alanine aminotransferase. BILI = total bilirubin.")
    .title("Table 14.3.4.7", "Liver function: grade at each visit", "Safety population")
    .save(
        "lab-grade-visit.pdf",
        "lab-grade-visit.docx",
        "lab-grade-visit.rtf",
        "lab-grade-visit.xlsx",
    )
)
