import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
# the upper limits of grade 0, 1, 2 and 3, as a multiple of ULN
times_uln = {"ALT": [1, 3, 5, 20], "BILI": [1, 1.5, 3, 10]}


def grade(value, limits):
    # How many limits is the value above?
    ratio = pl.col(value) / pl.col("ANRHI")
    return pl.sum_horizontal([ratio > limit for limit in limits], ignore_nulls=False)


adlb = pl.concat(
    adlb.filter(pl.col("PARAMCD") == test).with_columns(
        GRADE=grade("AVAL", limits), START=grade("BASE", limits)
    )
    for test, limits in times_uln.items()
)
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
