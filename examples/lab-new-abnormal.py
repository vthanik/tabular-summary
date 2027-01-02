"""Laboratory values that became low or high, all tests in one table

The patients who were not high at baseline and had a high value later, and the same for low values. 100% is the
patients who could become high or low: without a high (or low) value at baseline, and with a value later. The
layout follows Table 6.1 of the PHUSE paper WP-068 on laboratory values. That table also compares all doses
together with placebo. For p-values write `"p-value"` with `tests="fisher"`.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
groups = {
    "ALT": "Liver function",
    "BILI": "Liver function",
    "CREAT": "Kidney function",
    "CA": "Electrolytes",
    "K": "Electrolytes",
}
adlb["LBCAT"] = adlb["PARAMCD"].map(groups)
later = adlb[(adlb["AVISITN"] > 1) & adlb["ANRIND"].notna() & adlb["BNRIND"].notna()]
# The patients who could become high, then the patients who could become low
high = later[later["BNRIND"] != "HIGH"].assign(SHIFT="Low or normal, later high")
low = later[later["BNRIND"] != "LOW"].assign(SHIFT="Normal or high, later low")
high["BECAME"] = high["ANRIND"] == "HIGH"
low["BECAME"] = low["ANRIND"] == "LOW"

arms = ["Xanomeline Low Dose", "Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}, levels={"TRT01A": arms}
)
(
    safety.table(
        pd.concat([high, low]),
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
