import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv").join(
    adsl.select("USUBJID", "TRT01A", "SAFFL"), on="USUBJID"
)
events = adae.filter(
    pl.col("AEDECOD").str.starts_with("Application site"),
    SAFFL="Y",
    TRTEMFL="Y",
).with_columns(DURATION=pl.col("AENDY") - pl.col("ASTDY") + 1)
each_event = ts.table(
    events,
    count_rows=True,  # one row for each event
    columns="TRT01A",
    levels={
        "TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"],
        "AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"},
        "DURATION": {
            "1 to 7 days": "<=7",
            "8 to 30 days": ">7, <=30",
            "More than 30 days": ">30",
            "End not known": None,
        },
    },
    labels={
        "AESEV": "Severity",
        "ASTDY": "Day of onset",
        "DURATION": "Duration (days)",
    },
)
(
    each_event.add_count("AESEV")
    .add_summary("ASTDY", "DURATION", stats=["n", "mean (sd)", "median (min, max)"])
    .add_count("DURATION")
    .add_count(
        rows={
            "Probably related to the treatment": {"AEREL": "PROBABLE"},
            "Not resolved": {"AEOUT": "NOT RECOVERED/NOT RESOLVED"},
        }
    )
    .column_headers(n_text="{n} events")
    .add_footnote({"n": "number of events"})
    .title("Table 14.3.1.9", "Application site events", "Safety population")
    .save(
        "application-site-events.pdf",
        "application-site-events.docx",
        "application-site-events.rtf",
        "application-site-events.xlsx",
    )
)
