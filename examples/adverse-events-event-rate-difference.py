"""Rate of all events, with rate differences

Repeated events count each time. Each cell has the patients with the event, the number of events, and the events
per 100 patient-years. Use this table only if all repeated events were recorded, in the same way at every site. A
rate assumes that the risk stays the same over time. The layout follows Table 7.2 of the PHUSE paper on safety
topics of interest.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
skin = ["Pruritus", "Erythema", "Rash", "Skin irritation"]
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y", "TRTDURD": ">0"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AEDECOD": "Preferred term", "TRTDURD": "time on treatment"},
)
words = {
    "count": "events",
    "time": "TRTDURD",
    "time_unit": "days",
    "per": "100 years",
    "stats": "{n}, {events} ({rate:.1f})",
}
(
    safety.table(adae, where={"TRTEMFL": "Y", "AEDECOD": skin})
    .add_rate(rows="Any of the four events", **words)
    .add_rate("AEDECOD", sort="frequency", **words)
    .add_comparison("rate difference (ci)", reference="Placebo")
    .precision(difference=".1f")
    .page(fontsize=8)
    .title(
        "Table 14.3.1.54",
        "Four skin events per 100 patient-years, repeated events included",
        "Treated patients with a known time on treatment",
    )
    .save(
        "adverse-events-event-rate-difference.pdf",
        "adverse-events-event-rate-difference.docx",
        "adverse-events-event-rate-difference.rtf",
        "adverse-events-event-rate-difference.xlsx",
    )
)
