{{signature}}

## See also

| | |
|---|---|
| [`Table.add_summary`](../table/add_summary.md) | Descriptive statistics of the subjects |
| [`plot.upset`](upset.md) | Overlap of many sets |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Patient flow, overlap and missing data](../../guide/figures/flow.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject or, with `x`, one row for each subject and visit.
    After [`ts.subject_data`](../subject_data.md), a subject without any row counts as missing.

`columns`
:   Variables to check. Only empty cells are missing. Name codes such as 999 in
    [`na_values`](index.md#na_values-values-that-stand-for-a-missing-one): `na_values={"AGE": [999]}`.

    - Default: all variables with missing values. A note counts the others.
    - One variable, together with `x`, for example `columns="AVAL"`.
    - A list of variables, for example `columns=["cholesterol", "triglycerides"]`. They are shown even if
      no value is missing.

`x`
:   Variable with the visit, for example `x="AVISIT"`. The figure then shows at which visits the value
    is missing. A visit without a row counts as missing. Needs a single variable in `columns`. Select
    the visits with `levels`. A note counts the subjects without any value from some visit on, who
    usually left the study. Subjects without a value at any visit are part of this number.

`by`
:   Variable with the groups, for example `by="TRT01A"`. Each group has its own column of numbers at the
    right and its own row of percents below. If they have no room, the figure counts the patterns in
    all subjects together, and a note says so.

`top`
:   Number of patterns with a row of their own, the most common first: `top=3`. The others share
    the last row, which gives their number. Default: 15.

`sort`
:   Order of the patterns, from top to bottom. The row that several patterns share stays the last one.

    - `"subjects"`: most subjects first. This is the default.
    - `"missing"`: by the number of missing values in the pattern, subjects without any first.
    - A list, for example `sort=["missing", "subjects"]`: by the first one, and then by the next.

`ascending`
:   Direction of `sort`. `True`: the smallest number first. `False`: the largest. With a list in `sort`, one
    for each. Default: `False` for `"subjects"` and `True` for `"missing"`.

`total`
:   `True` adds a group with all subjects. A text gives it a name, for example `total="All subjects"`.

## Examples

`liver` has one row for each of 312 subjects with a liver disease. The other data come
from a public CDISC study, except the ECG data, which are simulated. They have one row for each subject, test
and visit: `advs` the vital signs, `adlb` the laboratory tests, `adeg` the QTcF interval of the ECG, and
`adqs` a cognitive score.

```python
import pandas as pd
import tabsummary as ts

liver = pd.read_csv("data/liver.csv")
adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
adlb = pd.read_csv("data/adlb.csv")
adeg = pd.read_csv("data/adeg.csv")
adqs = pd.read_csv("data/adqs.csv")
```

### All variables of a table

Each row is a pattern. A dark cell means that the value is missing. The number of subjects with
the pattern is on the right, and the percent of missing values of each variable is below. Variables
without missing values are not shown.

```python
ts.plot.missing(liver, id="patient")
```

### `columns=`: select variables

The values of these two are often missing together:

```python
ts.plot.missing(liver, columns=["cholesterol", "triglycerides"], id="patient")
```

### `x=`: one value at each visit

Write one variable, and the variable with the visits in `x`. A subject without a row at
a visit counts as missing:

```python
everybody = ts.subject_data(adsl, id="USUBJID", where={"SAFFL": "Y"})
everybody.plot.missing(
    advs,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "SYSBP"},
    labels={"AVISIT": "Visit", "AVAL": "Systolic blood pressure"},
)
```

### `by=`: count within each group

Each group has its own column at the right, with the percent of its subjects. The rows `Missing (%)`
below show how the missing values increase from visit to visit. At week 24, 31.4% are missing with
placebo and 71.9% with the low dose:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
safety.plot.missing(
    adeg, "AVAL", x="AVISIT", labels={"AVISIT": "Visit", "AVAL": "QTcF interval"}
)
```

### `total=`: a group with all subjects

A row with only dark cells stands for subjects who never had the test. The note counts them as missing from one
visit onward:

```python
safety.plot.missing(
    adqs,
    "AVAL",
    x="AVISIT",
    total="All subjects",
    labels={"AVISIT": "Visit", "AVAL": "ADAS-Cog (11)"},
)
```

### `levels=`: combine groups

A group that contains others has its own column at the right and its own row below:

```python
safety.plot.missing(
    adqs,
    "AVAL",
    x="AVISIT",
    levels={
        "TRT01A": {
            "Placebo": "Placebo",
            "Xanomeline Low Dose": "Xanomeline Low Dose",
            "Xanomeline High Dose": "Xanomeline High Dose",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
    labels={"AVISIT": "Visit", "AVAL": "ADAS-Cog (11)"},
)
```

### `levels=`: choose the visits

The key is the new name, and the value the one in the data:

```python
safety.plot.missing(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "BILI"},
    labels={"AVISIT": "Visit", "AVAL": "Bilirubin"},
    levels={"AVISIT": {"Start": "Baseline", "Week 8": "Week 8", "End": "Week 24"}},
)
```

### `top=`: frequent patterns only

By default, 15 patterns have their own row. The rarer ones are combined in the last row:

```python
ts.plot.missing(liver, id="patient", top=3)
```

### `sort=`: the order of the patterns

`sort="missing"` puts the pattern without missing values first, then those with one, two and more. Among
patterns with the same number, the most common one is first:

```python
ts.plot.missing(liver, id="patient", sort="missing")
```

### `ascending=`: turn the order around

`ascending=True` puts the smallest first:

```python
ts.plot.missing(liver, id="patient", ascending=True)
```

`sort="missing"` starts with the smallest number, so `ascending=False` puts the subjects with the most missing
values first:

```python
ts.plot.missing(liver, id="patient", sort="missing", ascending=False)
```

### `labels=`: label the variables

Each variable of the data gets the name that the figure shows. Without `ts.subject_data`, `by` is a variable of the
same data frame:

```python
ts.plot.missing(
    liver,
    ["cholesterol", "copper", "triglycerides", "platelets"],
    id="patient",
    by="treatment",
    labels={
        "cholesterol": "Cholesterol",
        "copper": "Copper in urine",
        "triglycerides": "Triglycerides",
        "platelets": "Platelets",
    },
)
```

### Change the parts

`.cells()` has the colors, `.axis_table()` the rows below, and `.text_columns()` the numbers at the right:

```python
(
    ts.plot.missing(liver, id="patient", by="treatment")
    .cells(group="No value", color="firebrick")
    .cells(group="Value", color="whitesmoke")
    .axis_table("n", {"percent": "Percent missing"})
    .text_columns("Drug")
)
```

### Get the numbers

In the result, the column `missing` lists the variables without a value:

```python
figure = ts.plot.missing(liver, id="patient")
figure.numbers.head(5)
```

### Errors

A subject with several rows needs `x`:

```{.python .error}
ts.plot.missing(advs, "AVAL", id="USUBJID", where={"PARAMCD": "SYSBP"})
```

A word that `sort` does not have:

```{.python .error}
ts.plot.missing(liver, id="patient", sort="alphabet")
```

Data without missing values:

```{.python .error}
ts.plot.missing(liver[["patient", "age", "sex"]], id="patient")
```
