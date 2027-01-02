"""Table 16 of the guide

Each cell has the subjects with the event and the incidence rate per 100 person-years. The largest rate difference
stands first.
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
    labels={"AEDECOD": "Preferred term", "TRTDURD": "time on treatment"},
).theme("fda")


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
        .stat_labels({"{n} ({rate:.1f})": "n (IR), per 100 PY"})
    )


numbers = compared().numbers
largest = numbers[numbers["statistic"] == "rate difference"].sort_values(
    "value", ascending=False, kind="stable"
)
(
    compared({"AEDECOD": list(largest["level"])}, at_least="8%")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "rate difference (ci)": "Incidence rate difference\n(95% CI)",
        }
    )
    .title("Table 16", "Incidence rate analysis, safety population")
    .add_footnote("Source: ADSL and ADAE.")
    .add_footnote({"IR": "incidence rate", "PY": "person-years"})
    .save(
        "adverse-events-rate-difference-fda.pdf",
        "adverse-events-rate-difference-fda.docx",
        "adverse-events-rate-difference-fda.rtf",
        "adverse-events-rate-difference-fda.xlsx",
    )
)
