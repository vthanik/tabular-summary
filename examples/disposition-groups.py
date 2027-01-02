"""Disposition with the reasons in three groups

The groups show at once how many patients stopped for a reason of safety or of efficacy. Each reason stands below
its group. Two more columns have both doses together and all patients: in `levels`, a treatment can belong to several
columns. 100% is N. The layout follows Table 7.2 of the PHUSE paper on demographics, disposition and medication.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
group_of = {
    "Death": "Death or adverse event",
    "Adverse event": "Death or adverse event",
    "Lack of efficacy": "Related to efficacy",
}
adsl["GROUP"] = adsl["DCSREAS"].map(group_of)
adsl["GROUP"] = adsl["GROUP"].mask(
    adsl["DCSREAS"].notna() & adsl["GROUP"].isna(), "Other reasons"
)
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
stopped = {"EOSSTT": "DISCONTINUED"}
(
    safety.table(
        total=True,
        levels={
            "TRT01A": {
                "Placebo": "Placebo",
                "Xanomeline Low Dose": "Xanomeline Low Dose",
                "Xanomeline High Dose": "Xanomeline High Dose",
                "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
            },
            "GROUP": ["Death or adverse event", "Related to efficacy", "Other reasons"],
        },
        labels={"GROUP": "Reason for discontinuation", "DCSREAS": "Detail"},
    )
    .add_count(
        rows={
            "Completed the study": {"EOSSTT": "COMPLETED"},
            "Discontinued the study": stopped,
        }
    )
    .add_count("DCSREAS", inside="GROUP", where=stopped, sort="frequency")
    .title(
        "Table 14.1.2.7", "Disposition, reasons in three groups", "Safety population"
    )
    .save(
        "disposition-groups.pdf",
        "disposition-groups.docx",
        "disposition-groups.rtf",
        "disposition-groups.xlsx",
    )
)
