import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
    labels={"AEDECOD": "Preferred term", "TRTDURD": "time on treatment"},
)


def compared(levels=None, at_least=None):
    return (
        safety.table(adae, where={"TRTEMFL": "Y"}, levels=levels)
        .add_rate(
            "AEDECOD",
            count="subjects",
            time="TRTDURD",
            time_unit="days",
            until="ASTDY",
            per="100 years",
            stats="{n} ({rate:.1f})",
            at_least=at_least,
        )
        .add_comparison("rate difference (ci)", reference="Placebo")
        .precision(difference=".1f")
    )


numbers = compared().numbers
largest = numbers.filter(pl.col("statistic") == "rate difference").sort(
    "value", descending=True, maintain_order=True
)
(
    compared({"AEDECOD": list(largest["level"])}, at_least="8%")
    .title(
        "Table 14.3.1.46",
        "Adverse events per 100 patient-years, by rate difference",
        "Safety population",
    )
    .save(
        "adverse-events-rate-difference.pdf",
        "adverse-events-rate-difference.docx",
        "adverse-events-rate-difference.rtf",
        "adverse-events-rate-difference.xlsx",
    )
)
