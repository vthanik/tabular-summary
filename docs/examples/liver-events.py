"""Liver events

Patients with high liver values are followed closely. A stopping event ends the treatment, and after a
monitoring event the treatment continues. In the first part, 100% is all subjects of the treatment. The last two
parts describe only the subjects with this kind of event, and 100% is those with a value. The data are
simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adliver = pd.read_csv("data/adliver.csv")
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
