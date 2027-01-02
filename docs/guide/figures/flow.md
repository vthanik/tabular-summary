# Patient flow, overlap and missing data

These figures show how subjects move through a study, which characteristics they share, and which values
are missing.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adlb = pd.read_csv("data/adlb.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    labels={"TRT01A": "Treatment"},
)
```

## CONSORT flow diagram

CONSORT recommends a flow diagram for every randomized trial. The data need one row per subject. Here they
contain only randomized subjects, so the numbers assessed and excluded are given as counts:

```python
ts.plot.flow(
    adsl,
    id="USUBJID",
    by="TRT01P",
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    assessed=306,
    excluded={"Screening failure": 52},
    received={"SAFFL": "Y"},
    stopped="DCSREAS",
    analyzed={"SAFFL": "Y"},
)
```

`stopped` names the variable with the reason for discontinuation, here `DCSREAS`. It is empty for subjects
who completed the study. The counts must be consistent. If they are not, an error shows where they
differ.

All texts and colors can be changed, see [the page of the figure](../../reference/plot/flow.md#change-the-texts).

## Sankey diagram: changes between categories

Each bar is a category at a visit, and each band shows the subjects who move to a category at the next
visit:

```python
safety.plot.sankey(
    adlb,
    "ANRIND",
    x="AVISIT",
    where={"PARAMCD": "CREAT"},
    levels={"ANRIND": {"Low": "LOW", "Normal": "NORMAL", "High": "HIGH"}},
)
```

Subjects without a value at a visit are shown as `Missing`, so every visit has the same total.

## Sunburst chart: parts of a whole

The inner ring shows the system organ classes and the outer ring the preferred terms. `unit="events"`
counts every row, so these are events and not subjects:

```python
ts.plot.sunburst(
    adae,
    ["AEBODSYS", "AEDECOD"],
    where={"TRTEMFL": "Y"},
    unit="events",
    combine_below=0.02,
)
```

Parts smaller than 2% of the whole are combined as `Other`. The default limit is 1%, or 2% with three rings.
`combine_below=0` shows all parts of the outer ring, and the inner ring still shows at most 8 categories and `Other`. `by`
creates one picture for each group.

## Venn diagram: two or three sets

How many subjects had both adverse events? Each subject is counted once, in exactly one area:

```python
safety.plot.venn(
    adae,
    {
        "Itching": {"AEDECOD": ["Pruritus", "Application site pruritus"]},
        "Redness": {"AEDECOD": ["Erythema", "Application site erythema"]},
    },
    where={"TRTEMFL": "Y"},
)
```

## UpSet plot: four sets or more

Each column is one combination, with a dot for each adverse event it includes:

```python
safety.plot.upset(
    adae,
    {
        "Itching": {"AEDECOD": ["Pruritus", "Application site pruritus"]},
        "Redness": {"AEDECOD": ["Erythema", "Application site erythema"]},
        "Rash": {"AEDECOD": "Rash"},
        "Dizziness": {"AEDECOD": "Dizziness"},
        "Nausea": {"AEDECOD": "Nausea"},
    },
    where={"TRTEMFL": "Y"},
    top=12,
)
```

## Patterns of missing values

Each row is a pattern: the visits at which subjects have a value, and the number of subjects with this
pattern:

```python
safety.plot.missing(
    advs,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "SYSBP"},
    labels={"AVISIT": "Visit", "AVAL": "Systolic blood pressure"},
)
```

Without `x`, the figure compares the variables of one data set, for example
`ts.plot.missing(adsl)`.

## Parameters

All parameters: [`ts.plot.flow`](../../reference/plot/flow.md), [`ts.plot.sankey`](../../reference/plot/sankey.md), [`ts.plot.sunburst`](../../reference/plot/sunburst.md), [`ts.plot.venn`](../../reference/plot/venn.md), [`ts.plot.upset`](../../reference/plot/upset.md), [`ts.plot.missing`](../../reference/plot/missing.md). For colors, axes
and reference lines, see [Change the appearance](../figures.md#change-the-appearance).
