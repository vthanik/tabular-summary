"""Adverse events more frequent than with placebo

The terms that at least 5% of the patients with the high dose had, and that were more frequent than with
placebo by at least 2 percentage points. `at_least` takes both limits as a function. The largest risk
difference stands first: the first table gives the order, and `levels` uses it in the second one. Without
the second limit, this is a table of the common adverse events.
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
)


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
    .add_footnote(
        "Shown: terms with at least 5% in the high dose group, and at least 2 "
        "percentage points more than with placebo."
    )
    .title(
        "Table 14.3.1.43",
        "Adverse events more frequent than with placebo",
        "Safety population",
    )
    .save(
        "adverse-events-more-frequent.pdf",
        "adverse-events-more-frequent.docx",
        "adverse-events-more-frequent.rtf",
        "adverse-events-more-frequent.xlsx",
    )
)
