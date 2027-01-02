"""Exposure in a cancer trial: cycles and dose intensity

The number of cycles given as a number and in classes, the total dose, the dose for each cycle, and the
relative dose intensity: the dose given in percent of the dose planned. `levels` makes the classes, and
`add_summary` still uses the numbers themselves. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adex = pd.read_csv("data/cancer_adex.csv")  # one row for each subject and cycle
# A missed cycle has the dose 0. It counts as planned, but not as given.
adex["GIVEN"] = adex["DOSE"] > 0
given = adex.groupby("USUBJID", as_index=False).agg(
    CYCLES=("GIVEN", "sum"), DOSE=("DOSE", "sum"), PLANNED=("PLANNED", "sum")
)
given["PER_CYCLE"] = given["DOSE"] / given["CYCLES"]
given["INTENSITY"] = 100 * given["DOSE"] / given["PLANNED"]
safety = ts.subject_data(
    adsl.merge(given), id="USUBJID", by="TRT01A", where={"SAFFL": "Y"}
)
(
    safety.table(
        total=True,
        levels={
            "CYCLES": {"1 to 2": "<3", "3 to 6": ">=3, <=6", "More than 6": ">6"},
            "INTENSITY": {
                "Less than 80%": "<80",
                "80% to less than 90%": ">=80, <90",
                "90% or more": ">=90",
            },
        },
        labels={
            "CYCLES": "Number of cycles given",
            "DOSE": "Total dose (mg)",
            "PER_CYCLE": "Dose for each cycle (mg)",
            "INTENSITY": "Relative dose intensity (%)",
        },
        summary_stats=["n", "mean (sd)", "median", "min, max"],
    )
    .add_summary("CYCLES")
    .add_count("CYCLES")
    .add_summary("DOSE", "PER_CYCLE", "INTENSITY")
    .add_count("INTENSITY")
    .precision(".0f", rows="Total dose (mg)")
    .precision(".1f", rows="Dose for each cycle (mg)")
    .precision(".1f", rows="Relative dose intensity (%)")
    .title("Table 14.1.8.2", "Exposure to study treatment", "Safety population")
    .save(
        "exposure-cycles.pdf",
        "exposure-cycles.docx",
        "exposure-cycles.rtf",
        "exposure-cycles.xlsx",
    )
)
