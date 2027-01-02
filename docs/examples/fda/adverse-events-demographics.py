"""Table 51 of the guide

The first row has all subjects with an event, and each row below it the subjects of one group. Table 19 is the same for one event.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
arms = ["Xanomeline High Dose", "Placebo"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRT01A": arms},
    levels={
        "TRT01A": arms,
        "SEX": {"Male": "M", "Female": "F"},
        "AGEGR1": {"18 to 64": "18-64", "65 or older": ">64"},
    },
    labels={
        "SEX": "Sex",
        "AGEGR1": "Age group, years",
        "RACE": "Race",
        "ETHNIC": "Ethnicity",
    },
).theme("fda")
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        subgroups=["SEX", "AGEGR1", "RACE", "ETHNIC"],
    )
    .add_count(rows="Any AE", stats="n/N (%)")
    .row_labels(header="Characteristic")
    .replace_text({"All subjects": "Any AE"})
    .column_headers({"Xanomeline High Dose": "Xanomeline\nHigh Dose"})
    .title(
        "Table 51",
        "Overview of adverse events by demographic subgroup, safety population",
    )
    .add_footnote("Source: ADSL and ADAE.")
    .add_footnote({"AE": "adverse event"})
    .save(
        "adverse-events-demographics-fda.pdf",
        "adverse-events-demographics-fda.docx",
        "adverse-events-demographics-fda.rtf",
        "adverse-events-demographics-fda.xlsx",
    )
)
