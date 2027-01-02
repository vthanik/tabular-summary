"""Fonts, colors and borders

`theme` sets the font and `page` its size for the whole table. `column_headers` and `cells` change only the
labels, rows or columns that you name. `borders` draws the dotted line below the first row.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(adae, where={"TRTEMFL": "Y"}, total=True)
    .add_count(
        rows={
            "Any adverse event": {},
            "Any drug-related adverse event": {"AEREL": ["PROBABLE", "POSSIBLE", None]},
            "Any severe adverse event": {"AESEV": "SEVERE"},
            "Any serious adverse event": {"AESER": "Y"},
        }
    )
    .theme(tr.Theme().font("Arial"))
    .page(fontsize=10)
    .column_headers(color="white", background="navy")
    .cells(rows="Any adverse event", bold=True)
    .cells(
        rows="Any serious adverse event",
        columns="Xanomeline Low Dose",
        color="firebrick",
    )
    .cells(columns="Total", background="#F2F2F2")
    .borders("below", rows="Any adverse event", linestyle="dotted")
    .title("Table 14.3.1.15", "Overview of adverse events", "Safety population")
    .save(
        "fonts-borders.pdf",
        "fonts-borders.docx",
        "fonts-borders.rtf",
        "fonts-borders.xlsx",
    )
)
