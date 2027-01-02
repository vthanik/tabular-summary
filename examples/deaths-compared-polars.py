import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/cancer_adsl.csv")
adae = pl.read_csv("data/cancer_adae.csv")
fatal = adae.filter(pl.col("AEOUT") == "Fatal")
adsl = adsl.with_columns(
    DIED=pl.col("DTHMONTH").is_not_null(),
    AFTER=pl.col("DTHMONTH") - pl.col("TRTDURM"),
    FATALAE=pl.col("USUBJID").is_in(fatal["USUBJID"].to_list()),
)
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["New drug", "Chemotherapy"]},
    labels={"AEDECOD": "Preferred term"},
)
deaths = (
    safety.table()
    .add_count(rows="All deaths", where={"DIED": True})
    .add_count(
        label="Time of death",
        rows={
            "Death in the treatment phase": {"AFTER": "<=3"},
            "Death in the follow-up": {"AFTER": ">3"},
        },
    )
    .add_count(
        label="Cause of death",
        rows={
            "Death from an adverse event": {"DIED": True, "FATALAE": True},
            "Death from the disease under study": {"DIED": True, "FATALAE": False},
        },
    )
)
events = (
    safety.table(fatal).add_count(rows="Any fatal adverse event").add_count("AEDECOD")
)
(
    ts.concat({"": deaths, "Adverse events with a fatal outcome": events})
    .add_comparison("difference (ci)", reference="Chemotherapy")
    .title("Table 14.3.2.4", "Deaths with risk differences", "Safety population")
    .save(
        "deaths-compared.pdf",
        "deaths-compared.docx",
        "deaths-compared.rtf",
        "deaths-compared.xlsx",
    )
)
