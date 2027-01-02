"""Figure: Start and length of an event in each patient

One line for each patient who had a rash. The gray bar is the time on treatment, and the colored bars are the
events by severity. A triangle marks each start, because an event of one day is too short to see. The patient with
the earliest rash stands at the top. An event without an end date is drawn to the end of the treatment. With many
patients the figure is hard to read. The layout follows Figure 7.3 of the PHUSE paper on safety topics of interest.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
rash = adae[(adae["TRTEMFL"] == "Y") & (adae["AEDECOD"] == "Rash")]
rash = rash.merge(adsl[["USUBJID", "TRTDURD"]], on="USUBJID")
rash["LAST"] = rash["AENDY"].fillna(rash[["TRTDURD", "ASTDY"]].max(axis=1))
adsl["ONSET"] = adsl["USUBJID"].map(rash.groupby("USUBJID")["ASTDY"].min())
adsl["LANE"] = "Time on treatment"
arms = {}
for arm in ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]:
    had = adsl.loc[adsl["TRT01A"] == arm, "ONSET"].notna()
    arms[f"{arm}\n{had.sum()} of {len(had)} ({had.mean():.1%})"] = arm
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})

figure = (
    safety.plot.swimmer(
        "TRTDURD",
        where={"ONSET": "not missing"},
        panels="TRT01A",
        color="LANE",
        inner_bars={"data": rash, "start": "ASTDY", "end": "LAST", "color": "AESEV"},
        marks={"First day of a rash": {"data": rash, "day": "ASTDY"}},
        sort_by="ONSET",
        per_page=15,
        time_unit="days",
        levels={
            "TRT01A": arms,
            "AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"},
        },
        labels={
            "USUBJID": "Patient",
            "TRTDURD": "Days since the first dose",
            "AESEV": "Severity of the rash",
            "LANE": "Patient",
        },
    )
    .layout(columns=3)
    .group("Time on treatment", color="lightgray")
    .marks(marker="triangle down", color="black", markersize=4)
    .group("Mild", color="seagreen")
    .group("Moderate", color="orange")
    .group("Severe", color="firebrick")
)
(
    tr.Report(figure)
    .title("Figure 14.3.1.10", "Start and length of each rash", "Safety population")
    .save(
        "figure-event-duration.pdf",
        "figure-event-duration.docx",
        "figure-event-duration.rtf",
        "figure-event-duration.xlsx",
    )
)
