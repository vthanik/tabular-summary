"""Last laboratory value on treatment, beyond the limits

Only the last value of each patient and test counts, so a value that came back to normal is not in the table.
pandas keeps this value first. A condition in `rows` would look at every visit. A value counts up to the day of the
last dose: change this line if your plan allows some days more. 100% is the patients with such a value. The layout follows Tables 52 and 53 of the FDA guide on standard safety
tables.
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
