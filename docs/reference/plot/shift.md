{{signature}}

## See also

| | |
|---|---|
| [`plot.hys_law`](hys_law.md) | ALT or AST against bilirubin, to detect liver injury |
| [`plot.scatter`](scatter.md) | Two numeric variables against each other |
| [Cross tables and shift tables](../../guide/shift.md) | Two categories as a table, such as a laboratory shift |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Laboratory values](../../guide/figures/laboratory.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject, test and visit. Select a test with `where`, for example
    `where={"PARAMCD": "ALT"}`, or use `panels` for one panel each.

`y`
:   Variable with the measured values, for example `y="AVAL"`. Its label is used for both axes,
    so include the unit in `labels`, for example `labels={"AVAL": "ALT (U/L)"}`.

`baseline`
:   Baseline value of each subject. Required.

    - A variable with the baseline value, for example `baseline="BASE"`. Every row then counts as a later
      value, so exclude the baseline visit with `where`.
    - A condition that selects the baseline rows, for example `baseline={"AVISIT": "Baseline"}` or
      `{"ABLFL": "Y"}`. All other rows are later values.

    The two can give different values, so check which one your analysis plan defines. Two different
    baseline values of a subject raise an error. Subjects without a baseline or a later value are
    not shown, and a note counts them.

`per_subject`
:   Later value to show.

    - `"highest"`: for tests where high values are critical, such as ALT.
    - `"lowest"`: for tests where low values are critical, such as hemoglobin.
    - `"last"`: the last value. Requires `time`.

`time`
:   Numeric variable with the day or the number of the visit, for example `time="ADY"`. Required for
    `per_subject="last"`. For the other choices it is optional: if `baseline` is a condition, only values
    after baseline are then used.

`lln`
:   Lower limit of normal, drawn as a dashed line. The legend then shows how many of the subjects
    who were not low at baseline became low.

    - A number, the same for all subjects, for example `lln=2.1`.
    - A variable, for example `lln="ANRLO"`. Each subject is compared with their own limit.

`uln`
:   Upper limit of normal, written as in `lln`, for example `uln=21` or `uln="ANRHI"`. The legend then
    shows how many became high. If the limit differs between subjects, a band covers the range of the
    limits.

    High is counted on the highest value after baseline and low on the lowest, whichever value
    `per_subject` draws, so no change is overlooked. With `per_subject="last"`, only the last value counts.

`changes`
:   Dotted lines at the same change for all subjects, for example `changes=20` or `changes=[-20, 20]`. A
    negative number is a decrease. The thin line at no change is always there. To remove all lines, write
    [`.reflines(visible=False)`](../figure/lines-symbols-and-areas.md#reflines).

`label_points`
:   Subjects to name in the plot, for example `label_points=["01-705-1310"]`. Each of their points has the name, also
    in `panels`.

    A name stands beside its point, or farther away with a line to it. A note counts the names that do not
    fit. [`.data_labels()`](../figure/legend-and-texts.md#data_labels) changes their look.

`multiples`
:   If `True`, divides the values of each subject by their upper limit of normal, so that 2 means
    twice the limit. Requires `uln`. Use it if the limits differ a lot, or for tests with different
    units in `panels`.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adlb` one row
for each subject, laboratory test and visit. ALT is a liver enzyme, and `Baseline` is the visit
before the first dose. `ANRHI` is the upper limit of normal.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
alt = {"PARAMCD": "ALT"}
```

### `y=`: one point for each subject

The horizontal axis is the ALT at baseline, and the vertical axis the highest ALT after
baseline. Points above the diagonal line are increases.

```python
ts.plot.shift(
    adlb,
    y="AVAL",
    id="USUBJID",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    labels={"AVAL": "ALT (U/L)"},
)
```

### Compare the groups of a study

`ts.subject_data` contains the subjects and their treatment, so `id` and `by` are not needed:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"TRT01A": "Treatment", "AVAL": "ALT (U/L)"},
)
safety.plot.shift(adlb, "AVAL", where=alt, baseline={"AVISIT": "Baseline"})
```

### `baseline=`: the baseline value

In the first example, `{"AVISIT": "Baseline"}` selects the rows with the baseline value. If the
baseline value is in a variable of each row, pass the name of the variable. In this case, exclude
the rows of the baseline visit, because every row counts as a later value:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": "ALT", "AVISITN": ">1"},
    baseline="BASE",
)
```

### `uln=`: the upper limit of normal

One number applies to all subjects. The legend counts the subjects who became high:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": "BILI"},
    baseline={"AVISIT": "Baseline"},
    uln=21,
    labels={"AVAL": "Bilirubin (umol/L)"},
)
```

A variable, if the limit differs between subjects. Each value is compared with the limit of the
subject, and the band shows the range of the limits. The log axis spreads out the low values. Both axes are the same, so
`.x_axis()` changes both:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    uln="ANRHI",
).x_axis(scale="log")
```

### `lln=`: the lower limit of normal

For calcium, low values matter. `per_subject="lowest"` uses the lowest value after baseline:

```python
calcium = {"AVAL": "Calcium (mmol/L)"}
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": "CA"},
    baseline={"AVISIT": "Baseline"},
    per_subject="lowest",
    lln=2.1,
    labels=calcium,
)
```

`lln` and `uln` together:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": "CA"},
    baseline={"AVISIT": "Baseline"},
    per_subject="lowest",
    lln=2.1,
    uln="ANRHI",
    labels=calcium,
)
```

### `changes=`: lines for a change

The numbers have the unit of the test, or with `multiples=True` count multiples of the upper limit.
A dotted line shows an increase of ALT by 20 U/L:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    changes=20,
)
```

### `per_subject=`: choose the value after baseline

The default is `"highest"`. `"last"` uses the last visit of each subject and requires `time`,
the variable with the day or the number of the visit:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    per_subject="last",
    time="ADY",
    uln="ANRHI",
)
```

### `time=`: only values after baseline

Without `per_subject="last"`, `time` is optional. Values before the baseline, such as those of a screening visit, are
then left out:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    time="ADY",
)
```

### `multiples=`: multiples of the upper limit

Both values are divided by the upper limit of the subject, so the limit is `1` for all subjects:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    uln="ANRHI",
    multiples=True,
)
```

### `label_points=`: name some subjects

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where=alt,
    baseline={"AVISIT": "Baseline"},
    uln="ANRHI",
    label_points=["01-705-1310", "01-708-1286", "01-701-1239"],
)
```

### `panels=`: one panel for each test

The legend gives the numbers of each panel. With `multiples=True`, tests with different units share the same axes:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": ["ALT", "BILI"]},
    baseline={"AVISIT": "Baseline"},
    uln="ANRHI",
    multiples=True,
    panels="PARAMCD",
    levels={"PARAMCD": {"ALT": "ALT", "Bilirubin": "BILI"}},
    labels={"AVAL": "Value"},
)
```

A panel for each visit:

```python
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": "ALT", "AVISITN": ">1"},
    baseline="BASE",
    uln="ANRHI",
    panels="AVISIT",
)
```

### `.add_stats()`: which numbers are printed

`"n"` is the number of subjects, `"high"` the number who changed from normal to high, and
`"low"` from normal to low. A dictionary sets your own label:

```python
figure = safety.plot.shift(
    adlb, "AVAL", where=alt, baseline={"AVISIT": "Baseline"}, uln="ANRHI"
)
figure.add_stats("n", {"high": "Normal to high"})
```

### `.x_axis()`, `.y_axis()`: axes

The limits hold for both axes. A note counts the subjects beyond them:

```python
figure.x_axis(label="ALT before the first dose (U/L)", limits=(0, 100)).y_axis(
    label="Highest ALT under treatment (U/L)"
)
```

### Get the numbers

`.numbers` has one row for each point, and `.results` the counts of each group:

```python
figure.numbers.head(4)
```

### Errors

`per_subject="last"` requires `time`:

```{.python .error}
safety.plot.shift(adlb, "AVAL", where=alt, baseline={"AVISIT": "Baseline"}, per_subject="last")
```

A number names nobody. Write the ids:

```{.python .error}
safety.plot.shift(
    adlb, "AVAL", where=alt, baseline={"AVISIT": "Baseline"}, label_points=3
)
```

With two tests, a subject has two baseline values:

```{.python .error}
safety.plot.shift(
    adlb,
    "AVAL",
    where={"PARAMCD": ["ALT", "BILI"]},
    baseline={"AVISIT": "Baseline"},
)
```
