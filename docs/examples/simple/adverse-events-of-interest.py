import pandas as pd

import tabsummary as ts

# The data: one row for each subject in adsl, one row for each event in adae
adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})

# The order of the rows. The last outcome is the worst one.
outcomes = [
    "Recovered",
    "Recovering",
    "Recovered with sequelae",
    "Not recovered",
    "Fatal",
]
grades = {"Grade 1": 1, "Grade 2": 2, "Grade 3": 3, "Grade 4": 4, "Grade 5": 5}
actions = [
    "Dose not changed",
    "Dose reduced",
    "Drug interrupted",
    "Drug withdrawn",
    "Not applicable",
]

characteristics = {
    "Serious": {"AESER": "Y"},
    "Related to study treatment": {"AEREL": "Y"},
    "Led to discontinuation of treatment": {"AEACN": "Drug withdrawn"},
}

# The first two rows: subjects and events
table = (
    safety.table(
        adae,
        where={"AESI": "Immune-mediated"},
        total=True,
        levels={"AEOUT": outcomes, "AETOXGR": grades, "AEACN": actions},
        labels={"AEOUT": "Worst outcome"},
        count_stats="n/N (%)",
    )
    .add_count(rows="Subjects with the event")
    .add_count(rows="Number of events", stats="events")
)

# Percentages of all subjects
table = (
    table.add_count(
        label="Event characteristics (% of all subjects)", rows=characteristics
    )
    .add_count(
        "AEOUT",
        label="Worst outcome (% of all subjects)",
        per_subject={"AEOUT": outcomes},
    )
    .add_count(
        "AETOXGR",
        label="Highest grade (% of all subjects)",
        per_subject={"AETOXGR": "highest"},
    )
    .add_count("AEACN", label="Action taken (% of all subjects)")
)

# The same four blocks, as percentages of the subjects with the event
table = (
    table.add_count(
        label="Event characteristics (% of subjects with the event)",
        rows=characteristics,
        denominator="with_record",
    )
    .add_count(
        "AEOUT",
        label="Worst outcome (% of subjects with the event)",
        per_subject={"AEOUT": outcomes},
        denominator="with_record",
    )
    .add_count(
        "AETOXGR",
        label="Highest grade (% of subjects with the event)",
        per_subject={"AETOXGR": "highest"},
        denominator="with_record",
    )
    .add_count(
        "AEACN",
        label="Action taken (% of subjects with the event)",
        denominator="with_record",
    )
)

# The labels of the blocks say what 100% is, so the note about it is removed.
table = table.replace_text(
    {"Where 100 % is not N, it is the subjects with a record.": ""}
)

table = table.title(
    "Table 14.3.1.12", "Immune-mediated adverse events", "Safety population"
)
table.save(
    "adverse-events-of-interest.pdf",
    "adverse-events-of-interest.docx",
    "adverse-events-of-interest.rtf",
    "adverse-events-of-interest.xlsx",
)
