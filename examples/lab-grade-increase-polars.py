import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adlbgr = pl.read_csv("data/adlbgr.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
before, later = pl.col("BTOXGR"), pl.col("ATOXGR")
known = adlbgr.drop_nulls(["BTOXGR", "ATOXGR"]).with_columns(
    INCREASE=pl.when(later > before).then(later).otherwise(0)
)
(
    safety.table(
        known,
        columns="INCREASE",
        row_groups="PARAM",
        where={"PARAMCD": ["WBC", "LYMPH", "PLAT", "ALT", "AST", "BILI"]},
        denominator="row_total",
        levels={
            "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
            "INCREASE": {
                "No increase": 0,
                "Any increase": ">0",
                "To grade 2 or higher": ">=2",
                "To grade 3 or higher": ">=3",
            },
        },
        labels={
            "TRT01A": "Treatment",
            "PARAM": "Test",
            "INCREASE": "Increase of the grade",
        },
        count_stats="n/N (%)",
        layout="tabular",
    )
    .add_count("TRT01A")
    .column_headers(n=False)
    .page(fontsize=8)
    .title("Table 14.3.4.11", "Laboratory: increase of the grade", "Safety population")
    .save(
        "lab-grade-increase.pdf",
        "lab-grade-increase.docx",
        "lab-grade-increase.rtf",
        "lab-grade-increase.xlsx",
    )
)
