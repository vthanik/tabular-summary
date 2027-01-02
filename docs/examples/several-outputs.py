"""Several tables and a figure in one file

`tr.Report` takes a list of tables and figures. Each starts on a new page and keeps its own title, and the
page numbers continue. `save` then writes all of them to one file. To save a single one, use
`reports[0].save("table.pdf")`.
"""

import pandas as pd
import tabreport as tr

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
people = (
    safety.table(
        levels={"SEX": {"Female": "F", "Male": "M"}},
        labels={"AGE": "Age (years)", "SEX": "Sex"},
    )
    .add_summary("AGE", stats=["n", "mean (sd)", "median", "min, max"])
    .add_count("SEX")
)
events = safety.table(
    adae, where={"TRTEMFL": "Y"}, labels={"AEDECOD": "Preferred term"}
).add_count("AEDECOD", at_least="12%", sort="frequency")
bars = safety.plot.dots(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
    at_least="12%",
    labels={"AEDECOD": "Adverse event"},
).add_comparison("difference (ci)", reference="Placebo")
reports = [
    people.title("Table 14.1.9", "Age and sex", "Safety population"),
    events.title(
        "Table 14.3.1.13", "Most frequent adverse events", "Safety population"
    ),
    tr.Report(bars).title(
        "Figure 14.3.1.8", "Most frequent adverse events", "Safety population"
    ),
]
tr.Report(reports).page_header(right="Page {page} of {pages}").save(
    "several-outputs.pdf",
    "several-outputs.docx",
    "several-outputs.rtf",
    "several-outputs.xlsx",
)
