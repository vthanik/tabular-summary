import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adae = pd.read_csv("data/cancer_adae.csv")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})

# The conditions of the four rows with events
events = {
    "Number of serious events": {},
    "Number of related serious events": {"AEREL": "Y"},
    "Number of fatal serious events": {"AEOUT": "Fatal"},
    "Number of related fatal serious events": {"AEREL": "Y", "AEOUT": "Fatal"},
}

# All terms together
together = safety.table(adae, where={"AESER": "Y"}, total=True)
together = together.add_count(rows="Number of subjects with serious events")
together = together.add_count(rows=events, stats="events")

# The same rows for each term
each_term = safety.table(
    adae, where={"AESER": "Y"}, total=True, row_groups=["AEBODSYS", "AEDECOD"]
)
each_term = each_term.add_count(rows="Number of subjects with serious events")
each_term = each_term.add_count(rows=events, stats="events")

table = ts.concat({"Any serious adverse event": together, "": each_term})
table = table.row_labels(header="System organ class, preferred term")
table = table.title(
    "Table 14.3.2.2",
    "Serious adverse events by system organ class and preferred term",
    "Safety population",
)
table.save(
    "serious-adverse-events.pdf",
    "serious-adverse-events.docx",
    "serious-adverse-events.rtf",
    "serious-adverse-events.xlsx",
)
