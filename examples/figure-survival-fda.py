"""Figure 1 of the guide

The time to the end of the treatment, with the subjects at risk and the events below the axis. An event is a subject who did
not complete the study, on the day of the last dose. Figure 13 is the same for the time to the last follow-up.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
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
        time="TRTDURD",
        event={"EOSSTT": "DISCONTINUED"},
        curve="events",
        time_unit="days",
    )
    .error_bars()
    .axis_table("at risk", "events")
    .x_axis(label="Days since the first dose", ticks="every 28", limits=(0, 224))
    .y_axis(label="Treatment stopped (%)", limits=(0, 100))
)
(
    tr.Report(figure)
    .title(
        "Figure 1",
        "Kaplan-Meier plot: time to permanent discontinuation of treatment, "
        "safety population",
    )
    .add_footnote("Source: ADSL.")
    .save(
        "figure-survival-fda.pdf",
        "figure-survival-fda.docx",
        "figure-survival-fda.rtf",
        "figure-survival-fda.xlsx",
    )
)
