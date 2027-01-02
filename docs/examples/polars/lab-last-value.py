import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlb = pl.read_csv("data/adlb.csv")
after = adlb.join(adsl.select("USUBJID", "TRTDURD"), on="USUBJID").filter(
    pl.col("AVISITN") > 1,
    pl.col("ADY") <= pl.col("TRTDURD"),
    pl.col("AVAL").is_not_null(),
)
last = after.sort("AVISITN").unique(["USUBJID", "PARAMCD"], keep="last")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
)
(
    safety.table(last, denominator="with_record", count_stats="n/N (%)")
    .add_count(
        label="Potassium (mmol/L)",
        where={"PARAMCD": "K"},
        rows={"Below 3.6": {"AVAL": "<3.6"}, "Above 5.5": {"AVAL": ">5.5"}},
    )
    .add_count(
        label="Calcium (mmol/L)",
        where={"PARAMCD": "CA"},
        rows={"Below 2.1": {"AVAL": "<2.1"}, "Above 2.57": {"AVAL": ">2.57"}},
    )
    .add_count(
        label="Creatinine",
        where={"PARAMCD": "CREAT"},
        rows={"Above the upper limit": {"AVAL": ">1*ANRHI"}},
    )
    .add_count(
        label="ALT",
        where={"PARAMCD": "ALT"},
        rows={"Above the upper limit": {"AVAL": ">1*ANRHI"}},
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .title(
        "Table 14.3.4.26",
        "Last laboratory value on treatment, beyond the limits",
        "Safety population",
    )
    .save(
        "lab-last-value.pdf",
        "lab-last-value.docx",
        "lab-last-value.rtf",
        "lab-last-value.xlsx",
    )
)
