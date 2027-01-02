{{signature}}

## See also

| | |
|---|---|
| [`plot.boxplot`](boxplot.md) | Median, quartiles and outliers |
| [`plot.ecdf`](ecdf.md) | Percent of subjects at or below each value |
| [`plot.qq`](qq.md) | Comparison with a normal distribution |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Counts and distributions](../../guide/figures/counts.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. If a subject has several rows, choose one with `where`,
    for example the row of one visit with `where={"AVISIT": "Week 24"}`. Name the subject with `id`, so
    that a second row of a subject raises an error. Without `id`, each row counts as one subject.

`x`
:   Variable with the values, for example `"age"`. It contains numbers or dates. A subject without a
    value is left out, and a note counts them. A list, `["AGE", "WEIGHTBL"]`, draws a plot for each variable.

`binwidth`
:   Width of a bar in the unit of the data, for example `binwidth=10`. The ages 60 to 69 are then one
    bar, because a value at an edge belongs to the bar at its right. Default: a round number that fits
    the spread and the number of values (rule of Freedman and Diaconis, rounded to 1, 2 or 5 times a
    power of ten).

    For dates: `"day"`, `"week"` (from Monday), `"month"`, `"year"`, several of them such as
    `"3 months"`, or a number of days.

`curve`
:   Draws a curve over the bars. Default: none.

    - `"normal"`: the normal distribution with the mean and SD of the values.
    - `"kernel"`: a kernel density estimate, a smooth curve without an assumption. `plot.results`
      contains its bandwidth.

    A group with fewer than 2 different values has no curve, and a note says so.

`stats`
:   Height of the bars.

    - `"percent"`: percent of the subjects with a value, for each plot. This is the default, because
      groups of different sizes are then comparable.
    - `"n"`: number of subjects.

## Examples

`births` has one row for each of 189 births, `penguins` one row for each bird, and `liver` one row for
each patient of a trial. `adsl` has one row for each subject of a public CDISC study.

```python
import pandas as pd
import tabsummary as ts

births = pd.read_csv("data/births.csv")
penguins = pd.read_csv("data/penguins.csv")
liver = pd.read_csv("data/liver.csv")
adsl = pd.read_csv("data/adsl.csv")
```

### `x=`: the variable with the values

`x` is the variable that you want to see. Here: the birth weight.

```python
ts.plot.histogram(births, x="birth_weight")
```

Each bar covers an interval of values, and its height is the percent of the children in this interval.
`x` is the second parameter, so you can leave out its name. `labels` gives the variable a better label:

```python
ts.plot.histogram(
    births, "birth_weight", labels={"birth_weight": "Birth weight (g)"}
).y_axis(label="Children (%)")
```

### `by=`: one plot for each group

`by` is the variable with the groups. The plots stand below each other and have the same bars and the same
axes, so you see at once which group has the higher values. Here: the flippers of three species of
penguins.

```python
ts.plot.histogram(
    penguins, "flipper_length", by="species", labels={"flipper_length": "Flipper (mm)"}
).y_axis(label="Penguins (%)")
```

### With `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment, so only the variable is left to name:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "BMIBL": "Body mass index (kg/m²)"},
)
safety.plot.histogram("AGE")
```

### `x=`: a plot for each of several variables

Write the variables in a list. Each plot has its own axis and its own bars, and its label stands above it:

```python
body = {"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)", "HEIGHTBL": "Height (cm)"}
ts.plot.histogram(adsl, x=["AGE", "WEIGHTBL", "HEIGHTBL"], labels=body)
```

With groups, each variable is a column of plots, and each group is a row of plots:

```python
safety.plot.histogram(["AGE", "WEIGHTBL"], labels=body)
```

A step that changes one axis names its plot with `panel`, for example
`.x_axis(limits=(40, 100), panel="Weight (kg), Placebo")`.

### `.layout()`: the plots side by side

Set the number of columns:

```python
safety.plot.histogram("BMIBL").layout(columns=3)
```

### `binwidth=`: how wide a bar is

The width has the unit of the values. For example, `2` is two years here. Narrow bars show more detail:

```python
safety.plot.histogram("AGE", binwidth=2)
```

Wide bars show a smoother shape:

```python
safety.plot.histogram("AGE", binwidth=10)
```

With whole numbers and `binwidth=1`, each bar stands on its number. Here: one bar for each year of age.

```python
mothers = {"age": "Age of the mother (years)"}
ts.plot.histogram(births, "age", binwidth=1, labels=mothers)
```

### `stats=`: the number of subjects

`stats="n"` shows numbers instead of percents:

```python
ts.plot.histogram(births, "age", by="smokes", stats="n", labels=mothers).replace_text({"no": "No smoking", "yes": "Smoking"})
```

### Dates: a bar for each month

Name a variable of dates, and say what one bar is, for example `"week"`, `"month"` or `"3 months"`. Here:
how many patients were randomized in each month.

```python
screening = pd.read_csv("data/adscreen.csv", parse_dates=["RANDDT"])
ts.plot.histogram(
    screening,
    "RANDDT",
    id="USUBJID",
    binwidth="month",
    stats="n",
    labels={"RANDDT": "Month of randomization"},
)
```

### `curve=`: a normal or a smooth curve

`"normal"` draws the normal distribution with the mean and SD of the values. If the bars follow the line,
the values are approximately normal:

```python
weights = {"binwidth": 250, "labels": {"birth_weight": "Birth weight (g)"}}
ts.plot.histogram(births, "birth_weight", curve="normal", **weights)
```

`"kernel"` draws a smooth curve that follows the data and assumes no distribution:

```python
ts.plot.histogram(
    liver, "albumin", curve="kernel", labels={"albumin": "Albumin (g/dL)"}
)
```

`.lines()` changes the curve, and `.bars()` the bars:

```python
ts.plot.histogram(births, "birth_weight", curve="normal", **weights).lines(
    color="firebrick", linewidth=2
).bars(color="lightgray")
```

### `panels=`: split once more

With `by` and `panels`, there is a plot for each combination. The values of `panels` stand side by side:

```python
safety.plot.histogram(
    "AGE", binwidth=10, panels="SEX", levels={"SEX": {"Women": "F", "Men": "M"}}
)
```

### `.x_axis()`: show a part of the values

Write the first and the last value that you want to see. Subjects outside have no bar, and a note counts
them. The percents do not change:

```python
safety.plot.histogram("AGE", binwidth=5).x_axis(limits=(65, 85))
```

A log axis does not fit bars of equal width. For values with a long tail, such as the bilirubin, draw the
logarithm:

```python
import numpy as np

skewed = liver.assign(log_bilirubin=np.log10(liver["bilirubin"]))
ts.plot.histogram(
    skewed, "log_bilirubin", labels={"log_bilirubin": "Bilirubin (mg/dL), log10"}
)
```

### `.add_refline()`: a line at a value

```python
ts.plot.histogram(births, "birth_weight", **weights).add_refline(
    x=2500, label="Low birth weight"
)
```

### `.numbers`: the numbers behind the bars

`plot.numbers` has one row for each bar, also for the empty ones. `N` is the number of subjects in the plot:

```python
ts.plot.histogram(births, "birth_weight", binwidth=1000).numbers
```

`plot.results` has the mean, the SD, the median and the quartiles of each group.

### Errors

A variable that does not exist. The message suggests the closest name:

```{.python .error}
ts.plot.histogram(births, "birthweight")
```

`binwidth` has the unit of the values. Here, it was given in kilograms, but the data are in grams:

```{.python .error}
ts.plot.histogram(births, "birth_weight", binwidth=0.25)
```

A curve that was not calculated cannot be changed:

```{.python .error}
ts.plot.histogram(births, "birth_weight").lines(color="red")
```
