"""Drug concentration by time after the dose

Each row is a planned sampling time, and the statistics stand in columns. Values below the limit of
quantification count as 0. The geometric mean needs values above 0, so it is not estimable (NE) before
the dose. The concentrations of the high dose are partly simulated: 1.5 times those in the public file.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpc = pd.read_csv("data/adpc.csv")
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    treated.table(
        adpc,
        stats_in_columns=True,
        row_groups=["TRT01A", "HOUR"],
        labels={"AVAL": "Concentration"},
    )
    .add_summary(
        "AVAL",
        stats=[
            "n",
            "mean",
            "sd",
            "median",
            "min",
            "max",
            "geometric mean",
            "geometric cv",
        ],
    )
    .precision(".3g")
    .row_labels(header="Hours after the dose")
    .title(
        "Table 14.4.2",
        "Plasma concentration (ug/mL) by time after the dose",
        "Treated patients",
    )
    .save(
        "concentration-time.pdf",
        "concentration-time.docx",
        "concentration-time.rtf",
        "concentration-time.xlsx",
    )
)
