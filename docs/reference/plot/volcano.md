{{signature}}

## See also

| | |
|---|---|
| [`plot.dots`](dots.md) | Percents of the groups, with the difference between them |
| [`plot.butterfly`](butterfly.md) | Bars of two groups back to back |
| [`Table.add_count`](../table/add_count.md) | Number of subjects with an event |
| [Change a figure](../figure.md) | Names, symbols, axes, colors and size: a method for each part |
| [Size of an effect](../../guide/figures/effects.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each event. A subject with several rows is counted once. Subjects
    without an event are not in it, so the figure also needs all subjects, from `ts.subject_data` or
    `subject_data`.

`column`
:   Variable with the name of the event, for example `"AEDECOD"`. Each value becomes a point.

`reference`
:   Reference group, for example `reference="Placebo"`. Required. Points at the right are events that were
    more frequent than in this group. If there are several other groups, each has its own color and
    symbol.

`measure`
:   How two groups are compared.

    - `"difference"`: difference of the percentages. 30% against 10% is 20 percentage points.
    - `"risk ratio"`: ratio of the percentages. 30% against 10% is 3.
    - `"odds ratio"`: ratio of the odds. 30% against 10% is 3.9. For rare events it is close to the
      risk ratio.

    Ratios are drawn on a log axis. If nobody in a group had the event, there is no ratio. The event is
    then a triangle at the left or right edge.

`panels`
:   Variable whose values each get their own plot, for example `panels="SEX"`. The plots have the same axes.

`tests`
:   Test for the p-values, which are not adjusted for multiple testing.

    - `"fisher"`: Fisher's exact test, also valid for rare events.
    - `"chi-square"`: the chi-square test. A note counts the events with an expected count below 5.

`p_line`
:   P-value at which a dashed line is drawn: `p_line=0.01`. Points above it are filled, points below
    it are open. Default: 0.05. `None` removes the line and fills all points.

`label_points`
:   Points to label with the name of the event.

    - A number, for example `label_points=5`: the 5 points with the smallest p-values above the line of
      `p_line`. The default is 10. The number applies to all compared groups together, and with
      `panels` to each panel. `label_points=0` draws no labels.
    - The name of an event, or a list of names, for example `label_points=["Dizziness", "Nausea"]`: these
      events, also below the line.

    A name stands beside its point, or farther away with a line to it. A note counts the names that do not
    fit.

`at_least`
:   Shows only events that reach this frequency in at least one group: a percent, for example
    `at_least="5%"`, or a number of subjects, for example `at_least=10`. Default: all events. A note
    states the limit.

`top`
:   Shows only the most frequent events over all groups, for example `top=8` for eight of them. Those
    as frequent as the last one are shown too, and a note says so.

`at_risk`
:   For events that only some subjects can have. Give the name of the event first, then the condition
    for the subjects who can have it, for example `at_risk={"Prostate cancer": {"SEX": "M"}}`. The
    percent of this event is then calculated only for the men. If another subject has the event, it is
    not counted, and a warning says so. Write the condition as in `where`, with a variable of the
    subjects. All other events do not change.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adae` one row
for each adverse event. `TRTEMFL` is `Y` for events that began on treatment. `admh` contains the diseases that
the subjects had before the study.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
admh = pd.read_csv("data/admh.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
)
```

### `column=` and `reference=`: compare each event with placebo

Give the events, the variable with their names, and the reference group. Events on the right are more frequent
with the high dose, and a higher point has a smaller p-value. `column` is the second parameter, so its name can
be left out, as in the next examples:

```python
began = {"TRTEMFL": "Y"}
plot = safety.plot.volcano(adae, column="AEDECOD", where=began, reference="Placebo")
plot
```

The dashed line is at p = 0.05. With this many tests, some p-values are small by chance. The figure shows which
events to review, and it does not prove a difference.

### `label_points=`: choose the names

A number names the events with the smallest p-values above the line. The default is 10:

```python
safety.plot.volcano(adae, "AEDECOD", where=began, reference="Placebo", label_points=4)
```

A list names these events wherever they are:

```python
safety.plot.volcano(
    adae,
    "AEDECOD",
    where=began,
    reference="Placebo",
    label_points=["Dizziness", "Nausea", "Diarrhoea"],
)
```

### Change names, symbols and axes

Each part has a method, for example `.data_labels()` for the names, `.points()` for the symbols and `.group()`
for the color of a group:

```python
(
    plot.data_labels(fontsize=8)
    .group("Xanomeline High Dose", color="firebrick", marker="circle")
    .x_axis(label="High dose minus placebo (percentage points)", limits=(-10, 30))
    .y_axis(label="Fisher exact test, p-value")
)
```

The y axis is a log axis, so that small p-values are apart from each other. An axis from 0 to 1:

```python
plot.y_axis(scale="linear")
```

### `measure=`: difference or ratio

The default is `"difference"`, one percent minus the other. The risk ratio is one percent
divided by the other:

```python
safety.plot.volcano(
    adae, "AEDECOD", where=began, reference="Placebo", measure="risk ratio", label_points=5
)
```

The odds ratio is the ratio of the odds, the number of subjects with the event divided by the
number without it:

```python
safety.plot.volcano(
    adae, "AEDECOD", where=began, reference="Placebo", measure="odds ratio", label_points=5
)
```

### `p_line=`: the line above which symbols are filled

A line at p = 0.01. Fewer events are above it:

```python
safety.plot.volcano(adae, "AEDECOD", where=began, reference="Placebo", p_line=0.01)
```

`None` removes the line:

```python
safety.plot.volcano(
    adae, "AEDECOD", where=began, reference="Placebo", p_line=None, label_points=3
)
```

### `tests=`: choose the test

The default is Fisher's exact test, which is also valid for rare events. The alternative is the
chi-square test:

```python
safety.plot.volcano(
    adae, "AEDECOD", where=began, reference="Placebo", tests="chi-square", label_points=5
)
```

### Several groups

Each group is compared with the reference group and has its own color and symbol:

```python
three = safety.plot.volcano(
    adae,
    "AEDECOD",
    where=began,
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    reference="Placebo",
    label_points=3,
)
three
```

The figure has 3 names in total, not 3 for each dose. The notes explain why you see fewer points
than events:

| Note | Meaning |
|---|---|
| `368 points at 58 positions` | Events with the same numbers of subjects are at the same position |
| `92 comparisons with no events` | Nobody in the two groups had the event, so there is no point |
| `8 more events above the line not labeled` | They have no name, because of `label_points` |

`levels` can also combine groups, here both doses:

```python
safety.plot.volcano(
    adae,
    "AEDECOD",
    where=began,
    levels={
        "TRT01A": {"Placebo": "Placebo", "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"]}
    },
    reference="Placebo",
    label_points=5,
)
```

### `panels=`: one plot for each sex

```python
safety.plot.volcano(
    adae,
    "AEDECOD",
    where=began,
    reference="Placebo",
    panels="SEX",
    levels={"SEX": {"Women": "F", "Men": "M"}},
    label_points=3,
)
```

### Other variables and other events

`AEBODSYS` is the system organ class of each event. A subject is counted once in each class:

```python
safety.plot.volcano(adae, column="AEBODSYS", where=began, reference="Placebo")
```

The medical history has diseases that began before the treatment, so any difference is due to chance:

```python
safety.plot.volcano(admh, "MHDECOD", reference="Placebo", label_points=5)
```

### `at_least=`: frequent events only

As a percent, or as a number of subjects with `at_least=3`, in at least one group:

```python
safety.plot.volcano(
    adae, "AEDECOD", where=began, reference="Placebo", at_least="5%", label_points=5
)
```

### `top=`: the most frequent events

The twenty terms that the most subjects have, all groups together:

```python
safety.plot.volcano(
    adae, "AEDECOD", where=began, reference="Placebo", top=20, label_points=5
)
```

### `at_risk=`: events that only some subjects can have

Only men have a prostate, so the percent of these events is calculated for the men:

```python
safety.plot.volcano(
    adae,
    "AEDECOD",
    where=began,
    reference="Placebo",
    at_risk={
        "Benign prostatic hyperplasia": {"SEX": "M"},
        "Prostate cancer": {"SEX": "M"},
    },
    label_points=["Benign prostatic hyperplasia", "Prostate cancer"],
)
```

### The numbers

`plot.numbers` has a row for each event and group. `estimate` is the difference or the ratio, and `p_value` the
p-value:

```python
found = plot.numbers.dropna(subset="p_value")
found.sort_values("p_value").head(5)
```

### Errors

The figure requires `reference`:

```{.python .error}
safety.plot.volcano(adae, "AEDECOD")
```

An event that does not exist:

```{.python .error}
safety.plot.volcano(adae, "AEDECOD", reference="Placebo", label_points=["Diziness"])
```
