import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adliver = pd.read_csv("data/adliver.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)

table = safety.table(
    adliver,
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

# 100% is all subjects of the treatment
subjects = table.add_count(rows="Any liver event")
subjects = subjects.add_count(rows="Stopping event", where={"KIND": "Stopping"})
subjects = subjects.add_count(
    rows="Monitoring event only", where={"KIND": "Monitoring"}
)

# 100% is the subjects with a stopping event and a value
stopping = table.add_count(
    "STARTED", where={"KIND": "Stopping"}, denominator="with_value"
)
stopping = stopping.add_count(
    "RESOLVED", where={"KIND": "Stopping"}, denominator="with_value"
)
stopping = stopping.add_count(
    "RESTART", where={"KIND": "Stopping"}, denominator="with_value"
)

# 100% is the subjects with a monitoring event and a value
monitoring = table.add_count(
    "STARTED", where={"KIND": "Monitoring"}, denominator="with_value"
)
monitoring = monitoring.add_count(
    "RESOLVED", where={"KIND": "Monitoring"}, denominator="with_value"
)

table = ts.concat(
    {
        "Subjects with an event": subjects,
        "Stopping events": stopping,
        "Monitoring events": monitoring,
    }
)
table = table.title("Table 14.3.4.20", "Liver events", "Safety population")
table.save(
    "liver-events.pdf", "liver-events.docx", "liver-events.rtf", "liver-events.xlsx"
)
