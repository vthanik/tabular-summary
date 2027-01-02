import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
rash = adae.filter(pl.col("TRTEMFL") == "Y", pl.col("AEDECOD") == "Rash")
rash = rash.join(adsl.select("USUBJID", "TRTDURD"), on="USUBJID").with_columns(
    LAST=pl.col("AENDY").fill_null(pl.max_horizontal("TRTDURD", "ASTDY"))
)
onset = rash.group_by("USUBJID").agg(ONSET=pl.col("ASTDY").min())
adsl = adsl.join(onset, on="USUBJID", how="left").with_columns(
    LANE=pl.lit("Time on treatment")
)
arms = {}
for arm in ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]:
    had = adsl.filter(pl.col("TRT01A") == arm)["ONSET"].is_not_null()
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
