import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adsl = adsl.with_columns(WEEKS=pl.col("TRTDURD") / 7, YEARS=pl.col("TRTDURD") / 365.25)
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
