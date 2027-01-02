{{signature}}

Say once who is counted and who got which treatment. Every table of the study then knows N and the treatment, also for
data without a treatment variable, such as adverse events. If all you have is one data frame, [`ts.table`](table.md) is
enough.

## What you can do with it

`safety` is the result of `ts.subject_data(adsl, id="USUBJID", by="TRT01A")`:

<div class="names" markdown>

| You want | Call |
|---|---|
| A table of the subjects | `safety.table().add_summary("AGE").add_count("SEX")` |
| A table of adverse events | `safety.table(adae).add_count("AEDECOD", at_least="15%")` |
| A table of values at each visit | `safety.table(advs, row_groups=["PARAM", "AVISIT"]).add_summary("AVAL")` |
| Other columns for one table | `safety.table(columns="SEX").add_summary("AGE")` |
| A column with all subjects | `safety.table(total=True).add_summary("AGE")` |
| A page for each value | `safety.table(pages="SEX").add_summary("AGE")` |
| A listing with one line for each record | `safety.listing(adae, columns=["USUBJID", "AGE", "AEDECOD"])` |
| One look for all tables, listings and figures | `safety.theme("journal").table().add_summary("AGE")` |
| The number of subjects | `safety.n` |

</div>

The parameters of `.table()` are explained at [`ts.table`](table.md). `safety.plot` has all [figures](plot/index.md), for
example `safety.plot.waterfall(adtr, "PCHG")`.

## See also

| | |
|---|---|
| [`table`](table.md) | What stands beside each other, row groups, pages, percentages |
| [`Table.pipe`](table/pipe.md) | One style for several tables |
| [Define who is counted](../guide/subjects.md) | User guide |

## Parameters

`data`
:   Data frame with one row for each subject, such as `adsl`. It must contain every subject of the study, also those
    without an event or a visit, because N and the percentages are based on it. Two rows for the same subject raise an
    error.

    Data with several rows for a subject, such as events or visits, come later, for example `safety.table(adae)`.

`id`
:   Variable that identifies the subject, for example `id="USUBJID"`. The other data frames are joined on this variable,
    so it needs the same name there.

    A subject that is only in the other data frame raises an error, because the treatment is unknown.

`one_row_per_subject`
:   `True` in place of `id`, if each row is another person and no variable says who. No other data frame can then be joined.

`by`
:   Variable that defines the groups, for example the treatment. Each of its values becomes a column of the table, with N
    in the label.

    - One variable, for example `by="TRT01A"`.
    - Two variables, for example `by=["TRT01A", "SEX"]`. The labels of the first stand above those of the second.

    Default: one column with all subjects. The other data frames do not need this variable. If a subject has no group,
    the table stops: leave these subjects out with `where={"TRT01A": "not missing"}`, or fill the variable. If the
    variable is only in another data frame,
    [add it to the subjects first](../guide/subjects.md#the-group-is-only-in-the-records).

`where`
:   Selects the subjects, for example the safety population with `where={"SAFFL": "Y"}`. Only these subjects count in N,
    and only their events and visits are used.

    - The variable has one value, for example `{"SEX": "F"}`.
    - It has one of several values, for example `{"RACE": ["White", "Black or African American"]}`.
    - A comparison with `>`, `>=`, `<` or `<=`, for example `{"AGE": ">=65, <75"}`. A comma joins two of them.
      The limit can be [a number times another variable](../guide/order.md#limits-that-stand-in-the-data).
    - There is a value, `{"WEIGHTBL": "not missing"}`, or there is none, `{"WEIGHTBL": None}`.
    - Any value except one, or an empty cell, for example `{"RACE": "!=White"}`.

    With several variables, all conditions must be true.
    [All conditions](../guide/order.md#select-rows-with-where), also for dates: `"2013-06-15"` is the whole day. The
    `where` of a table selects records, such as one visit, and leaves N as it is.

`levels`
:   Order and names of the values of a variable, for the groups and for every other variable.

    - A list sets the order, for example `{"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]}`.
    - A dictionary also renames, the printed text first, for example `{"SEX": {"Women": "F", "Men": "M"}}`.
    - A list on the right combines values, for example `{"TRT01A": {"Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"]}}`.
    - A comparison makes classes of a number, for example `{"AGE": {"Below 65": "<65", "65 or more": ">=65"}}`.
    - The name of another variable sorts by it, for example `{"TRT01A": "TRT01AN"}`.
    - A star in the name of the variable stands for any letters, for example `{"LB*": ["LOW", "NORMAL", "HIGH"]}`, also
      in the data of a table.

    A value that you do not list is excluded, and a note counts it. By default, the order
    [comes from the data](../guide/order.md#set-the-order-of-the-values). `levels` of a table are added to these.

`labels`
:   Texts for your variables, for example `labels={"AGE": "Age (years)"}`. They apply to all tables, also to variables of
    events and visits. Names that a table does not use are ignored. `labels` of a table has precedence. Default: the
    labels of the data frame, or the names of the variables.
    [Labels of a SAS file](../guide/subjects.md#use-the-labels-of-a-sas-file).

`count_stats`
:   The statistics of every [`add_count`](table/add_count.md) in all tables, for example `count_stats="n (%) [events]"`.
    If a table has its own `count_stats`, that one is used. `stats` of a step replaces both. Default: `"n (%)"`.

`summary_stats`
:   The statistics of every [`add_summary`](table/add_summary.md) in all tables, for example
    `summary_stats=["n", "mean (sd)"]`. The table and the step replace them in the same way. Default: n, mean (SD),
    median, and min, max. In both words, a dictionary gives a variable its own statistics, by its name or with a star:
    `summary_stats={"AGE": "median", "*": "mean (sd)"}`.

`na_values`
:   Values that stand for a missing one, always with their variable, for example `{"AGE": [999], "LB*": [-9]}`. A star
    stands for any letters. The values become empty before every `where`, in all tables and figures, and also in the
    events and visits if they have the same variable. A note says how many they are. In a variable with dates and times,
    `"2099-01-01"` is the whole day, as in `where`. Codes of other data stand in
    `na_values` of the [table](table.md#na_values-values-that-stand-for-a-missing-one).

`crossover`
:   `True` for a trial in which each subject takes several treatments, one after the other. The data then have one row
    for each subject and treatment, and N is the number of subjects who took each treatment. Without it, two rows for
    the same subject raise an error.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adae` one row for each adverse
event.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
```

### `data`: define the subjects once

The first word is `data`, the data frame with one row for each subject. `by` names the treatment. Each table then starts
with `safety.table`:

```python
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
```

On its own, `safety` shows the number of subjects in each group:

```python
safety
```

The adverse events are joined on `USUBJID`. Subjects without an event count in the 100%:

```python
safety.table(adae).add_count("AEDECOD", at_least="15%")
```

### `id`: the variable with the subject

`id` names the variable that says who a row is. Here the data have another name for it, so `id` has it too:

```python
renamed = adsl.rename(columns={"USUBJID": "patient"})
ts.subject_data(renamed, id="patient", by="TRT01A").table().add_count("SEX")
```

### `one_row_per_subject=`: no variable says who

Each row is another penguin:

```python
penguins = pd.read_csv("data/penguins.csv")
birds = ts.subject_data(penguins, one_row_per_subject=True, by="species")
birds.table().add_summary("body_mass")
```

### `where=`: select subjects

Only white and black subjects of 75 years or more. N in the column headers counts only them:

```python
older = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"AGE": ">=75", "RACE": ["White", "Black or African American"]},
)
older.table().add_count("SEX")
```

### Two populations with planned and actual treatment

Safety tables usually use the actual treatment, efficacy tables the planned one:

```python
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
efficacy.table().add_summary("AGE", stats="mean (sd)")
```

### `levels=`: order, names and combined values

The printed text comes first, then the value in the data:

```python
names = {
    "TRT01A": {
        "Placebo": "Placebo",
        "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
    },
    "SEX": {"Women": "F", "Men": "M"},
}
ts.subject_data(adsl, id="USUBJID", by="TRT01A", levels=names).table().add_count("SEX")
```

A comparison makes groups of a number:

```python
weight = {"WEIGHTBL": {"Below 60 kg": "<60", "60 kg or more": ">=60"}}
by_weight = ts.subject_data(adsl, id="USUBJID", by="WEIGHTBL", levels=weight)
by_weight.table().add_count("SEX")
```

### `by=`: two variables, or none

The values of the first variable stand above those of the second:

```python
two = ts.subject_data(adsl, id="USUBJID", by=["TRT01A", "SEX"])
two.table().add_summary("AGE", stats="mean (sd)")
```

Without `by`, the table has a single column:

```python
ts.subject_data(adsl, id="USUBJID").table().add_count("SEX")
```

### `labels=`: label the variables

The name of the variable comes first, then the text that prints:

```python
named = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)"},
)
named.table().add_summary("AGE", "WEIGHTBL", stats="mean (sd)")
```

A SAS data set contains its labels. Pass them on, and leave out `labels`:

```python
import pyreadstat

sas, info = pyreadstat.read_xport("data/adsl.xpt")
sas.attrs["labels"] = info.column_names_to_labels
from_sas = ts.subject_data(sas, id="USUBJID", by="TRT01A")
from_sas.table().add_summary("AGE", "WEIGHTBL", stats="mean (sd)")
```

### `count_stats=`: the same statistics in all counts

If all tables of a study print the same statistics, write them once, with the subjects:

```python
study = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    count_stats="n (%) [events]",
)
study.table(adae).add_count(rows="Any adverse event").add_count("AESEV")
```

A table can have its own. It replaces the one of the study:

```python
study.table(count_stats="n (%)").add_count("SEX")
```

| The statistics stand in | They are used |
|---|---|
| the step, `stats=` | Always |
| the table, `count_stats=` or `summary_stats=` | If the step has no `stats` |
| `ts.subject_data`, the same two words | If neither of them has one |

### `summary_stats=`: the same statistics in all summaries

Each summary prints n and mean (SD), without a word in the step:

```python
short = ts.subject_data(
    adsl, id="USUBJID", by="TRT01A", summary_stats=["n", "mean (sd)"]
)
short.table().add_summary("AGE", "WEIGHTBL")
```

### `na_values=`: values that stand for a missing one

Here, site 701 writes 999 for a weight and a BMI that it does not know. Without `na_values`, they would be part of the
mean:

```python
unknown = adsl["SITEID"] == 701
coded = adsl.assign(
    WEIGHTBL=adsl["WEIGHTBL"].mask(unknown, 999), BMIBL=adsl["BMIBL"].mask(unknown, 999)
)
known = ts.subject_data(
    coded, id="USUBJID", by="TRT01A", na_values={"WEIGHTBL": [999], "BMIBL": [999]}
)
known.table().add_summary("WEIGHTBL", "BMIBL", stats=["n", "mean (sd)"])
```

### `crossover=`: several treatments for each subject

In `trial`, each subject has two rows, one for the test product and one for the reference. `crossover=True` allows this,
and N is the number of subjects with each product:

```python
trial = pd.read_csv("data/crossover.csv")
both = ts.subject_data(trial, id="SUBJECT", by="TREATMENT", crossover=True)
both.table().add_summary("AUC", "CMAX", stats="mean (sd)")
```

[`.add_comparison()`](table/add_comparison.md#the-same-subjects-in-both-treatments) then needs a paired test.

### `.listing()`: the records themselves

A listing has one line for each record, and nothing is counted. The events are joined with the subjects, so the
variables can come from both. Here all serious events:

```python
safety.listing(
    adae,
    columns=["USUBJID", "AGE", "AEDECOD", "AESEV"],
    where={"AESER": "Y"},
    row_groups="TRT01A",
    labels={"TRT01A": "Treatment", "USUBJID": "Patient", "AGE": "Age", "AEDECOD": "Event"},
)
```

- `columns` names the variables that print, from left to right.
- `where` chooses the records. A variable of the subjects works here too, `{"SEX": "F"}`, because a listing has no N.
- `row_groups` prints a value once, in a column of its own at the left. For a line above the rows, add
  `layout="compact"`.
- A list inside `columns` or `row_groups` is one column. Its variables stand below each other, each with a slash at its
  end, and the label has the same lines:

    ```python
    safety.listing(
        adae,
        row_groups=[["USUBJID", "TRT01A"], ["AGE", "SEX", "RACE"]],
        columns=[["AEBODSYS", "AEDECOD"], ["ASTDY", "AENDY"]],
        where={"AESER": "Y"},
        labels={"AEBODSYS": "Class", "AEDECOD": "Term", "ASTDY": "First day", "AENDY": "Last day"},
    )
    ```

    An empty line then stands between two records. `.blank_lines(visible=False)` takes it away. The later steps still
    know each variable: `.cells(columns="AENDY", when="missing", text="Ongoing")` changes only the last day.
- `pages` starts a page for each value that has a record. Write the variable in braces, and the title of each page
  prints its value:

    ```python
    safety.listing(
        adae,
        columns=["USUBJID", "AEDECOD"],
        where={"AESER": "Y"},
        pages="TRT01A",
    ).title("Serious adverse events", "Treatment: {TRT01A}")
    ```

- `levels` and `labels` work as in `.table()`: `levels={"SEX": {"Women": "F", "Men": "M"}}` prints "Women" in place of F.
- Pages and row groups stand in the order of their values, or in that of `levels=`. An empty value comes last.
- The lines keep the order of your data within a page and a row group. For another order, sort the data first:
  `adae.sort_values("ASTDY")`.
- Records of subjects that `where=` of `ts.subject_data()` leaves out do not print. A footnote says how many there are.
- Decimals print as the data have them. Round a calculated variable first: `adlb.assign(RATIO=adlb["RATIO"].round(2))`.
- Without data, `safety.listing(columns=["USUBJID", "AGE"])` lists the subjects.
- It returns a [`Report`](https://vthanik.github.io/tabreport/reference/report.html), with `.title()`, `.add_footnote()`,
  `.save()` and the other steps of the look.

### `.theme()`: one look for the whole study

Write your [theme](https://vthanik.github.io/tabreport/reference/own_theme.html) once, with the subjects. Every table,
listing and figure of the study then has it:

```python
import tabreport as tr

ours = (
    tr.Theme()
    .precision(mean=".2f", sd=".3f")
    .stat_labels({"n (%)": "No. (%)"})
    .add_footnote("Source: ADSL.")
)
styled = safety.theme(ours)
styled.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
```

What a single table says itself wins, here the decimals of the mean:

```python
styled.table().add_summary("AGE", stats="mean (sd)").precision(mean=".1f")
```

- The name of a look works too: `safety.theme("journal")`.
- What a table does not have is skipped. The theme above also fits a table of events, which has no mean.
- A misspelled statistic or treatment in the theme stops at `.theme()`, before the first table. "PLACEBO" for the
  treatment "Placebo" gives a message and stops nothing, because it can be a text of another table.
- `table.theme(other)` lies on top of the theme of the study. If it starts from another look, such as `"journal"`, it
  replaces its font, paper and lines.
- A second `.theme()` of the study replaces the first: `safety.theme(a).theme(b)` has only `b`.
- `.plot_theme()` lies on top of it in the figures, whichever of the two you write first.
- `ts.concat()` and `ts.plot.combine()` stop if their tables or figures come from studies with different themes.
- A figure takes the font, the colors, the texts of `.replace_text()` and the footnotes. The page header stands in a report:
  `tr.Report(figure)`.
- `.numbers["text"]` is what the table prints, so it has the decimals and texts of the theme.

### `.n`: the number of subjects

`n` is one number for all subjects, for example for a title. It follows `where`, so it always fits the tables:

```python
f"Safety population (N = {safety.n})"
```

| You want the N of | Write | Result |
|---|---|---|
| All subjects | `safety.n` | `254` |
| Each group in the labels of a table | Nothing, it is always there. [Another text](table/look.md#column_headers) | `N=86` |
| Each page of a table | Nothing, N is counted again on each page if `pages` is a variable of the subjects | `N=53` |
| Each row group or subgroup of a table | Nothing, it stands beside the name of the row group. If the columns are treatments, each has its own N there | `(N=53)` |
| One group, as a number | `n` of a second object, as below | `86` |

For a number in a text, define the smaller group too. Its `n` counts only these subjects:

```python
placebo = ts.subject_data(adsl, id="USUBJID", where={"SAFFL": "Y", "TRT01A": "Placebo"})
f"Placebo (N = {placebo.n})"
```

### Data with other variable names

Give the variable with the subject the same name first:

```python
other = pd.DataFrame({"patient_no": ["01-701-1015", "01-701-1023"], "term": "Rash"})
safety.table(other.rename(columns={"patient_no": "USUBJID"})).add_count("term")
```

### Polars

A Polars data frame works in the same way:

```python
import polars as pl

people = ts.subject_data(pl.read_csv("data/adsl.csv"), id="USUBJID", by="TRT01A")
people.table().add_summary("AGE", stats="mean (sd)")
```

### Errors

A statistic that is misspelled in the theme of the study:

```{.python .error}
safety.theme(tr.Theme().precision(maen=".2f"))
```

A variable that does not exist. The message suggests the closest name:

```{.python .error}
ts.subject_data(adsl, id="USUBJID", by="TRT01")
```

Two rows for the same subject, who would be counted twice:

```{.python .error}
twice = pd.concat([adsl, adsl.head(2)])
ts.subject_data(twice, id="USUBJID", by="TRT01A")
```
