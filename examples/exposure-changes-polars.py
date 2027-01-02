import polars as pl
import tabreport as tr

import tabsummary as ts

adsl = pl.read_csv("data/cancer_adsl.csv")
adex = pl.read_csv("data/cancer_adex.csv")  # one row for each subject and cycle
reasons = ["Adverse event", "Not compliant", "Scheduling conflict", "Other"]


def table_of(kind, name):
    changes = adex.filter(pl.col("CHANGE") == kind)
    # for each subject: how many changes, and the longest delay
    each = changes.group_by("USUBJID").agg(
        TIMES=pl.len(), LONGEST=pl.col("DELAY").max()
    )
    people = adsl.join(each, on="USUBJID", how="left").with_columns(
        pl.col("TIMES").fill_null(0)
    )
    safety = ts.subject_data(people, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
    table = (
        safety.table(
            changes,
            total=True,
            levels={"TIMES": {"0": 0, "1": 1, "2 or more": ">=2"}, "REASON": reasons},
            count_stats="n/N (%)",
        )
        .add_count(rows=f"Subjects with a dose {name}")
        .add_count(rows=f"Dose {name}s", stats="events")
        .add_count("TIMES", label=f"Dose {name}s for each subject", data=people)
    )
    if name == "delay":
        table = table.add_summary(
            "LONGEST",
            label="Longest delay (days)",
            data=people,
            stats=["n", "median", "min, max"],
        )
    return table.add_count(
        "REASON",
        label=f"Reason (% of subjects with a dose {name})",
        denominator="with_record",
    )


kinds = {
    "Delayed": "delay",
    "Missed": "omission",
    "Interrupted": "interruption",
    "Reduced": "reduction",
}
tables = [
    table_of(kind, name).title(
        f"Table 14.1.8.{number}", f"Dose {name}s", "Safety population"
    )
    for number, (kind, name) in enumerate(kinds.items(), 3)
]
tr.Report(tables).save(
    "exposure-changes.pdf",
    "exposure-changes.docx",
    "exposure-changes.rtf",
    "exposure-changes.xlsx",
)
