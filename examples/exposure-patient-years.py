"""Duration of treatment and patient-years

How long the patients were treated, in weeks, and the sum of the time of all patients in years. Below stand the
patients who were treated for at least 1 day, 1 month, 3 months and 6 months: a patient counts in each row that
applies. 100% is N, also with the patients without an end date. The layout follows Table 6 of the FDA guide.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adsl["WEEKS"] = adsl["TRTDURD"] / 7
adsl["YEARS"] = adsl["TRTDURD"] / 365.25
month = 365.25 / 12
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
)
(
    safety.table(
        labels={
            "WEEKS": "Duration of treatment (weeks)",
            "YEARS": "Total exposure (patient-years)",
        },
    )
    .add_summary("WEEKS", stats=["n", "mean (sd)", "median (min, max)", "q1, q3"])
    .add_summary("YEARS", stats="sum")
    .add_count(
        label="Patients treated, by duration",
        rows={
            "At least 1 day": {"TRTDURD": ">=1"},
            "At least 1 month": {"TRTDURD": f">={month}"},
            "At least 3 months": {"TRTDURD": f">={3 * month}"},
            "At least 6 months": {"TRTDURD": f">={6 * month}"},
        },
    )
    .precision(".1f")
    .title("Table 14.1.8.6", "Duration of treatment", "Safety population")
    .save(
        "exposure-patient-years.pdf",
        "exposure-patient-years.docx",
        "exposure-patient-years.rtf",
        "exposure-patient-years.xlsx",
    )
)
