"""Table 28 of the guide

One cell has the subjects with the event, the incidence rate and its 95% confidence interval: `n (IR) [95% CI]`. The
guide leaves the rows of the classes empty, and here they have numbers too. Table 25 has the same two columns for the terms
that a review team chose. Tables 23, 24, 26 and 27 have one column each. Our data have no open-label extension, so the
first 84 days stand for the controlled period.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adsl = adsl[adsl["TRTDURD"].notna() & (adsl["TRT01A"] != "Placebo")]
periods = pd.concat(
    [
        adsl.assign(PERIOD="Controlled period", DAYS=adsl["TRTDURD"].clip(upper=84)),
        adsl.assign(PERIOD="Any time", DAYS=adsl["TRTDURD"]),
    ]
)
events = adae.merge(periods[["USUBJID", "PERIOD"]], on="USUBJID")
late = (events["PERIOD"] == "Controlled period") & (events["ASTDY"] > 84)
safety = ts.subject_data(
    periods,
    id="USUBJID",
    by="PERIOD",
    where={"SAFFL": "Y"},
    levels={"PERIOD": ["Controlled period", "Any time"]},
    labels={
        "AEBODSYS": "System organ class",
        "AEDECOD": "Preferred term",
        "DAYS": "days at risk in the period",
    },
    crossover=True,
).theme("fda")
(
    safety.table(events[~late], where={"TRTEMFL": "Y"})
    .add_rate(
        "AEDECOD",
        inside="AEBODSYS",
        count="subjects",
        time="DAYS",
        time_unit="days",
        until="ASTDY",
        per="100 years",
        stats="{n} ({rate:.1f}) [{rate ci:.1f}]",
        at_least="8%",
    )
    .stat_labels({"{n} ({rate:.1f}) [{rate ci:.1f}]": "n (IR) [95% CI]"})
    .title(
        "Table 28",
        "Subjects receiving xanomeline with common adverse events, by system organ class "
        "and preferred term",
    )
    .add_footnote("Source: ADSL and ADAE.")
    .add_footnote({"IR": "incidence rate per 100 person-years"})
    .save(
        "adverse-events-rate-periods-fda.pdf",
        "adverse-events-rate-periods-fda.docx",
        "adverse-events-rate-periods-fda.rtf",
        "adverse-events-rate-periods-fda.xlsx",
    )
)
