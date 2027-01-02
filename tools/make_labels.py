"""Make docs/examples/data/adsl.xpt, a SAS file with labels, from adsl.csv."""

from pathlib import Path

import pandas as pd
import pyreadstat

DATA = Path(__file__).parents[1] / "docs/examples/data"
LABELS = {
    "USUBJID": "Unique Subject Identifier",
    "TRT01P": "Planned Treatment",
    "TRT01A": "Actual Treatment",
    "TRT01AN": "Actual Treatment (N)",
    "AGE": "Age (years)",
    "AGEGR1": "Age Group",
    "SEX": "Sex",
    "RACE": "Race",
    "ETHNIC": "Ethnicity",
    "HEIGHTBL": "Baseline Height (cm)",
    "WEIGHTBL": "Baseline Weight (kg)",
    "BMIBL": "Baseline BMI (kg/m2)",
    "SAFFL": "Safety Population Flag",
    "EFFFL": "Efficacy Population Flag",
    "TRTDURD": "Days on Treatment",
    "EOSSTT": "End of Study Status",
    "DCSREAS": "Reason for Leaving the Study",
    "DTHFL": "Subject Death Flag",
    "COUNTRY": "Country",
    "SITEID": "Study Site Identifier",
    "RANDFL": "Randomized Population Flag",
    "DTHCAUS": "Cause of Death",
    "LDDTHELD": "Days from Last Dose to Death",
}

data = pd.read_csv(DATA / "adsl.csv")
pyreadstat.write_xport(
    data,
    DATA / "adsl.xpt",
    column_labels=[LABELS[c] for c in data.columns],
    file_format_version=5,
    table_name="ADSL",
)
