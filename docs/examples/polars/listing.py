import polars as pl

import tabsummary as ts

adsl = pl.read_csv("data/adsl.csv")
adae = pl.read_csv("data/adae.csv").sort("USUBJID", "ASTDY", maintain_order=True)
words = pl.col("AEREL", "AEOUT")
adae = adae.with_columns(
    words.str.head(1).str.to_uppercase() + words.str.slice(1).str.to_lowercase(),
    AENDY=pl.when(pl.col("AENDY") > 0)
    .then(pl.col("AENDY").cast(pl.String))
    .otherwise(pl.lit("Ongoing")),
)
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
(
    safety.listing(
        adae,
        columns=["AEDECOD", "ASTDY", "AENDY", "AEREL", "AEOUT"],
        row_groups=["USUBJID", "TRT01A"],
        where={"AESEV": "SEVERE", "TRTEMFL": "Y"},
        labels={
            "USUBJID": "Patient",
            "TRT01A": "Treatment",
            "AEDECOD": "Adverse event",
            "ASTDY": "First day",
            "AENDY": "Last day",
            "AEREL": "Related",
            "AEOUT": "Outcome",
        },
    )
    .page(width="100%", fontsize=8)
    .page_breaks(keep_together="USUBJID")
    .title("Listing 16.2.7.1", "Severe adverse events", "Safety population")
    .save("listing.pdf", "listing.docx", "listing.rtf", "listing.xlsx")
)
