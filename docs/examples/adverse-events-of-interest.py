"""One adverse event of interest: characteristics, outcome, severity and action

All details of one kind of event, here events of the immune system. The blocks below the first one are
shown twice: first 100% is all subjects, then 100% is the subjects with the event, as the labels say.
The worst outcome and the highest grade count each subject once. A subject can have several actions. The
data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
outcomes = [
    "Recovered",
    "Recovering",
    "Recovered with sequelae",
    "Not recovered",
    "Fatal",
]
actions = [
    "Dose not changed",
    "Dose reduced",
    "Drug interrupted",
    "Drug withdrawn",
    "Not applicable",
]
grades = {f"Grade {grade}": grade for grade in range(1, 6)}
characteristics = {
    "Serious": {"AESER": "Y"},
    "Related to study treatment": {"AEREL": "Y"},
    "Led to discontinuation of treatment": {"AEACN": "Drug withdrawn"},
}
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
for words, base in {
    "% of all subjects": "column_n",
    "% of subjects with the event": "with_record",
}.items():
    table = (
        table.add_count(
            label=f"Event characteristics ({words})",
            rows=characteristics,
            denominator=base,
        )
        .add_count(
            "AEOUT",
            label=f"Worst outcome ({words})",
            per_subject={"AEOUT": outcomes},
            denominator=base,
        )
        .add_count(
            "AETOXGR",
            label=f"Highest grade ({words})",
            per_subject={"AETOXGR": "highest"},
            denominator=base,
        )
        .add_count("AEACN", label=f"Action taken ({words})", denominator=base)
    )
# The labels of the blocks say what 100% is, so the note about it is removed.
table.replace_text(
    {"Where 100 % is not N, it is the subjects with a record.": ""}
).title("Table 14.3.1.12", "Immune-mediated adverse events", "Safety population").save(
    "adverse-events-of-interest.pdf",
    "adverse-events-of-interest.docx",
    "adverse-events-of-interest.rtf",
    "adverse-events-of-interest.xlsx",
)
