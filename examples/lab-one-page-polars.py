import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
calcium = adlb.filter(pl.col("PARAMCD") == "CA")
later = calcium.filter(pl.col("AVISITN") > 1)
# The value at baseline and the lowest value later, in the row of each patient
start = calcium.group_by("USUBJID").agg(START=pl.col("BASE").drop_nulls().first())
lowest = later.group_by("USUBJID").agg(LOWEST=pl.col("AVAL").min())
adsl = adsl.join(start, on="USUBJID", how="left")
adsl = adsl.join(lowest, on="USUBJID", how="left")

ranges = {"Low": "<2.1", "Normal": ">=2.1, <=2.57", "High": ">2.57", "Missing": None}
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={
        "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
        "START": ranges,
        "LOWEST": ranges,
    },
    labels={
        "TRT01A": "Treatment",
        "START": "Baseline",
        "LOWEST": "Lowest value after baseline",
        "AVAL": "Calcium (mmol/L)",
    },
)
figure = safety.plot.shift(
    later, "AVAL", baseline="BASE", per_subject="lowest", lln=2.1
)
shift = (
    safety.table(columns="LOWEST")
    .add_count("START", inside="TRT01A", stats="n")
    .column_headers({"Lowest value after baseline": [*ranges]}, n=False)
)
could = {"START": ">=2.1", "LOWEST": "not missing"}
became_low = (
    safety.table()
    .add_count(
        rows="Became low",
        where={"START": ">=2.1", "LOWEST": "<2.1"},
        stats="n/N (%)",
        at_risk={"Became low": could},
    )
    .add_comparison("p-value", reference="Placebo", tests="fisher")
)
(
    tr.one_page([figure, shift, became_low])
    .page(orientation="portrait", fontsize=8)
    .title("Figure 14.3.4.14", "Calcium: shift to low", "Safety population")
    .save(
        "lab-one-page.pdf", "lab-one-page.docx", "lab-one-page.rtf", "lab-one-page.xlsx"
    )
)
