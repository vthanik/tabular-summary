"""Table 14 of the guide

The largest risk difference stands first, as the guide wants it.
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
).theme("fda")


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
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title(
        "Table 14",
        "Subjects with adverse events by system organ class and preferred term, "
        "safety population",
    )
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "adverse-events-risk-difference-fda.pdf",
        "adverse-events-risk-difference-fda.docx",
        "adverse-events-risk-difference-fda.rtf",
        "adverse-events-risk-difference-fda.xlsx",
    )
)
