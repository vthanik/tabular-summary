{{signature}}

## See also

| | |
|---|---|
| [`plot.survival`](survival.md) | Kaplan-Meier curves, if no other event can come first |
| [`plot.hazard`](hazard.md) | When the events occur |
| [`stat.cumulative_incidence`](../stat/survival.md#cumulative_incidence) | The estimates without a figure, with Gray's test and the Fine-Gray model on the same page |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Time to an event](../../guide/figures/time-to-event.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. After `ts.subject_data`, you can leave it out if the
    times are in the data frame of the subjects.

`time`
:   Variable with the time to the first event of any type, or to the last contact for subjects without
    an event. A subject without a time is excluded, and a note counts them. A negative time raises an
    error.

    - One variable, for example `time="days"`. The axis shows the label of the variable.
    - A dictionary with your own label, for example `time={"days": "Days since the start"}`.

`event`
:   Condition that defines the event of interest. All other events belong in `competing`.

    - A variable and its value, for example `event={"outcome": "died"}`. The axis is labeled `With the
      event (%)`.
    - The same with your own name, for example `event={"Death": {"outcome": "died"}}`. The axis is
      labeled `Death (%)`.

`competing`
:   Condition that defines the competing events, after which the event of interest can no longer
    occur. Required. If there are none, use [`ts.plot.survival`](survival.md) with `curve="events"`.
    Subjects with neither event are censored.

    - One value, for example `competing={"outcome": "transplant"}`.
    - Several values, combined into one competing event, for example `competing={"DCSREAS": ["Death",
      "Lost to follow-up"]}`.
    - The same with your own name, for example `competing={"Transplant": {"outcome": "transplant"}}`. A
      note then names the competing event. Give each event its own name if they are in different variables.

`times`
:   Time, or list of times, at which the figure prints the cumulative incidence with its interval, for
    example `times=12` or `times=[12, 24]`. The times are in the unit of the axis, so in months with
    `display_unit="months"`. `times` needs `time_unit`. A group in which nobody was followed for that long shows
    `NE`. More than four times have no room beside the names: a warning says how to choose some of them.

`competing_curves`
:   If `True`, also draws the cumulative incidence of the competing events, as thin dashed lines in
    the color of the group.

`empty`
:   Meaning of an empty cell in the variables of `event` and `competing`. Such a subject is censored,
    and a note counts them. `"no"` confirms that no event occurred, for example for an empty reason
    for discontinuation, and removes the note.

`time_unit`
:   Unit of the time in the data: `"days"`, `"weeks"`, `"months"` or `"years"`. It labels the axis
    and sets suitable ticks, such as every 6 months. Default: the axis shows the label of the
    variable.

`display_unit`
:   Unit to convert the times to, for example `time_unit="days", display_unit="months"`. Requires
    `time_unit`. A month has 30.4375 days, a year 365.25 days.

`confidence`
:   Confidence level, between 0 and 1: `confidence=0.90` gives 90% intervals. It applies to `times`, to
    `.add_comparison()`, and to the methods `.bands()` and `.error_bars()`. Default: 0.95. The level can also
    stand in a word: `.add_stats("at 12 (90% ci)")`. A figure has one level, so two different ones raise an
    error.

## Examples

The subjects of `liver` were followed for years. Some died, and some received a transplant
first. In the study of `adsl`, the subjects took placebo, a low or a high dose for up to 6
months, and many stopped early. `DCSREAS` is the reason, and `TRTDURD` the number of days on
treatment.

```python
import pandas as pd
import tabsummary as ts

liver = pd.read_csv("data/liver.csv")
adsl = pd.read_csv("data/adsl.csv")
```

### `time=`, `event=` and `competing=`: event and competing event

`time` is the variable with the time, `event` the condition for the event, and `competing` the one for the
competing event. Here, the event is the death.
A subject with a transplant can no longer die with the original liver, so the transplant is a
competing event. All other subjects were alive when last seen and are censored:

```python
ts.plot.cumulative_incidence(
    liver,
    time="days",
    event={"outcome": "died"},
    competing={"outcome": "transplant"},
)
```

Your own names appear in the figure and its notes:

```python
death = {"Death": {"outcome": "died"}}
transplant = {"Transplant": {"outcome": "transplant"}}
ts.plot.cumulative_incidence(liver, time="days", event=death, competing=transplant)
```

### `time_unit=` and `display_unit=`: another unit of time

`time_unit` is the unit in the data, and `display_unit` the one in the figure:

```python
ts.plot.cumulative_incidence(
    liver,
    time="days",
    event=death,
    competing=transplant,
    time_unit="days",
    display_unit="years",
)
```

The next examples use the same words, so they stand in a dictionary once:

```python
waiting = {
    "time": "days",
    "event": death,
    "competing": transplant,
    "time_unit": "days",
    "display_unit": "years",
}
ts.plot.cumulative_incidence(liver, **waiting)
```

### `by=`: one curve for each group

Gray's test compares the groups. It corresponds to the log-rank test for survival curves:

```python
ts.plot.cumulative_incidence(liver, by="treatment", **waiting)
```

### `times=`: the incidence at a fixed time

The percent of subjects with the event until 2 and 5 years:

```python
ts.plot.cumulative_incidence(liver, by="treatment", times=[2, 5], **waiting)
```

### `.add_comparison()`: hazard ratio and p-value

Without it, the figure prints one [Gray's test](../stat/survival.md#gray_test) of all groups together. A
group that contains others, and that of `total`, are not in this test.

`reference` is the reference group. The figure then prints the subdistribution hazard ratio of the
[Fine-Gray model](../stat/survival.md#fine_gray). A ratio above 1 means that the curve of the other group
rises higher:

```python
stages = ts.plot.cumulative_incidence(
    liver, by="stage", where={"stage": [2, 3, 4]}, **waiting
).add_comparison("hazard ratio (ci)", "p-value", reference="2")
stages
```

Each group is compared with the reference on its own, with a model and a test of these two groups. The
p-values are not adjusted for the number of comparisons.

### With `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment. The times are in the same data frame here, so
the figure needs no other. Several reasons form one competing event:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
reasons = [*adsl["DCSREAS"].dropna().unique()]
other = [reason for reason in reasons if reason != "Adverse event"]
stop = {
    "time": "TRTDURD",
    "event": {"Stopped due to an adverse event": {"DCSREAS": "Adverse event"}},
    "competing": {"stopped for another reason": {"DCSREAS": other}},
    "time_unit": "days",
}
safety.plot.cumulative_incidence(**stop)
```

### `empty=`: count empty cells as no event

`DCSREAS` is empty for the subjects who completed the study, and a note of the last figure counts them.
`empty="no"` states that these subjects did not have the event. The numbers stay the same, and the note is
omitted:

```python
stopped = safety.plot.cumulative_incidence(empty="no", **stop)
stopped.x_axis(ticks="every 28", limits=(0, 196))
```

`limits` only shortens the picture. All results still use all data.

### `.bands()` and `.error_bars()`: the confidence intervals

A band for each curve. The axis becomes longer if a band needs it:

```python
arms = ts.plot.cumulative_incidence(liver, by="treatment", **waiting)
arms.bands()
```

With more than two groups, vertical lines at a few times are easier to read. The lines of the groups stand
beside each other:

```python
stages.error_bars(times=[2, 5, 8])
```

### `confidence=`: the confidence level

```python
ts.plot.cumulative_incidence(liver, times=5, confidence=0.90, **waiting).bands()
```

### `competing_curves=`: draw the competing event

The dashed lines show the competing event:

```python
ts.plot.cumulative_incidence(liver, by="treatment", competing_curves=True, **waiting)
```

### `.axis_table()`: the numbers below

`"at risk"` is the number of subjects just before this time. `"events"`, `"competing"` and `"censored"` are
the numbers up to and including this time:

```python
arms.axis_table("at risk", "events", "competing", "censored")
```

In one row for each group:

```python
arms.axis_table("at risk (events)")
```

### `.add_stats()`: which results are printed

Possible names are `"events"`, `"competing"` and `"p-value"`, after a comparison also `"hazard ratio"`, and with
`times=[2, 5]` also `"at 2"` and `"at 5"`, in the order that you want. A dictionary sets your own labels:

```python
stopped.add_stats({"events": "Adverse event / N", "competing": "Other reason"})
```

In the plot, with the legend below it:

```python
arms.add_stats("p-value", loc="upper left")
```

`.add_stats(visible=False)` prints none of them. `plot.results` always has all, not rounded:

```python
stages.results
```

### `.censored()`: mark the censored subjects

The curve shows no marks for the censored subjects by default. `.censored()` shows each as a plus:

```python
arms.censored()
```

### `panels=`: one plot for each value

Gray's test is calculated in each panel:

```python
ts.plot.cumulative_incidence(liver, by="treatment", panels="sex", **waiting)
```

### Errors

Without a competing event, use `ts.plot.survival`:

```{.python .error}
ts.plot.cumulative_incidence(liver, time="days", event={"outcome": "died"})
```

A percent at a certain time requires the time:

```{.python .error}
arms.add_stats("events", "at 5")
```
