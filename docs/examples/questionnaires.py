"""Questionnaires completed

At each visit and over all visits, how many questionnaires were completed, how many were planned, and the
percentage. These rows count questionnaires, not subjects: `per_subject={"COMPLETE": "each"}` uses every one of a
subject. The last block counts subjects by their own percentage.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
# One row for each subject and planned questionnaire
adcoa = pd.read_csv("data/adcoa.csv")
arms = ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]
efficacy = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", where={"EFFFL": "Y"}, levels={"TRT01P": arms}
)
adcoa["COMPLETE"] = (adcoa["DONE"] == "Y").astype(int)
visits = {
    "Baseline": "Baseline",
    "Week 8": "Week 8",
    "Week 16": "Week 16",
    "Week 24": "Week 24",
    "All visits": ["Baseline", "Week 8", "Week 16", "Week 24"],
}
share = adcoa.groupby("USUBJID", as_index=False)["COMPLETE"].mean()


def percentage(complete):
    return f"{100 * complete.mean():.1f}"


(
    efficacy.table(
        adcoa,
        row_groups="AVISIT",
        per_subject={"COMPLETE": "each"},
        levels={"AVISIT": visits},
        labels={"COMPLETE": "Questionnaires"},
    )
    .add_summary(
        "COMPLETE",
        label=False,
        stats={"Completed": "{sum}", "Planned": "{n}", "Percentage": percentage},
    )
    .add_count(
        label="Subjects, by percentage completed",
        data=share,
        row_groups=[],
        rows={
            "Less than 50%": {"COMPLETE": "<0.5"},
            "50% to less than 80%": {"COMPLETE": ">=0.5, <0.8"},
            "80% or more": {"COMPLETE": ">=0.8"},
        },
    )
    .title(
        "Table 14.2.0.1",
        "Completion of the ADAS-Cog questionnaire",
        "Efficacy population",
    )
    .save(
        "questionnaires.pdf",
        "questionnaires.docx",
        "questionnaires.rtf",
        "questionnaires.xlsx",
    )
)
