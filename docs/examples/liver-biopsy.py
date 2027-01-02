"""Liver biopsy and imaging

Only some patients have a biopsy or a scan. One block counts them, and 100% is all patients of the treatment.
The block below it describes only these patients, and they are 100%. The data are simulated.
"""

import pandas as pd

import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adliver = pd.read_csv("data/adliver.csv")
arms = ["Xanomeline Low Dose", "Xanomeline High Dose"]
safety = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y", "TRT01A": arms}
)
result = ["Normal", "Abnormal"]
table = safety.table(
    adliver,
    denominator="with_value",
    levels={
        "DIAGNOS": result,
        "SCANRES": result,
        "SCAN": ["Ultrasound", "MRI", "Other"],
    },
    labels={
        "BIOPSY": "Days from the event to the biopsy",
        "DIAGNOS": "Result",
        "SCAN": "Method",
        "SCANRES": "Result",
    },
    count_stats="n/N (%)",
)
(
    ts.concat(
        {
            "Biopsy": table.add_count(
                rows="Subjects with a liver biopsy",
                where={"DIAGNOS": "not missing"},
                denominator="column_n",
            ),
            "Of the subjects with a biopsy": table.add_summary("BIOPSY").add_count(
                "DIAGNOS"
            ),
            "Imaging": table.add_count(
                rows="Subjects with a scan of the liver",
                where={"SCANRES": "not missing"},
                denominator="column_n",
            ),
            "Of the subjects with a scan": table.add_count("SCAN", "SCANRES"),
        }
    )
    .title("Table 14.3.4.21", "Liver biopsy and imaging", "Safety population")
    .save(
        "liver-biopsy.pdf", "liver-biopsy.docx", "liver-biopsy.rtf", "liver-biopsy.xlsx"
    )
)
