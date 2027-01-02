"""Figure: Adverse events, percentage and risk difference

The left panel shows the percentage of patients in each group, and the right panel the risk difference
from placebo with its 95% confidence interval. The largest difference is at the top.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})

figure = safety.plot.dots(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
    at_least="8%",
    labels={"AEDECOD": "Adverse event"},
).add_comparison("difference (ci)", reference="Placebo")

tr.Report(figure).title(
    "Figure 14.3.1.1", "Adverse events compared with placebo", "Safety population"
).save("figure-dots.pdf", "figure-dots.docx", "figure-dots.rtf", "figure-dots.xlsx")
