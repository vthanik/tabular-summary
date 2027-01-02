"""Table 52 of the guide

Only the last value of each subject and test counts, up to the day of the last dose. The guide leaves it to you to
choose this time frame. The limits are level 2 of Table 56 of the guide.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv").merge(adsl[["USUBJID", "TRTDURD"]])
on_treatment = (adlb["AVISITN"] > 1) & (adlb["ADY"] <= adlb["TRTDURD"])
after = adlb[on_treatment & adlb["AVAL"].notna()]
last = after.sort_values("AVISITN").groupby(["USUBJID", "PARAMCD"]).tail(1)
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table(last, denominator="with_record", count_stats="n/N (%)")
    .add_count(
        label="General chemistry",
        where={"PARAMCD": "K"},
        rows={
            "Potassium, low (<3.4 mmol/L)": {"AVAL": "<3.4"},
            "Potassium, high (>6 mmol/L)": {"AVAL": ">6"},
        },
    )
    .add_count(
        label="Kidney function",
        where={"PARAMCD": "CREAT"},
        rows={"Creatinine, high (≥2.0x baseline)": {"AVAL": ">=2*BASE"}},
    )
    .add_count(
        label="Liver biochemistry",
        where={"PARAMCD": "ALT"},
        rows={"ALT, high (>5x ULN)": {"AVAL": ">5*ANRHI"}},
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .row_labels(header="Parameter")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title(
        "Table 52",
        "Subjects with last on-treatment chemistry value beyond level 2, "
        "safety population",
    )
    .add_footnote("Source: ADSL and ADLB.")
    .add_footnote({"ULN": "upper limit of normal"})
    .save(
        "lab-last-value-fda.pdf",
        "lab-last-value-fda.docx",
        "lab-last-value-fda.rtf",
        "lab-last-value-fda.xlsx",
    )
)
