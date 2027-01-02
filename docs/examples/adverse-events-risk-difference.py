"""Adverse events by class and term, sorted by risk difference

The largest increase over placebo stands first, among the classes and among the terms of each class. The
program makes the table twice. The first one has all terms, and its `.numbers` give the order. `levels`
uses this order in the second one, which prints the terms with at least 5% in one treatment. For serious
events, add `"AESER": "Y"` to `where`.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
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
largest = numbers[numbers["statistic"] == "difference"].sort_values(
    "value", ascending=False, kind="stable"
)
order = {
    column: list(largest.loc[largest["column"] == column, "level"])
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
