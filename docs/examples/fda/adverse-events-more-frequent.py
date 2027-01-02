"""Table 40 of the guide

The limits of this table are at least 5% with the drug, and at least 2 percentage points more than with the control.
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
    labels={"AEDECOD": "Preferred term"},
).theme("fda")


def more_frequent(row):
    high, placebo = row.percent["Xanomeline High Dose"], row.percent["Placebo"]
    return high >= 5 and high - placebo >= 2


def compared(levels=None, at_least=None):
    return (
        safety.table(adae, where={"TRTEMFL": "Y"}, levels=levels)
        .add_count("AEDECOD", at_least=at_least)
        .add_comparison("difference (ci)", reference="Placebo")
    )


numbers = compared().numbers
largest = numbers[numbers["statistic"] == "difference"].sort_values(
    "value", ascending=False, kind="stable"
)
(
    compared({"AEDECOD": list(largest["level"])}, more_frequent)
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title(
        "Table 40",
        "Adverse events occurring at ≥5% with the high dose and ≥2% more than with "
        "placebo, safety population",
    )
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "adverse-events-more-frequent-fda.pdf",
        "adverse-events-more-frequent-fda.docx",
        "adverse-events-more-frequent-fda.rtf",
        "adverse-events-more-frequent-fda.xlsx",
    )
)
