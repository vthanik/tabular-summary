"""The first of the four tables, the dose delays, step by step."""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adex = pd.read_csv("data/cancer_adex.csv")  # one row for each subject and cycle
delays = adex[adex["CHANGE"] == "Delayed"]
# For each subject: how many delays, and the longest one
each = delays.groupby("USUBJID", as_index=False).agg(
    TIMES=("CYCLE", "size"), LONGEST=("DELAY", "max")
)
people = adsl.merge(each, how="left")
people["TIMES"] = people["TIMES"].fillna(0)  # no delay
reasons = ["Adverse event", "Not compliant", "Scheduling conflict", "Other"]
safety = ts.subject_data(people, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
(
    safety.table(
        delays,
        total=True,
        levels={
            "TIMES": {"0": 0, "1": 1, "2 or more": ">=2"},
            "REASON": reasons,
        },
        count_stats="n/N (%)",
    )
    .add_count(rows="Subjects with a dose delay")
    .add_count(rows="Dose delays", stats="events")
    .add_count("TIMES", label="Dose delays for each subject", data=people)
    .add_summary(
        "LONGEST",
        label="Longest delay (days)",
        data=people,
        stats=["n", "median", "min, max"],
    )
    .add_count(
        "REASON",
        label="Reason (% of subjects with a dose delay)",
        denominator="with_record",
    )
    .title("Table 14.1.8.3", "Dose delays", "Safety population")
    .save("dose-delays.pdf", "dose-delays.xlsx")
)
