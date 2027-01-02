{{signature}}

## See also

| | |
|---|---|
| [`Table.add_count`](../table/add_count.md) | Number of subjects with an event |
| [`plot.volcano`](volcano.md) | Effect and p-value of every event |
| [`plot.butterfly`](butterfly.md) | Bars of two groups back to back |
| [`plot.forest`](forest.md) | Forest plot: estimates with their intervals |
| [Change a figure](../figure.md) | Columns of text, axes, colors and size: a method for each part |
| [Size of an effect](../../guide/figures/effects.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each event. A subject with several rows is counted once. Subjects
    without an event are not in it, so the figure also needs all subjects, from `ts.subject_data` or
    `subject_data`.

`column`
:   Variable with the name of the event, for example `"AEDECOD"`. Each value becomes a row of the figure.
    Empty cells have the row [`Missing`](bars.md#missing-values).

`row_groups`
:   Variable with the class of the event: `row_groups="AEBODSYS"`. Each class is shown as a bold name
    with its events below it, and `sort` applies within each class. Default: one list.

`at_least`
:   Shows only events that reach this frequency in at least one group: a percent, `at_least="5%"`,
    or a number of subjects, `at_least=10`. Default: all events. A note states the limit.

`top`
:   Shows only the most frequent events over all groups, for example `top=8` for eight of them. Those
    as frequent as the last one are shown too, and a note says so. With `row_groups`, the most frequent ones within
    each class.

`sort`
:   Order of the events, by a rule.

    - `"frequency"`: most subjects first. The default. After `.add_comparison()`, the default is the largest
      difference or ratio first.
    - `"events"`: most rows first. A subject can count several times.
    - `"alphabetical"`: from A to Z.
    - A list of these, for example `["frequency", "alphabetical"]`: the second rule decides where the first one
      finds no difference.
    - With `row_groups`, a dictionary with a rule for the classes and one for the events within them, for
      example `{"AEBODSYS": "alphabetical", "AEDECOD": "frequency"}`.

    For your own selection and order, list the events in `levels` instead: `{"AEDECOD": ["Nausea",
    "Vomiting"]}`.

`sort_by`
:   Order of the events, by something that you name. Write it in place of `sort`, not beside it.

    - The name of a group, for example `"Xanomeline High Dose"`: the highest percent in this group first.
    - The name of a variable of your data: the smallest value first, and texts by the alphabet.
    - A list of these, for example `["Xanomeline High Dose", "AEDECOD"]`: first by the group, and equal events by their name.

`ascending`
:   Direction of `sort` or `sort_by`, as in pandas. Without it, each rule has the direction described above.

    - `True`: smallest number first, or A to Z.
    - `False`: largest number first, or Z to A.
    - A list with one value for each name, if `sort_by` is a list: `sort_by=["Placebo", "Xanomeline High Dose"],
      ascending=[False, True]`.
    - A dictionary with the same variables, if `sort` is a dictionary, for example
      `{"AEBODSYS": False}`.

`at_risk`
:   For events that only some subjects can have. Give the name of the event first, then the condition
    for the subjects who can have it, for example `at_risk={"Prostate cancer": {"SEX": "M"}}`. The
    percent of this event is then calculated only for the men. If another subject has the event, it is
    not counted, and a warning says so. Write the condition as in `where`, with a variable of the
    subjects. All other events do not change.

`per_page`
:   Number of rows in one picture, with the labels, for example `per_page=15`. The other events are in further
    pictures with the same axes, and a report puts each picture on its own page. Default: up to 20 rows, or fewer
    with three or more groups, divided evenly.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adae` one row
for each adverse event. `TRTEMFL` is `Y` for events that began on treatment. `adcm` contains the medications,
`admh` the medical history, and `addv` the protocol deviations, which are simulated.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adcm = pd.read_csv("data/adcm.csv")
admh = pd.read_csv("data/admh.csv")
addv = pd.read_csv("data/addv.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AEDECOD": "Adverse event"},
)
```

### The percent in each group

`at_least` selects the more frequent events. A subject with several events of the same name is
counted once:

```python
safety.plot.dots(adae, "AEDECOD", where={"TRTEMFL": "Y"}, at_least="12%")
```

### `column=`: another variable

`AEBODSYS` is the system organ class of each event. A subject is counted once in each class:

```python
safety.plot.dots(
    adae,
    column="AEBODSYS",
    where={"TRTEMFL": "Y"},
    at_least="20%",
    labels={"AEBODSYS": "System organ class"},
)
```

Other events work in the same way, here the medication classes and the diseases before the study:

```python
safety.plot.dots(adcm, "CMCLAS", labels={"CMCLAS": "Medication class"})
```

```python
safety.plot.dots(admh, "MHDECOD", at_least="15%", labels={"MHDECOD": "Disease"})
```

### `.add_comparison()`: the difference from a reference group

The right panel shows the percent of each group minus the percent with placebo, with the 95%
confidence interval. The largest difference is at the top:

```python
frequent = {"where": {"TRTEMFL": "Y"}, "at_least": "12%"}
events = safety.plot.dots(adae, "AEDECOD", **frequent)
events.add_comparison("difference (ci)", reference="Placebo")
```

A figure of two groups is easier to read. `levels` selects them:

```python
two = {**frequent, "levels": {"TRT01A": ["Placebo", "Xanomeline High Dose"]}}
events = safety.plot.dots(adae, "AEDECOD", **two)
events.add_comparison("difference (ci)", reference="Placebo")
```

The risk ratio is one percent divided by the other, so 2 means twice as many subjects:

```python
events.add_comparison("risk ratio (ci)", reference="Placebo")
```

The odds ratio is the ratio of the odds, the number of subjects with the event divided by the
number without it. Ratios are drawn on a log axis. If nobody in a group had the event, there is no ratio:

```python
events.add_comparison("odds ratio (ci)", reference="Placebo")
```

`favors` writes below the axis what each side means:

```python
events.add_comparison(
    "difference (ci)",
    reference="Placebo",
    favors=("More with placebo", "More with high dose"),
)
```

The level and the method stand inside the brackets. The default is 95%, with the method of Newcombe for a
difference:

```python
events.add_comparison("difference (90% wald ci)", reference="Placebo")
```

| Statistic | Methods, the default first |
|---|---|
| `"difference"` | `newcombe`, `newcombe corrected`, `miettinen-nurminen`, `mee`, `wald`, `wald corrected`, `agresti-caffo`, `hauck-anderson`, `exact`, `exact plain` |
| `"risk ratio"` | `log`, `miettinen-nurminen`, `koopman` |
| `"odds ratio"` | `log`, `exact`, `mid-p`, `miettinen-nurminen` |

[About these methods](../table/add_comparison.md#methods-of-the-interval).

### `at_least=`: frequent events only

An integer is a number of subjects in at least one group:

```python
safety.plot.dots(
    admh,
    "MHDECOD",
    labels={"MHDECOD": "Disease"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
    at_least=10,
)
```

### `top=`: the most frequent events

The ten terms that the most subjects have, all groups together:

```python
safety.plot.dots(adae, "AEDECOD", where={"TRTEMFL": "Y"}, top=10)
```

### `row_groups=`: the events below their class

```python
safety.plot.dots(adae, "AEDECOD", row_groups="AEBODSYS", **two)
```

Medications below their class:

```python
safety.plot.dots(
    adcm,
    "CMDECOD",
    row_groups="CMCLAS",
    at_least="8%",
    labels={"CMDECOD": "Medication"},
)
```

### `sort=` and `sort_by=`: sort the rows

`"frequency"` places the most frequent event at the top. It is the default without a comparison:

```python
by_number = safety.plot.dots(adae, "AEDECOD", sort="frequency", **two)
by_number.add_comparison("difference (ci)", reference="Placebo")
```

`"events"` counts all events, including several of one subject. Application site irritation moves above rash,
because fewer subjects had it, but more often:

```python
more = {**two, "at_least": "10%"}
safety.plot.dots(adae, "AEDECOD", sort="events", **more)
```

`"alphabetical"` sorts by name:

```python
safety.plot.dots(addv, "DVTERM", sort="alphabetical", labels={"DVTERM": "Deviation"})
```

The name of a group sorts by the percent of this group:

```python
safety.plot.dots(adae, "AEDECOD", sort_by="Xanomeline High Dose", **two)
```

The second value of a list is used for ties. A dictionary sets the order for each variable, here
the classes by name and the events by number:

```python
safety.plot.dots(
    adae,
    "AEDECOD",
    row_groups="AEBODSYS",
    sort={"AEBODSYS": "alphabetical", "AEDECOD": ["frequency", "alphabetical"]},
    **two,
)
```


With `levels`, you set the order and select the events:

```python
safety.plot.dots(
    adae,
    "AEDECOD",
    where={"TRTEMFL": "Y"},
    levels={
        "TRT01A": ["Placebo", "Xanomeline High Dose"],
        "AEDECOD": ["Nausea", "Vomiting", "Diarrhoea"],
    },
).add_comparison("difference (ci)", reference="Placebo")
```

### `ascending=`: turn the order around

`ascending=True` puts the smallest first:

```python
safety.plot.dots(adae, "AEDECOD", ascending=True, **two)
```

### `at_risk=`: events that only some subjects can have

Only men have a prostate, so the percent of this event is calculated for the men:

```python
safety.plot.dots(
    adae,
    "AEDECOD",
    levels={
        "TRT01A": ["Placebo", "Xanomeline High Dose"],
        "AEDECOD": ["Benign prostatic hyperplasia", "Vaginal mycosis", "Dizziness"],
    },
    at_risk={
        "Benign prostatic hyperplasia": {"SEX": "M"},
        "Vaginal mycosis": {"SEX": "F"},
    },
)
```

### Print the percentages

[`data_labels`](../figure/legend-and-texts.md#data_labels) prints each percent beside its dot, in the color of the group:

```python
plot = events.add_comparison("difference (ci)", reference="Placebo")
plot.data_labels()
```

Or name the groups in [`text_columns`](../figure/legend-and-texts.md#text_columns). Each one becomes a column with the number of subjects
and the percent. `"estimate"` is the column with the differences:

```python
plot.text_columns("Placebo", "Xanomeline High Dose", "estimate")
```

### Remove the printed differences

The plots get the room:

```python
plot.text_columns("estimate", visible=False)
```

### Change an axis or the line of no effect

The figure has two x axes. `panel="percent"` is the left one, `panel="effect"` the right one:

```python
(
    plot.x_axis(ticks="every 10", limits=(0, 40), panel="percent")
    .x_axis(ticks="every 20", limits=(-20, 40), panel="effect")
    .reflines(color="red", linestyle="dashed")
)
```

### Change the look of a group

`group` changes the dots, the intervals and the legend together:

```python
plot.group("Placebo", color="gray", marker="diamond").group("Xanomeline High Dose", color="#C0392B")
```

### `per_page=`: several pictures

Each picture has the same axes and the same legend:

```python
safety.plot.dots(adae, "AEDECOD", per_page=3, **two)
```

### Without `ts.subject_data`

`subject_data` is the data frame with all subjects. It is required because subjects without an event
are not in `adae`:

```python
ts.plot.dots(
    adae,
    "AEDECOD",
    id="USUBJID",
    by="TRT01A",
    subject_data=adsl,
    where={"TRTEMFL": "Y"},
    at_least="15%",
)
```

### Errors

A method that does not exist:

```{.python .error}
events.add_comparison("difference (newcomb ci)", reference="Placebo")
```

Without `subject_data`, the denominator is unknown:

```{.python .error}
ts.plot.dots(adae.merge(adsl), "AEDECOD", id="USUBJID", by="TRT01A")
```

`reference` must be one of your groups:

```{.python .error}
events.add_comparison("difference (ci)", reference="placebo")
```

An axis without its name, because there are two:

```{.python .error}
plot.x_axis(ticks="every 10")
```
