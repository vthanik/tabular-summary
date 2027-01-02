"""Drug concentrations: all statistics beside each other

One row for each time point, and a column for each statistic. The column BLQ counts the values below the
limit of quantification, which are 0 in the data. A function of your own can stand in `stats`:
`below_limit` and `sd_of_logs` get the values of one cell and return a number. `.3g` prints three
significant figures.
"""

import numpy as np
import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpc = pd.read_csv("data/adpc.csv")


def below_limit(values):
    return int((np.asarray(values) == 0).sum())


def sd_of_logs(values):
    values = np.asarray(values, dtype=float)
    return np.log(values[values > 0]).std(ddof=1) if (values > 0).sum() > 1 else None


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
        labels={"AVAL": "", "TRT01A": "Treatment", "HOUR": "Hours"},
        layout="tabular",
    )
    .add_summary(
        "AVAL",
        stats={
            "n": "n",
            "BLQ": below_limit,
            "Mean": "mean",
            "SD": "sd",
            "Mean 95% CI": "mean ci",
            "SD of logs": sd_of_logs,
            "Median": "median",
            "Min": "min",
            "Max": "max",
        },
    )
    .precision(".3g")
    .add_footnote(
        "BLQ = number of values below the limit of quantification, which count as 0."
    )
    .title(
        "Table 14.4.2",
        "Drug concentrations (ug/mL) at each time point",
        "Pharmacokinetic population",
    )
    .save(
        "concentration-statistics.pdf",
        "concentration-statistics.docx",
        "concentration-statistics.rtf",
        "concentration-statistics.xlsx",
    )
)
