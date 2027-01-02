{{signature}}

## See also

| | |
|---|---|
| [`plot.histogram`](histogram.md) | Distribution of a numeric variable |
| [`plot.boxplot`](boxplot.md) | Median, quartiles and outliers |
| [`plot.waterfall`](waterfall.md) | One bar for each subject, sorted by height |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Counts and distributions](../../guide/figures/counts.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. If a subject has several rows, choose one with `where`,
    for example the row of one visit with `where={"AVISIT": "Week 24"}`, or draw a plot for each visit
    with `panels="AVISIT"`. Name the subject with `id`, so that a second row of a subject raises an
    error. Without `id`, each row counts as one subject.

`x`
:   Variable with the values, for example `"CHG"`, the change from baseline. It contains numbers or dates.
    The percents are based on the subjects with a value, and a note counts the others.

`at`
:   A value that matters, such as the limit for a response. A line marks it, and beside the name of each
    group stands how many subjects reach it.

    - One value, for example `at=-4`, or several, `at=[-7, -4]`.
    - With a text at the line, for example `at={"4 points better": -4}`.
    - For dates, for example `at="2024-06-30"`.

    A line without these numbers: [`.add_refline(x=-4)`](../figure/put-something-in.md#add_refline).

`count`
:   Which subjects are counted at a value. `at` counts the same way.

    - `"at or below"`: the curve rises. Use it if low values are good. At -4 stands the percent with -4
      or less.
    - `"at or above"`: the curve falls. Use it if high values are good. At 5 stands the percent with 5
      or more.

## Examples

`births` has one row for each of 189 births, and `penguins` one row for each bird. `adsl` and `adqs` come
from a public CDISC study: one row for each subject, and one row for each memory test.

```python
import pandas as pd
import tabsummary as ts

births = pd.read_csv("data/births.csv")
penguins = pd.read_csv("data/penguins.csv")
adsl = pd.read_csv("data/adsl.csv")
adqs = pd.read_csv("data/adqs.csv")
```

### `x=`: the variable with the values

`x` is the variable that you want to see. Here: the birth weight.

```python
ts.plot.ecdf(births, x="birth_weight")
```

The height of the curve at a value is the percent of the children with this weight or a lower one.
`x` is the second parameter, so you can leave out its name. `labels` gives the variable a better label:

```python
weight = {"birth_weight": "Birth weight (g)"}
ts.plot.ecdf(births, "birth_weight", labels=weight)
```

### `by=`: one curve for each group

`by` is the variable with the groups. A curve further to the right belongs to a group with higher values.
Here: the weight of three species of penguins.

```python
ts.plot.ecdf(penguins, "body_mass", by="species", labels={"body_mass": "Weight (g)"})
```

### `at=`: how many reach a value

Name the value that matters. For example, a birth weight of 2500 g or less is low. The figure marks it and
prints the number and the percent of the children:

```python
ts.plot.ecdf(
    births,
    "birth_weight",
    by="smokes",
    at=2500,
    levels={"smokes": {"No smoking": "no", "Smoking": "yes"}},
    labels=weight,
)
```

### Change from baseline, with `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment, and `where` selects one visit. In this memory
test, a lower score is better, so a negative change is an improvement. The text in `at` stands at the line:

```python
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"CHG": "Change in cognitive score"},
)
week_24 = {"AVISIT": "Week 24"}
efficacy.plot.ecdf(adqs, "CHG", where=week_24, at={"4 points better": -4})
```

Two values give two columns of numbers:

```python
two = efficacy.plot.ecdf(
    adqs, "CHG", where=week_24, at={"7 points better": -7, "Not worse": 0}
)
two
```

### `count=`: at or below, at or above

Use `"at or above"` if higher values are better. Here: how many subjects stayed on treatment for at least 12
weeks.

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"TRTDURD": "Days on treatment"},
)
safety.plot.ecdf("TRTDURD", count="at or above", at={"12 weeks": 84}).x_axis(
    ticks="every 28"
)
```

### `panels=`: one plot for each value

For example, one plot for each visit. The numbers are counted in each of them:

```python
efficacy.plot.ecdf(
    adqs, "CHG", where={"AVISIT": ["Week 8", "Week 24"]}, panels="AVISIT", at=0
)
```

### Dates

A variable of dates gives a calendar axis. Here: how many patients were randomized until a day.

```python
screening = pd.read_csv("data/adscreen.csv", parse_dates=["RANDDT"])
enrolled = ts.plot.ecdf(
    screening,
    "RANDDT",
    id="USUBJID",
    at={"First year": "2013-06-30"},
    labels={"RANDDT": "Day of randomization"},
)
enrolled.y_axis(label="Patients randomized (%)")
```

### `.add_stats()`: the numbers beside the names

`"n"` is the number of subjects. `"at or below -7"` and `"at or below 0"` are the numbers at the values of
`at`. Name only those that you want, and write your own label if you like:

```python
two.add_stats({"at or below -7": "Responders"})
```

`.add_stats(visible=False)` leaves all of them out. `plot.results` always has them, not rounded.

### `.group()`: the look of the lines

For a print without colors, each group can have its own kind of line:

```python
(
    efficacy.plot.ecdf(adqs, "CHG", where=week_24)
    .group("Placebo", color="gray", linestyle="dotted")
    .group("Xanomeline Low Dose", color="#4c8bbf", linestyle="dashed")
    .group("Xanomeline High Dose", color="#1b3f7a", linestyle="solid")
    .legend("right")
)
```

### `.x_axis()`: a part of the values, or a log axis

The percents do not change, and a note counts the values outside:

```python
efficacy.plot.ecdf(adqs, "CHG", where=week_24).x_axis(limits=(-10, 10))
```

A log axis fits values with a long tail, such as the bilirubin of patients with a liver disease:

```python
liver = pd.read_csv("data/liver.csv")
ts.plot.ecdf(
    liver, "bilirubin", by="stage", labels={"bilirubin": "Bilirubin (mg/dL)"}
).x_axis(scale="log")
```

### Errors

The data have one row for each visit. A percent of subjects needs one value for each subject, so choose a
visit:

```{.python .error}
efficacy.plot.ecdf(adqs, "CHG")
```

A word that does not exist. The message lists the possible ones:

```{.python .error}
efficacy.plot.ecdf(adqs, "CHG", where=week_24, count="above")
```

In `at`, the text stands first, then the value:

```{.python .error}
efficacy.plot.ecdf(adqs, "CHG", where=week_24, at={-4: "4 points better"})
```
