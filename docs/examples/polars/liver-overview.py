import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
adlbhy = pl.read_csv("data/adlbhy.csv")
# A short list for this example. Use the SMQ or the medical query of your plan.
terms = ["Hyperbilirubinaemia", "Blood alkaline phosphatase increased"]
events = adae.filter(pl.col("TRTEMFL") == "Y", pl.col("AEDECOD").is_in(terms))
# R2ANRHI is the value divided by the upper limit of normal
limits = {"ALT": 3, "AST": 3, "BILI": 2, "ALKPH": 2}
tests = adlbhy.filter(
    pl.col("R2ANRHI") > pl.col("PARAMCD").replace_strict(limits, default=None)
)


def yes_no(condition):
    return pl.when(condition).then(pl.lit("Y")).otherwise(pl.lit("N"))


event = pl.col("USUBJID").is_in(events["USUBJID"].to_list())
test = pl.col("USUBJID").is_in(tests["USUBJID"].to_list())
adsl = adsl.with_columns(
    EVENT=yes_no(event), TEST=yes_no(test), ANY=yes_no(event | test)
)

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    safety.table()
    .add_count(
        rows={
            "Any liver finding": {"ANY": "Y"},
            "Any adverse event of the liver": {"EVENT": "Y"},
            "Any liver test above its limit": {"TEST": "Y"},
            "Both an adverse event and a test": {"EVENT": "Y", "TEST": "Y"},
        }
    )
    .add_comparison("difference (ci)", reference="Placebo")
    .add_comparison(
        "difference (ci)",
        reference="Xanomeline Low Dose",
        groups="Xanomeline High Dose",
    )
    .add_footnote(
        "Limits: ALT and AST above 3 x ULN, bilirubin and alkaline phosphatase above 2 x ULN."
    )
    .add_footnote({"ULN": "upper limit of normal"})
    .title("Table 14.3.4.27", "Overview of liver findings", "Safety population")
    .save(
        "liver-overview.pdf",
        "liver-overview.docx",
        "liver-overview.rtf",
        "liver-overview.xlsx",
    )
)
