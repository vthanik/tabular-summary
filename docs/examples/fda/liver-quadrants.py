"""Table 21 of the guide

The names of the quadrants are those of the guide. 100% is the subjects with all three tests. For Table 22, take alkaline
phosphatase with the limit 2 in place of ALT and AST with the limit 3.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlbhy = pd.read_csv("data/adlbhy.csv")
highest = adlbhy.pivot_table("R2ANRHI", "USUBJID", "PARAMCD", "max")
highest["ALT_AST"] = highest[["ALT", "AST"]].max(axis=1)
highest = highest.dropna().reset_index()
highest["ANY"] = (highest["BILI"] >= 2) | (highest["ALT_AST"] >= 3)
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={"TRT01A": arms},
).theme("fda")
(
    safety.table(highest, denominator="with_record", count_stats="n/N (%)")
    .add_count(
        rows={
            "Potential Hy's Law (right upper)": {"BILI": ">=2", "ALT_AST": ">=3"},
            "Cholestasis (left upper)": {"BILI": ">=2", "ALT_AST": "<3"},
            "Temple's corollary (right lower)": {"BILI": "<2", "ALT_AST": ">=3"},
            "Total": {"ANY": True},
        }
    )
    .row_labels(header="Quadrant")
    .column_headers({"Xanomeline High Dose": "Xanomeline\nHigh Dose"})
    .title(
        "Table 21",
        "Subjects in quadrants of interest for potential liver injury, "
        "safety population",
    )
    .add_footnote("Source: ADSL and ADLBHY.")
    .save(
        "liver-quadrants-fda.pdf",
        "liver-quadrants-fda.docx",
        "liver-quadrants-fda.rtf",
        "liver-quadrants-fda.xlsx",
    )
)
