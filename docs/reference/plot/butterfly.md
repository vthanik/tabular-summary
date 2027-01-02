{{signature}}

## See also

| | |
|---|---|
| [`plot.dots`](dots.md) | Percents of the groups, with the difference between them |
| [`plot.volcano`](volcano.md) | Effect and p-value of each event |
| [`plot.bars`](bars.md) | Percent of subjects in each category, as bars |
| [`Table.add_count`](../table/add_count.md) | Number of subjects with an event |
| [Change a figure](../figure.md) | Names, numbers, axes, colors and size: a method for each part |
| [Size of an effect](../../guide/figures/effects.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each event. A subject with several rows is counted once. Subjects
    without an event are not in it, so the figure also needs all subjects, from `ts.subject_data` or
    `subject_data`.

    After `ts.subject_data`, you can leave it out to count a variable of the subjects themselves.

`column`
:   Variable to count, for example `"AEDECOD"`, the name of the adverse event, or a variable of the
    subjects such as `"AGEGR1"`, the age group. Each value becomes a row. Empty cells have the row
    [`Missing`](bars.md#missing-values).

`stack`
:   Variable with the severity of the event: `stack="AESEV"`. Each bar is divided from mild, in the
    middle, to severe, at the end. A subject with several events of the same kind is counted once,
    at the worst, so the length of the bar does not change.

    The order of mild, moderate, severe, life-threatening and fatal is known, and so is that of
    `Grade 1` to `Grade 5`. For other values, set it in `levels`, from mild to severe, for example
    `levels={"PAIN": ["a little", "much"]}`.

`stats`
:   Length of the bars.

    - `"percent"`: percent of the subjects of the group.
    - `"n"`: number of subjects.

`at_least`
:   Shows only events that reach this frequency in at least one group: a percent, `at_least="5%"`,
    or a number of subjects, `at_least=10`. Default: all events. A note states the limit.

`top`
:   Shows only the most frequent events over all groups, for example `top=8` for eight of them. Those
    as frequent as the last one are shown too, and a note says so.

`sort`
:   Order of the events, by a rule.

    - `"frequency"`: most subjects first. The default.
    - `"events"`: most rows first. A subject can count several times.
    - `"alphabetical"`: from A to Z.
    - A list of these, for example `["frequency", "alphabetical"]`: the second rule decides where the first one
      finds no difference.

    For your own selection and order, list the events in `levels` instead: `{"AEDECOD": ["Nausea",
    "Vomiting"]}`.

`sort_by`
:   Order of the events, by something that you name. Write it in place of `sort`, not beside it.

    - The name of a group, for example `"Placebo"`: the highest percent in this group first.
    - The name of a variable of your data: the smallest value first, and texts by the alphabet.
    - A list of these, for example `["Placebo", "AEDECOD"]`: first by the group, and equal events by their name.

`ascending`
:   Direction of `sort` or `sort_by`, as in pandas. Without it, each rule has the direction described above.

    - `True`: smallest number first, or A to Z.
    - `False`: largest number first, or Z to A.
    - A list with one value for each name, if `sort_by` is a list: `sort_by=["Placebo", "Xanomeline High Dose"],
      ascending=[False, True]`.

`at_risk`
:   For events that only some subjects can have. Give the name of the event first, then the condition
    for the subjects who can have it, for example `at_risk={"Prostate cancer": {"SEX": "M"}}`. The
    percent of this event is then calculated only for the men. If another subject has the event, it is
    not counted, and a warning says so. Write the condition as in `where`, with a variable of the
    subjects. All other events do not change.

`per_page`
:   Number of rows in one picture: `per_page=15`. The other events are in the next pictures, with the
    same axes. Default: up to 20 rows, and the events are divided evenly.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adae` one row
for each adverse event. `TRTEMFL` is `Y` for events that began on treatment. `adcm` contains the medications
and `admh` the medical history.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adcm = pd.read_csv("data/adcm.csv")
admh = pd.read_csv("data/admh.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
    labels={"AEDECOD": "Adverse event", "AESEV": "Severity"},
)
```

### Two groups back to back

Both sides have the same scale. A subject with several events of the same name is counted once.
`at_least` selects the more frequent events:

```python
began = {"TRTEMFL": "Y"}
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%")
```

### `column=`: another variable

`AEBODSYS` is the system organ class of each event. A subject is counted once in each class:

```python
safety.plot.butterfly(
    adae,
    column="AEBODSYS",
    where=began,
    at_least="10%",
    labels={"AEBODSYS": "System organ class"},
)
```

Other events work in the same way, here the medication classes:

```python
safety.plot.butterfly(adcm, "CMCLAS", labels={"CMCLAS": "Medication class"})
```

### `stack=`: stack by severity

Each subject is counted once, at the worst severity. The usual order from mild to severe is
recognized:

```python
safety.plot.butterfly(
    adae,
    "AEDECOD",
    where=began,
    at_least="10%",
    stack="AESEV",
)
```

`levels` sets new names:

```python
severity = {"Mild": "MILD", "Moderate": "MODERATE", "Severe": "SEVERE"}
safety.plot.butterfly(
    adae,
    "AEDECOD",
    where=began,
    at_least="10%",
    stack="AESEV",
    levels={"AESEV": severity},
)
```

### `stats=`: the number of subjects

The default is `"percent"`. `"n"` shows the number of subjects:

```python
safety.plot.butterfly(
    admh, "MHDECOD", at_least="15%", stats="n", labels={"MHDECOD": "Disease"}
)
```

### `at_least=`: frequent events only

An integer is a number of subjects in at least one group:

```python
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least=10)
```

### `top=`: the most frequent events

The ten terms that the most subjects have, all groups together:

```python
safety.plot.butterfly(adae, "AEDECOD", where=began, top=10)
```

### `sort=` and `sort_by=`: sort the rows

The default is `"frequency"`, the number of subjects with the event. `"events"` counts all
events, including several of one subject. Application site irritation moves above rash, because fewer subjects
had it, but more often:

```python
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%", sort="events")
```

`"alphabetical"` sorts by name:

```python
safety.plot.butterfly(
    adcm, "CMCLAS", sort="alphabetical", labels={"CMCLAS": "Medication class"}
)
```

The name of a group sorts by this group:

```python
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%", sort_by="Placebo")
```

The second rule of a list is used for ties:

```python
order = ["frequency", "alphabetical"]
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%", sort=order)
```

With `levels`, you set the order and select the events:

```python
stomach = ["Nausea", "Vomiting", "Diarrhoea"]
safety.plot.butterfly(adae, "AEDECOD", where=began, levels={"AEDECOD": stomach})
```

### `ascending=`: turn the order around

`ascending=True` puts the smallest first:

```python
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%", ascending=True)
```

With a list in `sort_by`, write a list here too. Here, the highest percent with placebo is at the top, and equal
percents go from Z to A:

```python
safety.plot.butterfly(
    adae,
    "AEDECOD",
    where=began,
    at_least="10%",
    sort_by=["Placebo", "AEDECOD"],
    ascending=[False, False],
)
```

### `at_risk=`: events that only some subjects can have

Only men have a prostate, so the percent of this event is calculated for the men:

```python
safety.plot.butterfly(
    adae,
    "AEDECOD",
    levels={"AEDECOD": ["Benign prostatic hyperplasia", "Vaginal mycosis", "Dizziness"]},
    at_risk={
        "Benign prostatic hyperplasia": {"SEX": "M"},
        "Vaginal mycosis": {"SEX": "F"},
    },
)
```

### `per_page=`: several pictures

By default, one picture has at most 20 rows. More events give more pictures with the same axes:

```python
safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%", per_page=6)
```

In a report, each picture has its own page. To save the pictures, write `save("events.pdf")` or
`save("events-{page}.png")`.

### Three groups: combine or choose

The figure has two sides. With three groups, combine two of them in `levels`. The key is the new
name, and the value the groups in the data:

```python
combined = {
    "TRT01A": {
        "Placebo": "Placebo",
        "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
    }
}
safety.plot.butterfly(
    adae, "AEDECOD", where={"TRTEMFL": "Y"}, levels=combined, at_least="10%"
)
```

To compare two of the three groups, name only these: `levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]}`.
`total` adds a group, so it is not possible here.

### Data with one row for each subject

The figure can also show the subjects themselves, here their age and sex:

```python
safety.plot.butterfly(
    "AGEGR1", by="SEX", levels={"SEX": {"Women": "F", "Men": "M"}}, stats="n"
)
```

### Change the colors, the axes and the numbers

A method changes each part. [`group`](../figure.md) sets the color of a side, or of a severity if
there is `stack`. [`x_axis`](../figure.md) changes the axes of both sides together:

```python
plot = safety.plot.butterfly(adae, "AEDECOD", where=began, at_least="10%")
plot = plot.group("Placebo", color="#BFC5CC").group(
    "Xanomeline High Dose", color="#C0392B"
)
plot.x_axis(limits=(0, 40), ticks="every 10", label="Percent of subjects")
```

`data_labels(visible=False)` removes the numbers. A line at a limit helps to compare the rows without
them:

```python
plot.data_labels(visible=False).add_refline(x=10, label="10%")
```

For a journal column, set the width and the size of the letters:

```python
plot.layout(width="89mm").font(fontsize=7)
```

### Errors

The figure has two sides, so it requires exactly two groups:

```{.python .error}
three = {"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]}
safety.plot.butterfly(adae, "AEDECOD", levels=three)
```

The bars start at 0, because their length shows the value:

```{.python .error}
plot.x_axis(limits=(5, None))
```
