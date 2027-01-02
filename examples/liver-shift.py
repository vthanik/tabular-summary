"""Liver tests: shift between multiples of the upper limit of normal

The ALT at baseline against the highest ALT later, both divided by the upper limit of normal (ULN). `levels`
makes the classes from the numbers, so no extra variable is needed. 100% is the patients of the row, and patients
without a later value have a column of their own. The layout follows Table 3 of the PHUSE paper WP-091 on liver
safety, with lower classes, because few values in these data are high.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
adlbhy = pd.read_csv("data/adlbhy.csv")
alt = adlb[adlb["PARAMCD"] == "ALT"]
start = (alt["BASE"] / alt["ANRHI"]).groupby(alt["USUBJID"]).first()
# adlbhy has all values after the first dose, also those of unplanned visits
highest = adlbhy[adlbhy["PARAMCD"] == "ALT"].groupby("USUBJID")["R2ANRHI"].max()
adsl["START"] = adsl["USUBJID"].map(start)
adsl["HIGHEST"] = adsl["USUBJID"].map(highest)
classes = {
    "Up to 1 x ULN": "<=1",
    "Above 1 to 2 x": ">1, <=2",
    "Above 2 to 3 x": ">2, <=3",
    "Above 3 x ULN": ">3",
    "Missing": None,
}
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
        "START": classes,
        "HIGHEST": classes,
    },
    labels={
        "TRT01A": "Treatment",
        "START": "Baseline",
        "HIGHEST": "the highest value",
    },
)
(
    safety.table(columns="HIGHEST", denominator="row_total")
    .add_count("START", inside="TRT01A", stats="n/N (%)")
    .column_headers({"Highest value after baseline": [*classes]}, n=False)
    .add_footnote({"ULN": "upper limit of normal"})
    .title("Table 14.3.4.28", "ALT: shift from baseline", "Safety population")
    .save("liver-shift.pdf", "liver-shift.docx", "liver-shift.rtf", "liver-shift.xlsx")
)
