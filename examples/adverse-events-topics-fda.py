"""Table 31 of the guide

Each topic has its terms below it, as an OCMQ has in the guide. We made up the topics in this program. With your own
OCMQs, write `inside=["ORGSYS", "OCMQ"]` for the three levels of the guide. The largest risk difference stands first.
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
    labels={"TOPIC": "Topic", "AEDECOD": "Preferred term"},
).theme("fda")
events = adae.merge(members, on="AEDECOD")


def compared(levels=None):
    return (
        safety.table(events, where={"TRTEMFL": "Y"}, levels=levels)
        .add_count("AEDECOD", inside="TOPIC", at_least=1)
        .add_comparison("difference (ci)", reference="Placebo")
    )


numbers = compared().numbers
largest = numbers[numbers["statistic"] == "difference"].sort_values(
    "value", ascending=False, kind="stable"
)
order = {
    column: list(largest.loc[largest["column"] == column, "level"].unique())
    for column in ("TOPIC", "AEDECOD")
}
(
    compared(order)
    .column_headers(
        {
            "Xanomeline High Dose": "Xanomeline\nHigh Dose",
            "difference (ci)": "Risk difference\n% (95% CI)",
        }
    )
    .title(
        "Table 31",
        "Subjects with adverse events by topic and preferred term, safety population",
    )
    .add_footnote("Source: ADSL and ADAE.")
    .save(
        "adverse-events-topics-fda.pdf",
        "adverse-events-topics-fda.docx",
        "adverse-events-topics-fda.rtf",
        "adverse-events-topics-fda.xlsx",
    )
)
