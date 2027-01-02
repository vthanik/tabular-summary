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
    labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
)


def compared(levels=None, at_least=None):
    return (
        safety.table(adae, where={"TRTEMFL": "Y"}, levels=levels)
        .add_count(rows="Any adverse event")
        .add_count("AEDECOD", inside="AEBODSYS", at_least=at_least)
        .add_comparison("difference (ci)", reference="Placebo")
    )


numbers = compared().numbers
largest = numbers.filter(pl.col("statistic") == "difference").sort(
    "value", descending=True, maintain_order=True
)
order = {
    column: list(largest.filter(pl.col("column") == column)["level"])
    for column in ("AEBODSYS", "AEDECOD")
}
(
    compared(order, at_least="5%")
    .title(
        "Table 14.3.1.42",
        "Adverse events in at least 5% of patients, by risk difference",
        "Safety population",
    )
    .save(
        "adverse-events-risk-difference.pdf",
        "adverse-events-risk-difference.docx",
        "adverse-events-risk-difference.rtf",
        "adverse-events-risk-difference.xlsx",
    )
)
