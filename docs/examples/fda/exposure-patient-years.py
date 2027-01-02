"""Table 6 of the guide

One row has the first and the third quartile, which the guide calls the interquartile range. The row n is ours: it shows
that the duration of one subject is missing in two of the groups.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adsl["WEEKS"] = adsl["TRTDURD"] / 7
adsl["YEARS"] = adsl["TRTDURD"] / 365.25
month = 365.25 / 12
arms = ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": arms},
    labels={
        "WEEKS": "Duration of treatment, weeks",
        "YEARS": "Total exposure (person-years)",
    },
).theme("fda")
(
    safety.table()
    .add_summary("WEEKS", stats=["n", "mean (sd)", "median (min, max)", "{q1}-{q3}"])
    .add_summary("YEARS", stats="sum")
    .add_count(
        label="Subjects treated, by duration",
        rows={
            "≥1 day": {"TRTDURD": ">=1"},
            "≥1 month": {"TRTDURD": f">={month}"},
            "≥3 months": {"TRTDURD": f">={3 * month}"},
            "≥6 months": {"TRTDURD": f">={6 * month}"},
            "≥12 months": {"TRTDURD": f">={12 * month}"},
        },
    )
    .precision(".1f")
    .stat_labels({"{q1}-{q3}": "Interquartile range"})
    .row_labels(header="Parameter")
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "Xanomeline Low Dose": "Xanomeline\nLow Dose",
        }
    )
    .title("Table 6", "Duration of treatment exposure, safety population")
    .add_footnote("Source: ADSL.")
    .save(
        "exposure-patient-years-fda.pdf",
        "exposure-patient-years-fda.docx",
        "exposure-patient-years-fda.rtf",
        "exposure-patient-years-fda.xlsx",
    )
)
