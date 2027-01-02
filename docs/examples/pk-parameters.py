"""Pharmacokinetic parameters: all statistics

The full list of statistics for each parameter: the usual ones, the geometric ones, and the SD of the
logarithms. The last one is a function of your own. It gets the values of a treatment and returns a number.
"""

import numpy as np
import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adpp = pd.read_csv("data/adpp.csv")
treated = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)


def sd_of_logs(values):
    return np.log(values).std(ddof=1)


(
    treated.table(
        adpp,
        row_groups="PARAM",
        where={"PARAMCD": ["AUCLST", "CMAX", "LAMZHL"]},
        labels={"AVAL": "", "PARAM": "Parameter"},
    )
    .add_summary(
        "AVAL",
        stats={
            "n": "n",
            "Mean": "mean",
            "Mean 95% CI": "mean ci",
            "SD": "sd",
            "Median": "median",
            "Min, Max": "min, max",
            "Geometric mean": "geometric mean",
            "Geometric mean 95% CI": "geometric mean ci",
            "Geometric CV %": "geometric cv",
            "SD of logs": sd_of_logs,
        },
    )
    .precision(".3g")
    .page_breaks(keep_together="PARAM")
    .title(
        "Table 14.4.3",
        "Pharmacokinetic parameters: all statistics",
        "Pharmacokinetic population",
    )
    .save(
        "pk-parameters.pdf",
        "pk-parameters.docx",
        "pk-parameters.rtf",
        "pk-parameters.xlsx",
    )
)
