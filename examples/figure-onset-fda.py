"""Figure 4 of the guide

The time to the first event, with the subjects at risk and the events below the axis.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
pruritus = adae[(adae["TRTEMFL"] == "Y") & (adae["AEDECOD"] == "Pruritus")]
first = pruritus.groupby("USUBJID")["ASTDY"].min()
adsl["ONSET"] = adsl["USUBJID"].map(first)
adsl["EVENT"] = adsl["ONSET"].notna().map({True: "Y", False: "N"})
adsl["DAYS"] = adsl["ONSET"].fillna(adsl["TRTDURD"])
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
    levels={"TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"]},
).theme("fda")

figure = (
    safety.plot.survival(
        time="DAYS", event={"EVENT": "Y"}, curve="events", time_unit="days"
    )
    .error_bars()
    .axis_table("at risk", "events")
    .x_axis(label="Days since the first dose", ticks="every 28", limits=(0, 224))
    .y_axis(label="With pruritus (%)", limits=(0, 80))
)
(
    tr.Report(figure)
    .title(
        "Figure 4", "Kaplan-Meier plot: time to onset of pruritus, safety population"
    )
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "figure-onset-fda.pdf",
        "figure-onset-fda.docx",
        "figure-onset-fda.rtf",
        "figure-onset-fda.xlsx",
    )
)
