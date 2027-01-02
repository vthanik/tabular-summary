import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv")
scopes = {
    "Narrow terms": ["Rash", "Rash pruritic", "Urticaria", "Drug eruption"],
    "Broad terms": ["Erythema", "Pruritus", "Skin irritation", "Blister"],
}
scope_of = {term: scope for scope, terms in scopes.items() for term in terms}
adae = adae.with_columns(SCOPE=pl.col("AEDECOD").replace_strict(scope_of, default=None))
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": arms},
)
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y", "SCOPE": list(scopes)},
        levels={"SCOPE": list(scopes)},
        labels={"AEDECOD": "Preferred term"},
    )
    .add_count(
        rows={
            "Any narrow term": {"SCOPE": "Narrow terms"},
            "Any narrow or broad term": {},
        }
    )
    .add_count("AEDECOD", row_groups="SCOPE", sort="frequency")
    .add_comparison("difference (ci)", reference="Placebo")
    .title("Table 14.3.1.48", "Adverse events of the skin query", "Safety population")
    .save(
        "adverse-events-query.pdf",
        "adverse-events-query.docx",
        "adverse-events-query.rtf",
        "adverse-events-query.xlsx",
    )
)
