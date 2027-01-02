"""Figure: Cumulative distribution of the change from baseline

At each value, the curve shows the percentage of patients with this change or a better one. A lower
cognitive score is better. The line at -4 is one possible definition of response, and the numbers below the
plot say how many patients reached it.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"CHG": "Change from baseline in ADAS-Cog (11)"},
)

figure = efficacy.plot.ecdf(
    adqs,
    "CHG",
    where={"AVISIT": "Week 24"},
    at={"4 points better": -4},
)

tr.Report(figure).title(
    "Figure 14.2.6",
    "ADAS-Cog (11): change from baseline at week 24",
    "Efficacy population",
).save("figure-ecdf.pdf", "figure-ecdf.docx", "figure-ecdf.rtf", "figure-ecdf.xlsx")
