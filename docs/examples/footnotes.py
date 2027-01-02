"""Footnotes, marks and symbols

A footnote for a row or a column gets a mark, which is also printed there. Other footnotes have no mark and
come first. `tr.markdown` sets the 2 of kg/m² as a superscript. Symbols such as ≥ are typed directly.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        total=True,
        labels={
            "AGE": "Age (years)",
            "BMIBL": "Body mass index",
            "TRTDURD": "Days on treatment",
        },
    )
    .add_summary(
        "AGE", "BMIBL", "TRTDURD", stats=["n", "mean (sd)", "median", "min, max"]
    )
    .add_count(rows="Age ≥ 75 years", where={"AGE": ">=75"})
    .add_footnote("Source: ADSL.")
    .add_footnote(
        tr.markdown("Weight divided by the square of the height, in kg/m^2^."),
        rows="Body mass index",
    )
    .add_footnote(
        "Includes 12 patients who were randomized to the high dose.",
        columns="Xanomeline Low Dose",
    )
    .title(
        "Table 14.1.10", "Baseline characteristics and exposure", "Safety population"
    )
    .save("footnotes.pdf", "footnotes.docx", "footnotes.rtf", "footnotes.xlsx")
)
