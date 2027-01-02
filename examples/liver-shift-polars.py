import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
adlbhy = pl.read_csv("data/adlbhy.csv")
alt = adlb.filter(pl.col("PARAMCD") == "ALT")
times_uln = pl.col("BASE") / pl.col("ANRHI")
start = alt.group_by("USUBJID").agg(START=times_uln.drop_nulls().first())
# adlbhy has all values after the first dose, also those of unplanned visits
later = adlbhy.filter(pl.col("PARAMCD") == "ALT")
highest = later.group_by("USUBJID").agg(HIGHEST=pl.col("R2ANRHI").max())
adsl = adsl.join(start, on="USUBJID", how="left")
adsl = adsl.join(highest, on="USUBJID", how="left")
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
