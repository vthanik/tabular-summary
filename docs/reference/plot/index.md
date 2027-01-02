# Figures

Every figure is a function in `ts.plot`, for example `ts.plot.survival(...)`. Its page describes
the parameters and shows examples to copy.

{{boxes}}

Every figure is also a method of the result of [`ts.subject_data`](../subject_data.md):
`patients.plot.waterfall(...)`. The parameters `id`, `by` and `subject_data` are then set.

To change what you see, such as the legend, an axis or a color, call [a method of the
figure](../figure.md): `plot.legend("upper right")`. [Guide to figures](../../guide/figures.md)

## Shared parameters

These parameters choose the rows and the groups. They mean the same in every figure that has them.

<div class="parameters" markdown>

`id`
:   Variable that identifies the subject: `id="USUBJID"`. Required if a subject has several rows, if
    you use `subject_data`, or if the figure draws a line for each subject. Not needed after
    [`ts.subject_data`](../subject_data.md).

`one_row_per_subject`
:   `True` in place of `id`, if each row of the data is another person and no variable says who. A figure that counts subjects
    stops if you write neither `id` nor this nor `subject_data`, because a person with two rows would count twice.

`by`
:   Variable that defines the groups, for example the treatment. Each group has its own color, and in
    many figures its own line type and symbol. Default: one group with all subjects, or the groups
    of `ts.subject_data`.

    - One variable, for example `by="TRT01A"`, the treatment.
    - A list of variables, for example `by=["TRT01A", "SEX"]`. Each combination, such as `Placebo, F`, is
      a group.

    A subject without a group is excluded, and a note counts them. The order of the groups also sets
    their colors. It comes from `levels`, or else from the [data](../../guide/order.md).

`subject_data`
:   Data frame with all subjects, one row each: `subject_data=adsl`. Use it if `data` does not contain the
    groups, or lacks the subjects without an event. The two are joined on the `id` variable. Not
    needed after `ts.subject_data`.

`where`
:   Selects rows of the data. Default: all rows.

    - The variable has one value, for example `{"PARAMCD": "SYSBP"}` for the systolic blood pressure.
    - The variable has one of several values, for example `{"AVISIT": ["Week 8", "Week 16"]}` for two
      visits.
    - A comparison with `>`, `>=`, `<` or `<=`, for example `{"AGE": ">=65, <75"}`. A comma means
      "and". Dates and times work too: `{"RANDDT": ">=2013-06-01"}`, `{"CLOCK": ">=2024-03-04 08:30"}`.
      A date without a sign is the whole day or month: `{"RANDDT": "2013-06"}`.
      [More on them](../../guide/order.md#select-dates-and-times).
    - Any other value, for example `{"RACE": "!=White"}`.
    - The cell is empty, for example `{"DTHMONTH": None}` for subjects without a month of death, or not
      empty, `{"DTHMONTH": "!="}`.

    If you name several variables, all conditions must be true. If no rows are left, an error says so. A
    value that nobody has is an error too, and the message shows the values of the variable. If you expect it
    later, as in a study that still runs, name it in `levels`.
    After `ts.subject_data`, a variable of the subjects, such as the sex, belongs in the `where` of
    `ts.subject_data`.

`na_values`
:   Values that stand for a missing one, always with their variable, for example `{"AVAL": [-9], "LB*": [999]}`. They
    become empty before every `where`, also in a data frame inside a part such as `marks`, and a note says how many
    of them the data of the figure have. It is the same parameter as in [a table](../table.md#na_values-values-that-stand-for-a-missing-one).
    Codes of the subjects stand in [`ts.subject_data`](../subject_data.md#na_values-values-that-stand-for-a-missing-one),
    once for all tables and figures.

`levels`
:   Order and names of the values of a variable: groups, visits, the values of `panels` and of a
    color.

    - A list sets the order, for example `{"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]}`.
    - A dictionary also renames, for example `{"SEX": {"Women": "F", "Men": "M"}}`. The new name comes
      first, then the value in the data.
    - A list inside this dictionary combines values, for example `{"TRT01A": {"Placebo": "Placebo",
      "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"]}}`. The doses may also stand there on their own, beside
      `"Any dose"`. Such a group takes no part in a test. Two groups that share only some of their values
      are an error.

    A value that you do not list is excluded, so you can also use `levels` to select groups. A note
    counts it, except for visits. The note also names a dose that stands only inside a class, if the
    others stand there on their own. Methods such as
    [`.group()`](../figure/legend-and-texts.md#group) use the new names.

`total`
:   Adds a group with all subjects. `True` labels it `Total`; a string is your own label:
    `total="All patients"`. Not in figures that draw each subject once.

`labels`
:   Labels for your variables on axes, in the legend and above panels: `labels={"AVAL": "Systolic blood
    pressure (mmHg)"}`. One dictionary can serve all figures. An empty text, `{"AGE": ""}`,
    leaves the name out. Not needed if the data frame has its labels, as a SAS data set does. For a
    single axis: [`.y_axis(label=)`](../figure/axes-and-grid.md#y_axis).

`panels`
:   One variable that splits the figure into panels, one for each value: `panels="SEX"`. Their order and
    names come from `levels`. [`.layout(columns=2)`](../figure/the-whole-figure.md#layout) sets how many
    stand beside each other. The panels share the time axis, and also the value axis if their values
    are similar. In figures of values over time, such as `means`, each panel has its own value axis if
    the ranges differ strongly, as for several laboratory tests, and a note says so.

`pages`
:   One picture for each value of a variable: `pages="SEX"`. A list, `pages=["TRT01A", "SEX"]`, gives one for
    each combination, and its first variable changes slowest. Each picture has its own label, such as
    `Sex: F`, its own numbers of subjects and its own axes. The groups have the same colors on all of them.
    Not in `profile` and `timeline`, which show one subject.

`per_page`
:   Number of plots in one picture, for a figure with many `panels` or with a list of variables: `per_page=6`. The
    other plots are in the next pictures, with the same size, axes and legend. In `bars`, `butterfly`, `dots`,
    `forest`, `heatmap` and `swimmer`, it is the number of rows.

</div>

## Examples

`adsl` and `advs` come from a public CDISC study, with one row for each subject and one row for each blood
pressure measurement.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
```

### `id` and `by=`: subjects and groups

```python
ts.plot.boxplot(adsl, "AGE", id="USUBJID", by="TRT01A")
```

Two variables form one group for each combination:

```python
ts.plot.boxplot(adsl, "AGE", id="USUBJID", by=["TRT01A", "SEX"])
```

Here, the treatment of ten subjects is not known. They are not in the figure, and a note counts them:

```python
unknown = adsl.assign(TRT01A=adsl["TRT01A"].where(adsl.index >= 10))
ts.plot.boxplot(unknown, "AGE", id="USUBJID", by="TRT01A")
```

### `subject_data=`: groups from another data frame

`advs` does not contain the treatment. It is taken from `adsl` for the same `USUBJID`:

```python
pressure = {"PARAMCD": "SYSBP", "AVISIT": ["Baseline", "Week 8", "Week 24"]}
ts.plot.boxplot(
    advs,
    "AVAL",
    x="AVISIT",
    where=pressure,
    id="USUBJID",
    by="TRT01A",
    subject_data=adsl,
)
```

With `ts.subject_data`, you set this once for all figures:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AVAL": "Systolic blood pressure (mmHg)", "AVISIT": "Visit"},
)
safety.plot.boxplot(advs, "AVAL", x="AVISIT", where=pressure)
```

### `where=`: select rows

A string or a number selects the rows with this value, and a list the rows with any of its values, as in
`pressure` above. A condition for numbers, here for subjects with a high value at baseline:

```python
high = {**pressure, "BASE": ">=140"}
safety.plot.boxplot(advs, "AVAL", x="AVISIT", where=high)
```

Other conditions:

| Condition | Rows that are kept |
|---|---|
| `{"AGE": ">=65, <75"}` | From 65 to below 75. A comma means "and" |
| `{"AGE": [">80", "<60"]}` | Above 80 or below 60. A list means "or" |
| `{"RACE": "!=White"}` | Any other value, also an empty cell |
| `{"SEX": ["!=F", "!=M"]}` | None of these values |
| `{"DCSREAS": None}` | The cell is empty |
| `{"DCSREAS": "!="}` | The cell is not empty |
| `{"RANDDT": "2013-06-15"}` | On this day, at any time. `"2013-06"` is the whole month |
| `{"RANDDT": ">=2013-06-01"}` | On or after this date |
| `{"CLOCK": ">=2024-03-04 08:30"}` | From this date and time |
| `{"TIME": ">=08:30, <12:00"}` | Between these times on any day |

For an equal number, write the number, `{"AGE": 65}`. Upper and lower case differ: `"f"` is not `"F"`. The
youngest and the oldest subjects together:

```python
ts.plot.boxplot(adsl, "AGE", id="USUBJID", by="TRT01A", where={"AGE": [">80", "<60"]})
```

### `na_values=`: values that stand for a missing one

Here, the value -9 says that nobody measured the blood pressure. Without `na_values`, it would be drawn as a pressure:

```python
coded = advs.assign(AVAL=advs["AVAL"].where(advs["AVAL"] >= 100, -9))
safety.plot.boxplot(coded, "AVAL", x="AVISIT", where=pressure, na_values={"AVAL": [-9]})
```

### `levels=`: order, names and combined groups

A list sets the order. Only the groups in the list are shown:

```python
two = {"TRT01A": ["Xanomeline High Dose", "Placebo"]}
safety.plot.boxplot(advs, "AVAL", x="AVISIT", where=pressure, levels=two)
```

A dictionary also sets new names. A list inside it combines groups:

```python
joined = {
    "TRT01A": {
        "Control": "Placebo",
        "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
    }
}
safety.plot.boxplot(advs, "AVAL", x="AVISIT", where=pressure, levels=joined)
```

What happens to a value that you leave out:

| `levels` for | The other values |
|---|---|
| Groups, and panels of `means` | Excluded, and a note counts them |
| Visits | Excluded without a note |
| `state` in `states` | A white area, and a note |
| `color`, and panels of figures with one line, bar or symbol for each subject | An error, because each subject needs a place. To leave out subjects, use `where` in `ts.subject_data` |

A group may stand there on its own and also in a larger one:

```python
doses = {
    "Placebo": "Placebo",
    "Xanomeline Low Dose": "Xanomeline Low Dose",
    "Xanomeline High Dose": "Xanomeline High Dose",
    "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
}
safety.plot.boxplot("AGE", levels={"TRT01A": doses})
```

### `total=`: add a total group

`True` calls it `Total`. Or write your own label:

```python
safety.plot.boxplot("AGE", total="All patients")
```

### `labels=`: label the variables

```python
safety.plot.boxplot("AGE", labels={"AGE": "Age (years)"})
```

### `panels=`: one panel for each value

`levels` sets the names and the order:

```python
safety.plot.boxplot(
    advs,
    "AVAL",
    x="AVISIT",
    where=pressure,
    panels="SEX",
    levels={"SEX": {"Women": "F", "Men": "M"}},
)
```

### `pages=`: one picture for each value

`{SEX}` in a title, in another text that you write or in the name of a file is the value of the page. A picture whose title does not say it
has the label above the plot:

```python
sexes = safety.plot.boxplot("AGE", pages="SEX", labels={"SEX": "Sex"})
sexes
```

```{.python .skip}
sexes.title("Age, {SEX}").save("age.pdf", "age-{SEX}.png")
```

A PDF with one name holds all pictures, each on a page. The other formats need a file for each.

In a report for PDF, Word, RTF or Excel, one file holds all pictures, each on its own page:

```python
import tabreport as tr

titled = sexes.title("Figure 14.1", "Age, {SEX}")
tr.Report(titled).save("age.pdf", "age.docx", "age.rtf", "age.xlsx")
```

A list gives a picture for each combination:

```python
safety.plot.boxplot("AGE", pages=["TRT01A", "SEX"])
```

A value or combination without subjects has no page. If you want to see it, name its values in `levels`. Here,
no man is 89 or older, and the page for men stays, without values:

```python
oldest = {"where": {"AGE": ">=89"}, "levels": {"SEX": ["F", "M"]}}
safety.plot.boxplot("AGE", pages="SEX", **oldest)
```

### `per_page=`: many plots on several pages

One plot for each test, and four plots in each picture:

```python
adlb = pd.read_csv("data/adlb.csv")
tests = safety.plot.boxplot(
    adlb, "AVAL", x="AVISIT", panels="PARAM", per_page=4, labels={"AVAL": "Value"}
)
tests
```

As with `pages`, a PDF holds all pictures. `{page}` is the number of the picture, in the name of a file and in
a title:

```{.python .skip}
tests.save("tests.pdf", "tests-{page}.png")
```

Of several variables, each has a plot, and `per_page` divides them in the same way:

```python
safety.plot.histogram(["AGE", "WEIGHTBL", "HEIGHTBL"], per_page=3)
```

### Errors

A variable with a wrong name:

```{.python .error}
ts.plot.boxplot(adsl, "AGE", by="TRT1A")
```

A value that nobody has:

```{.python .error}
safety.plot.boxplot(advs, "AVAL", x="AVISIT", where={"PARAMCD": "SBP"})
```

A subject with several values in one box, here because `x="AVISIT"` is left out:

```{.python .error}
safety.plot.boxplot(advs, "AVAL", where=pressure)
```
