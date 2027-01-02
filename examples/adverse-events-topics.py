"""Adverse events in groups of similar terms

Several preferred terms can describe one problem, such as tiredness. Then each term looks rare, and nobody sees
the problem. Here the terms are joined into topics, and each topic has its terms below it. A term can belong to two
topics: `merge` gives its events a row for each. A patient counts once in each row, so never add up the topics. The
FDA groups terms in this way (OCMQ), and so does Table 12.11 of the PHUSE paper on adverse events. We made up the
topics in this program.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
topics = {
    "Dizziness and fainting": ["Dizziness", "Syncope", "Syncope vasovagal"],
    "Tiredness": ["Fatigue", "Asthenia", "Lethargy", "Malaise", "Somnolence"],
    "Falls and injuries": ["Fall", "Contusion", "Hip fracture", "Syncope"],
}
members = pd.DataFrame(
    [(topic, term) for topic, terms in topics.items() for term in terms],
    columns=["TOPIC", "AEDECOD"],
)
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
)
(
    safety.table(
        adae.merge(members, on="AEDECOD"),
        where={"TRTEMFL": "Y"},
        labels={"TOPIC": "Topic", "AEDECOD": "Preferred term"},
    )
    .add_count("AEDECOD", inside="TOPIC", sort="frequency")
    .add_comparison("difference (ci)", reference="Placebo")
    .title("Table 14.3.1.49", "Adverse events by topic", "Safety population")
    .save(
        "adverse-events-topics.pdf",
        "adverse-events-topics.docx",
        "adverse-events-topics.rtf",
        "adverse-events-topics.xlsx",
    )
)
