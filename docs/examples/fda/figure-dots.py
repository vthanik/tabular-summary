"""Figure 2 of the guide

The percentages at the left, and the risk difference with its 95% confidence interval at the right. The guide shows
the system organ classes: write `"AEBODSYS"` in place of `"AEDECOD"`. Here the rows are the preferred terms.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
).theme("fda")

figure = safety.plot.dots(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={"TRT01A": ["Xanomeline High Dose", "Placebo"]},
    at_least="8%",
    labels={"AEDECOD": "Adverse event"},
).add_comparison("difference (ci)", reference="Placebo")
(
    tr.Report(figure)
    .title(
        "Figure 2", "Subjects with adverse events by preferred term, safety population"
    )
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "figure-dots-fda.pdf",
        "figure-dots-fda.docx",
        "figure-dots-fda.rtf",
        "figure-dots-fda.xlsx",
    )
)
