import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
group_of = {
    "Death": "Death or adverse event",
    "Adverse event": "Death or adverse event",
    "Lack of efficacy": "Related to efficacy",
}
group = pl.col("DCSREAS").replace_strict(group_of, default="Other reasons")
adsl = adsl.with_columns(GROUP=pl.when(pl.col("DCSREAS").is_not_null()).then(group))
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
