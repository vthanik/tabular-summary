"""Tables 46 to 49 of the guide

These tables have findings with a rule, such as muscle injury. The guide has none for liver tests, so this is our own table
in their layout: first the subjects with any of the findings, then a row for each rule, the largest risk difference
first. The guide prints n (%) of all subjects, and here 100% is the subjects with a test.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlbhy = pd.read_csv("data/adlbhy.csv")
limits = adlbhy[["USUBJID", "PARAMCD", "ADY", "R2ANRHI"]].dropna()
enzyme = limits[limits["PARAMCD"].isin(["ALT", "AST"])]
bilirubin = limits[limits["PARAMCD"] == "BILI"]
both = enzyme.merge(bilirubin, on="USUBJID", suffixes=("", "_BILI"))
both = both[(both["ADY"] - both["ADY_BILI"]).abs() <= 1]
limits["ABOVE"] = (enzyme["R2ANRHI"] > 3).reindex(limits.index, fill_value=False) | (
    bilirubin["R2ANRHI"] > 2
).reindex(limits.index, fill_value=False)
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table(limits, denominator="with_record", count_stats="n/N (%)")
    .add_count(rows={"Subjects with ≥1 criterion": {"ABOVE": True}})
    .add_count(rows={"Bilirubin >2x ULN": {"R2ANRHI": ">2"}}, where={"PARAMCD": "BILI"})
    .add_count(
        rows={"ALT or AST >3x ULN": {"R2ANRHI": ">3"}},
        where={"PARAMCD": ["ALT", "AST"]},
    )
    .add_count(
        data=both,
        rows={
            "Both, within one day": {"R2ANRHI": ">3", "R2ANRHI_BILI": ">2"},
        },
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .row_labels(header="Criteria")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title("Table 46", "Subjects with elevated liver tests, safety population")
    .add_footnote("Source: ADSL and ADLBHY.")
    .add_footnote({"ULN": "upper limit of normal"})
    .save(
        "lab-liver-fda.pdf",
        "lab-liver-fda.docx",
        "lab-liver-fda.rtf",
        "lab-liver-fda.xlsx",
    )
)
