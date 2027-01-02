"""Overall survival by subgroup

One row per subgroup, with the deaths and the number of patients, and the hazard ratio. The p-value for interaction
tests whether the treatment effect differs between the subgroups.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
efficacy = ts.subject_data(adsl, id="USUBJID", by="TRT01P", where={"ITTFL": "Y"})
(
    efficacy.table(
        adtte,
        where={"PARAMCD": "OS"},
        subgroups=["SEX", "STAGE", "ECOG"],
        levels={"SEX": {"Women": "F", "Men": "M"}},
        labels={
            "SEX": "Sex",
            "STAGE": "Stage",
            "ECOG": "ECOG score",
        },
    )
    .add_survival(time="AVAL", time_unit="months", event={"CNSR": 0}, stats="events/n")
    .add_comparison(
        "hazard ratio (ci)", "interaction p-value", reference="Chemotherapy"
    )
    .row_labels(header="Subgroup")
    .title("Table 14.2.3", "Overall survival by subgroup", "Full analysis set")
    .save("subgroups.pdf", "subgroups.docx", "subgroups.rtf", "subgroups.xlsx")
)
