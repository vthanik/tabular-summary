import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adscreen = pl.read_csv("data/adscreen.csv")
adie = pl.read_csv("data/adie.csv")  # one row for each criterion that was not met
# Patients who were not randomized are not in adsl
everybody = (
    adscreen.select("USUBJID")
    .join(adsl, on="USUBJID", how="left")
    .with_columns(pl.col("TRT01P").fill_null("Not randomized"))
)
screened = ts.subject_data(
    everybody,
    id="USUBJID",
    by="TRT01P",
    levels={
        "TRT01P": [
            "Not randomized",
            "Placebo",
            "Xanomeline Low Dose",
            "Xanomeline High Dose",
        ]
    },
)
(
    screened.table(
        adie,
        total=True,
        levels={"IECAT": ["Inclusion criterion not met", "Exclusion criterion met"]},
    )
    .add_count(rows="Any criterion")
    .add_count("IETEST", row_groups="IECAT", label=False, sort="frequency")
    .title(
        "Table 14.1.5.1",
        "Inclusion and exclusion criteria not met",
        "All screened patients",
    )
    .save("criteria.pdf", "criteria.docx", "criteria.rtf", "criteria.xlsx")
)
