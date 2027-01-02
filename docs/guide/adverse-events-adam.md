---
description: Make the adverse event tables of a clinical study report in Python from the ADaM datasets ADSL and ADAE, by system organ class and preferred term, with each subject counted once.
---

# Adverse event tables from ADaM

An adverse event table counts subjects: a subject with three headaches is one subject with a headache. The
percentages refer to all treated subjects, also those without any event. This page makes the usual tables
from ADSL (one row for each subject) and ADAE (one row for each event).

## Say who is in the table

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AEBODSYS": "System organ class", "AEDECOD": "Preferred term"},
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

`safety` holds the safety population and its treatments. Every table that you make from it has the same
columns and the same N. If your data are SAS files, [read them with their labels](subjects.md#use-the-labels-of-a-sas-file).

Then give the events to a table. Only the treatment-emergent ones belong in it:

```python
events = safety.table(adae, where={"TRTEMFL": "Y"})
```

## The overview

`rows` holds the text of each row and its condition on ADAE. The first row has no condition, `{}`, so it counts
any event:

```python
(
    events.add_count(
        rows={
            "Any adverse event": {},
            "Any drug-related adverse event": {"AEREL": ["PROBABLE", "POSSIBLE", None]},
            "Any severe adverse event": {"AESEV": "SEVERE"},
            "Any serious adverse event": {"AESER": "Y"},
            "Any adverse event leading to death": {"AEOUT": "FATAL"},
        }
    )
)
```

`None` counts events with an empty relationship as related. Your analysis plan says whether that is right
for your study.

## System organ class and preferred term

```python
terms = (
    events
    .add_count(rows="Any adverse event")
    .add_count("AEDECOD", inside="AEBODSYS", at_least="10%", sort="frequency")
)
terms
```

`rows` is the text of the first row, which counts every subject with an event. `sort="frequency"` puts the most
frequent class and term first. `at_least="10%"` keeps the terms that 10% or more of the subjects have in at least one
treatment. The counts of a class still include the terms that are not shown.

## The most severe event of each subject

```python
(
    safety.table(
        adae,
        where={"TRTEMFL": "Y"},
        per_subject={"AESEV": ["MILD", "MODERATE", "SEVERE"]},
        levels={"AESEV": {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}},
        labels={"AESEV": "Severity"},
    )
    .add_count("AESEV", inside="AEDECOD", at_least="15%", sort="frequency")
)
```

A subject with a mild and a severe rash counts once, as severe. `per_subject` lists the severities from the
lowest to the highest. `levels` gives them their text in the table.

## Check a number

`explain` says how a cell was calculated. Name its row and its column:

```python
cell = terms.explain("Application site pruritus", "Xanomeline High Dose")
cell
```

The records behind it, to look up the subjects:

=== "pandas"

    ```python
    cell.records[["USUBJID", "AEDECOD", "AESEV", "ASTDY"]].head()
    ```

=== "Polars"

    ```python
    cell.records.select("USUBJID", "AEDECOD", "AESEV", "ASTDY").head()
    ```

## Save it

```{.python .pages}
report = terms.title(
    "Table 14.3.1.2",
    "Adverse events in at least 10% of subjects in any treatment",
    "Safety population",
)
report.save("ae-terms.pdf", "ae-terms.docx", "ae-terms.rtf", "ae-terms.xlsx")
report
```

## Next steps

- [Count events](events.md): events and subjects side by side, rates by exposure, the subjects at risk
- [ADaM and SDTM data](cdisc.md): which variable goes where
- [Finished tables of adverse events](../examples/adverse-events-overview.md), each with its program and its
  PDF, Word, RTF and Excel file
