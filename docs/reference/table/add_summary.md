{{signature}}

Each variable gets its own rows. Missing values are left out, and the table says nothing about them unless you ask for
the statistic `"missing"`. For the number of subjects with each value of a
variable, use [`.add_count()`](add_count.md).

## See also

| | |
|---|---|
| [`Table.add_count`](add_count.md) | Number and percentage of subjects |
| [`concat`](../concat.md) | One line above several steps |
| [`Table.precision`](precision.md) | Set the number of decimals |
| [All statistics, with formula and default format](../../guide/precision.md#all-statistics-with-formula-and-default-format) | User guide |
| [Choose the statistics](../../guide/stats.md) | User guide |

## Parameters

`variables`
:   Numeric variables, for example `add_summary("AGE")` or `add_summary("AGE", "WEIGHTBL")`. A variable of dates or of
    time spans works too.

    A star stands for any letters: `add_summary("LB*")` is every variable that starts with `LB`, in the order of the
    data. Upper and lower case count. A pattern that no variable fits stops.

    If a subject has several values in one place of the table, such as one for each visit, say which one counts:
    with `row_groups="AVISIT"` or `per_subject` in the [table](../table.md), or with `where`.

    A text variable with the unit, `WEIGHTU` or `WEIGHT_unit` for `WEIGHT`, is checked: two units in one cell of the
    table give a warning.

`stats`
:   What stands in the cells, written as it should read: `"mean (sd)"` prints `75.2 (8.59)`.

    - One text, for example `"mean (sd)"`, stands in the row of the name.
    - A list, for example `["n", "mean (sd)"]`, gives each statistic a row of its own, below the name, also a list with
      one.
    - A dictionary with your own labels, for example `{"Average (SD)": "mean (sd)"}`.
    - A function that gets the values of one cell of the table and returns a number or a text, in a list or a
      dictionary, for example `{"Half range": half_range}`.
    - A dictionary with a pattern has the statistics of these variables, for example `{"LB*": "median (q1, q3)"}`. The
      other variables of the step keep `summary_stats` of the table. Beside a pattern, each key is the name of a
      variable. The exact name comes before a pattern, and two patterns that disagree about a variable stop.

    The words are `n`, `missing`, `mean`, `sd`, `se`, `median`, `q1`, `q3`, `iqr`, `min`, `max`, `range`, `sum`,
    `cv`, `mode`, `variance`, `mad`, `trimmed mean`, `geometric mean`, `geometric sd`, `geometric se`,
    `geometric cv`, `skewness`, `kurtosis`, and `p` with a number for a percentile, such as `p10` or `p2.5`. The
    user guide has [all formulas](../../guide/precision.md#all-statistics-with-formula-and-default-format).

    Two words in one text need a sign between them, such as a comma, a slash or brackets: `"mean, sd"` or
    `"mean (sd)"`.

    `(ci)` after a mean, median, geometric mean or SD prints its 95% confidence interval. Another level stands in
    the word: `"mean (90% ci)"`.

    With braces you also set the decimals: `"{mean:.2f} ({sd:.3f})"`.

    A variable of dates has n, missing, mean, median, q1, q3, min, max and percentiles. The default leaves out its mean
    (SD).

    For other statistics of another variable, write another step.

    `stats` replaces `summary_stats` of the [table](../table.md) in this step. It is not added to it. Default:
    `summary_stats`, or n, mean (SD), median, and min, max if the table has none.

`where`
:   Uses only these records in this step, for example `where={"AVISIT": "Week 24"}`. The conditions are written as in
    [`table`](../table.md), and the `where` of the table applies too. The steps before and after this one do not change.
    Default: all records of the table.

    - **N** in the column headers stays the same. The statistic `n` counts the values that are used.
    - **With `per_subject`**, `where` comes first. Then one value of each subject is chosen from the records that are
      left.
    - No note names the condition, so say it in `label` or in a footnote.

`label`
:   The name of the variable in this step.

    - A text, for example `label="Age at the first dose (years)"`. It prints in place of the name of the variable: in
      the row of a statistic that is written as text, and above a list of statistics. With `id` it is always a line of
      its own.
    - `False` leaves the name out, so each row has the name of its statistic only.

    Without `label`, the text comes from `labels` of the [table](../table.md), then from the labels of a SAS file, and
    last it is the name of the variable. Use `labels` if you have many variables. A call with two variables takes no
    text in `label`, because one text cannot name both.

`data`
:   Another data frame for this step, for example `data=adlb`. It is joined with the subjects, as in
    [`table`](../table.md), so N and the treatments stay the same.

    The step then starts without the `where` of the table. If the table has a filter and `data` has this variable too,
    the step stops and asks: write the condition again, or `where={}` for all records. The next step uses the data of
    the table again. Default: the data of the table.

`per_subject`
:   Chooses one value for each subject in this step, for example
    `per_subject={"AVAL": "highest"}`. It is written as in [`table`](../table.md), and replaces
    the rule of the table for this variable. Default: as in the table.

`row_groups`
:   Variables with a name for each value inside this step, for example `row_groups="AVISIT"`. `[]` is a step without the
    row groups of the table. Default: the row groups of the table.

`id`
:   What this step describes, if it is events and not subjects: the variable with the number of the event, for example
    `id="AESEQ"`. A subject with three events then has three values, and the number of events stands beside `label`.
    Default: the subjects.

`count_rows`
:   `True` in place of `id`, if each record is one event and no variable has its number. This step then describes the
    records, and a note says so.

## Examples

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)", "HEIGHTBL": "Height (cm)"},
)
```

### The default

Without `stats`, each variable gets four rows:

```python
safety.table().add_summary("AGE")
```

### `stats=`: what stands in a cell

One statistic as text stands in the row of the name:

```python
safety.table().add_summary("AGE", stats="mean (sd)", label="Baseline")
```

A list gives each statistic a row of its own, below the name, also a list with one:

```python
safety.table().add_summary("AGE", stats=["mean (sd)"], label="Baseline")
```

So each of two variables has one row with a text:

```python
safety.table().add_summary("AGE", "WEIGHTBL", stats="mean (sd)")
```

For other statistics of another variable, write another step:

```python
(
    safety.table()
    .add_summary("AGE", stats=["n", "mean (sd)", "min, max"])
    .add_summary("WEIGHTBL", stats=["median (q1, q3)", "p10, p90", "missing (%)"])
)
```

If many steps have the same statistics, write them once as `summary_stats` in the table. `stats` in a step replaces
them, here for the weight:

```python
(
    safety.table(summary_stats=["n", "mean (sd)"])
    .add_summary("AGE", "HEIGHTBL")
    .add_summary("WEIGHTBL", stats="median (q1, q3)")
)
```

A dictionary has your own labels, each with its statistics:

```python
safety.table().add_summary(
    "AGE", stats={"Average (SD)": "mean (sd)", "Youngest to oldest": "min to max"}
)
```

### A pattern for many variables

`"*BL"` is every variable that ends with `BL`, here the height, the weight and the BMI. The same pattern in `stats`
gives them other statistics than the age, and the exact name of the BMI comes before the pattern:

```python
safety.table().add_summary(
    "AGE", "*BL", stats={"AGE": "mean (sd)", "*BL": "median (q1, q3)", "BMIBL": "min to max"}
)
```

### Confidence intervals

`ci` belongs to the statistic before it. A note below the table names the method:

```python
safety.table().add_summary(
    "AGE", stats=["mean (ci)", "mean (90% ci)", "median (ci)", "sd (ci)"]
)
```

The interval in one cell with other numbers, and its two limits in rows of their own:

```python
safety.table().add_summary(
    "AGE", stats=["mean (sd) [ci]", "mean ci low", "mean ci high"]
)
```

### Geometric statistics

They are common for drug concentrations and are calculated from the logarithms of the values:

```python
adpp = pd.read_csv("data/adpp.csv")
high = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"TRT01A": "Xanomeline High Dose"})
(
    high.table(adpp, row_groups="PARAM", where={"PARAMCD": ["CMAX", "AUCLST"]})
    .add_summary("AVAL", stats=["n", "geometric mean (geometric cv)", "geometric mean (ci)"])
)
```

The logarithm of zero and of negative values is not defined. The cell then prints NE, and a note gives the number
of these values.

### Your own function

The function gets the values of one cell, without the missing ones. Its name becomes the label:

```python
def half_range(x):
    return (max(x) - min(x)) / 2


safety.table().add_summary("AGE", stats=["mean (sd)", half_range])
```

### `where=`: use only some records

These are the weights of the women. `n` counts them, and N in the column header stays the same:

```python
safety.table().add_summary("WEIGHTBL", stats=["n", "mean (sd)"], where={"SEX": "F"})
```

No note names the condition, so say it in `label`. `where` holds for its own step only, so the second step starts again
with all subjects:

```python
(
    safety.table()
    .add_summary("WEIGHTBL", stats="mean (sd)", label="Weight of the women (kg)", where={"SEX": "F"})
    .add_summary("WEIGHTBL", stats="mean (sd)", label="Weight from 80 years (kg)", where={"AGE": ">=80"})
)
```

### `label=`: the name of the variable in this step

`label` stands where the name of the variable would stand. One statistic as text stands in the row of the name:

```python
safety.table().add_summary("AGE", stats="mean (sd)", label="Baseline")
```

A list gives each statistic a row of its own, below the name, also a list with one:

```python
safety.table().add_summary("AGE", stats=["mean (sd)"], label="Baseline")
```

[One row, or a line above the rows](../../guide/stats.md#one-row-or-a-line-above-the-rows) in the user guide shows both
too.

The labels of `safety` also have a text for this variable, `"Age (years)"`. The text in the step wins:

| The text stands in | It prints |
|---|---|
| `label=` of the step | Always |
| `labels={...}` of the table | If the step has no `label` |
| The labels of a SAS file | If neither of them is there |
| Nowhere | The name of the variable, `AGE` |

`label=False` leaves the name out. Use it if the title already says what the rows are:

```python
safety.table().add_summary("AGE", label=False).title("Age at the first dose (years)")
```

### `data=`: rows from another data frame

The table is about the subjects. The second step takes its values from `adlb`. The treatments and N are the same:

```python
adlb = pd.read_csv("data/adlb.csv")
(
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_summary(
        "AVAL",
        data=adlb,
        where={"PARAMCD": "ALT", "AVISIT": "Week 24"},
        label="Alanine aminotransferase at week 24 (U/L)",
        stats=["n", "mean (sd)"],
    )
)
```

For several steps with these data below one line, use [`ts.concat`](../concat.md#different-data).

### `per_subject=`: one value for each subject

Each subject has a value at several visits. The first step uses the lowest one of each subject, the second the highest:

```python
after = {"PARAMCD": "ALT", "AVISITN": ">1"}
(
    safety.table(adlb, where=after, summary_stats=["n", "mean (sd)"])
    .add_summary("AVAL", label="Lowest value", per_subject={"AVAL": "lowest"})
    .add_summary("AVAL", label="Highest value", per_subject={"AVAL": "highest"})
)
```

### `row_groups=`: a name for each value

Only the second step has a name for each visit:

```python
(
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_summary(
        "AVAL",
        data=adlb,
        where={"PARAMCD": "ALT", "AVISIT": ["Baseline", "Week 24"]},
        row_groups="AVISIT",
        label="Alanine aminotransferase (U/L)",
        stats=["n", "mean (sd)"],
    )
)
```

If the table has row groups and one step needs none, write `row_groups=[]`:

```python
(
    safety.table(adlb, row_groups="AVISIT", where={"PARAMCD": "ALT"}, labels={"AVAL": "Value"})
    .add_summary("AVAL", stats="mean (sd)")
    .add_summary("AGE", data=adsl, stats="mean (sd)", row_groups=[])
)
```

### `count_rows=` and `id`: statistics of the events

With `count_rows=True`, each record of `adae` is one event. `ASTDY` is the day on which it began, so this is the first day of
all events, also of several events of one subject:

```python
adae = pd.read_csv("data/adae.csv")
safety.table().add_summary(
    "ASTDY",
    data=adae,
    where={"TRTEMFL": "Y"},
    count_rows=True,
    label="Day on which the event began",
    stats=["n", "median (min, max)"],
)
```

If the data have a variable with the number of the event, name it in `id=`, for example `id="AESEQ"`, in place of
`count_rows=True`.

### Dates

A variable of dates can show `n`, `missing`, `min`, `max`, `mean`, `median`, `q1`, `q3` and percentiles. Each is a
date again, and a mean between two days is the earlier one:

```python
dm = pd.read_csv("data/dm.csv", parse_dates=["RFXSTDTC"])
(
    ts.table(dm, id="USUBJID", columns="ACTARM", labels={"RFXSTDTC": "First dose"})
    .add_summary("RFXSTDTC", stats=["n", "median", "min", "max"])
)
```

NE means "not estimable": here nobody who failed screening got a dose. The difference of two dates is a number of
days and has all statistics.

### Errors

A word that is no statistic:

```{.python .error}
safety.table().add_summary("AGE", stats="average (sd)")
```

A variable that holds text:

```{.python .error}
safety.table().add_summary("SEX")
```

A percentage belongs to `.add_count()`:

```{.python .error}
safety.table().add_summary("AGE", stats="n (%)")
```

One text for two variables:

```{.python .error}
safety.table().add_summary("AGE", "WEIGHTBL", label="Age")
```

Several values for each subject:

```{.python .error}
advs = pd.read_csv("data/advs.csv")
print(safety.table(advs, row_groups="PARAM").add_summary("AVAL"))
```
