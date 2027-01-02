import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
groups = {
    "ALT": "Liver function",
    "BILI": "Liver function",
    "CREAT": "Kidney function",
    "CA": "Electrolytes",
    "K": "Electrolytes",
}
adlb = adlb.with_columns(LBCAT=pl.col("PARAMCD").replace_strict(groups, default=None))
later = adlb.filter(pl.col("AVISITN") > 1).drop_nulls(["ANRIND", "BNRIND"])
# The patients who could become high, then the patients who could become low
high = later.filter(pl.col("BNRIND") != "HIGH").with_columns(
    SHIFT=pl.lit("Low or normal, later high"), BECAME=pl.col("ANRIND") == "HIGH"
)
low = later.filter(pl.col("BNRIND") != "LOW").with_columns(
    SHIFT=pl.lit("Normal or high, later low"), BECAME=pl.col("ANRIND") == "LOW"
)

arms = ["Xanomeline Low Dose", "Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}, levels={"TRT01A": arms}
)
(
    safety.table(
        pl.concat([high, low]),
        row_groups=["LBCAT", "PARAM"],
        denominator_by="SHIFT",
        levels={"SHIFT": ["Low or normal, later high", "Normal or high, later low"]},
        labels={"LBCAT": "Group of tests", "PARAM": "Test", "SHIFT": "Shift"},
    )
    .add_count("SHIFT", where={"BECAME": True}, stats="n/N (%)")
    .add_comparison("difference (ci)", reference="Placebo")
    .page_breaks(keep_together="PARAM")
    .title(
        "Table 14.3.4.24",
        "Laboratory values that became low or high",
        "Safety population",
    )
    .save(
        "lab-new-abnormal.pdf",
        "lab-new-abnormal.docx",
        "lab-new-abnormal.rtf",
        "lab-new-abnormal.xlsx",
    )
)
