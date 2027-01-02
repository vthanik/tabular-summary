import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adliver = pl.read_csv("data/adliver.csv")
arms = ["Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y", "TRT01A": arms}
)
table = safety.table(
    adliver,
    denominator="with_value",
    levels={
        "STARTED": ["On treatment", "After treatment"],
        "RESOLVED": ["Yes", "No", "No follow-up"],
        "RESTART": ["Yes", "No"],
    },
    labels={
        "STARTED": "Start of the event",
        "RESOLVED": "Resolved",
        "RESTART": "Treatment started again",
    },
    count_stats="n/N (%)",
)
(
    ts.concat(
        {
            "Subjects with an event": table.add_count(
                rows={
                    "Any liver event": {},
                    "Stopping event": {"KIND": "Stopping"},
                    "Monitoring event only": {"KIND": "Monitoring"},
                },
                denominator="column_n",
            ),
            "Stopping events": table.add_count(
                "STARTED",
                "RESOLVED",
                "RESTART",
                where={"KIND": "Stopping"},
            ),
            "Monitoring events": table.add_count(
                "STARTED",
                "RESOLVED",
                where={"KIND": "Monitoring"},
            ),
        }
    )
    .title("Table 14.3.4.20", "Liver events", "Safety population")
    .save(
        "liver-events.pdf", "liver-events.docx", "liver-events.rtf", "liver-events.xlsx"
    )
)
