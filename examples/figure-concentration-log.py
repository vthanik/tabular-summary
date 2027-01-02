"""Figure: Mean concentration, linear and logarithmic

The same means on two scales. The linear axis shows the peak with the standard deviation, and the logarithmic
axis shows how the drug leaves the blood: a straight line is a constant half-life. The layout follows Figure 7-7
of the PHUSE paper WP-040 on pharmacokinetics. The high dose is partly simulated.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpc = pd.read_csv("data/adpc.csv")
doses = ["Xanomeline Low Dose", "Xanomeline High Dose"]
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": doses},
    levels={"TRT01A": doses},
    labels={"TRT01A": "Treatment"},
)
linear = (
    treated.plot.concentration(adpc, "AVAL", x="HOUR")
    .x_axis(label="Hours after the dose", ticks="every 4")
    .y_axis(label="Mean (SD), ug/mL")
    .axis_table(visible=False)
)
# A logarithmic axis has no zero, so the sample before the dose is left out
logarithmic = (
    treated.plot.concentration(adpc, "AVAL", x="HOUR", where={"HOUR": ">0"})
    .x_axis(label="Hours after the dose", ticks="every 4")
    .y_axis(label="Mean (SD), ug/mL, logarithmic", scale="log")
    .axis_table(visible=False)
)
figure = ts.plot.combine([linear, logarithmic]).layout(width=9, height=4.5)

tr.Report(figure).title(
    "Figure 14.4.3", "Mean drug concentration", "Pharmacokinetic population"
).save(
    "figure-concentration-log.pdf",
    "figure-concentration-log.docx",
    "figure-concentration-log.rtf",
    "figure-concentration-log.xlsx",
)
