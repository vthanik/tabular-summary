import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
narrow = {
    "Rash": "Rash",
    "Rash pruritic": "Rash",
    "Urticaria": "Rash",
    "Dizziness": "Dizziness",
    "Vertigo": "Dizziness",
    "Sinus bradycardia": "Slow heart rate",
    "Bradycardia": "Slow heart rate",
}
broad = narrow | {
    "Erythema": "Rash",
    "Blister": "Rash",
    "Syncope": "Dizziness",
    "Balance disorder": "Dizziness",
    "Atrioventricular block first degree": "Slow heart rate",
    "Atrioventricular block second degree": "Slow heart rate",
}
scopes = {"Narrow terms": narrow, "Narrow and broad terms": broad}
events = pl.concat(
    adae.with_columns(
        SCOPE=pl.lit(scope),
        TOPIC=pl.col("AEDECOD").replace_strict(terms, default=None),
    )
    for scope, terms in scopes.items()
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
        events.drop_nulls("TOPIC"),
        columns=["SCOPE", "TRT01A"],
        where={"TRTEMFL": "Y"},
        per_subject={"SCOPE": "each"},
        levels={"SCOPE": list(scopes)},
        labels={"TOPIC": "Topic"},
    )
    .add_count("TOPIC")
    .add_comparison("difference (ci)", reference="Placebo")
    .title(
        "Table 14.3.1.50",
        "Adverse events by topic, narrow and broad terms",
        "Safety population",
    )
    .save(
        "adverse-events-narrow-broad.pdf",
        "adverse-events-narrow-broad.docx",
        "adverse-events-narrow-broad.rtf",
        "adverse-events-narrow-broad.xlsx",
    )
)
