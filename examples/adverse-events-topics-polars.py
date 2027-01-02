import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
topics = {
    "Dizziness and fainting": ["Dizziness", "Syncope", "Syncope vasovagal"],
    "Tiredness": ["Fatigue", "Asthenia", "Lethargy", "Malaise", "Somnolence"],
    "Falls and injuries": ["Fall", "Contusion", "Hip fracture", "Syncope"],
}
members = pl.DataFrame(
    [(topic, term) for topic, terms in topics.items() for term in terms],
    schema=["TOPIC", "AEDECOD"],
    orient="row",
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
        adae.join(members, on="AEDECOD"),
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
