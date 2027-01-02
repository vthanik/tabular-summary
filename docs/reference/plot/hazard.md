{{signature}}

## See also

| | |
|---|---|
| [`plot.survival`](survival.md) | Percent of subjects without the event, as a curve |
| [`plot.cumulative_incidence`](cumulative_incidence.md) | Percent of subjects with the event, with a competing event |
| [`stat.life_table`](../stat/survival.md#life_table) | The same hazard as a table |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Time to an event](../../guide/figures/time-to-event.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. After `ts.subject_data`, you can leave it out if the
    times are in the data frame of the subjects.

`time`
:   Variable with the time to the event, or to the last contact for subjects without the event. A
    subject without a time is excluded, and a note counts them.

    - One variable, for example `time="days"`. The axis shows the label of the variable.
    - A dictionary with your own label, for example `time={"days": "Days since randomization"}`.

`event`
:   Condition that defines the event, for example `event={"died": 1}`. All other subjects are censored. In
    ADaM data, the variable `CNSR` is 0 for an event, so write `{"CNSR": 0}`.

`width`
:   Width of the intervals of time, in the unit of the axis, for example `width=3`. In a short interval,
    few events decide the hazard, so the line jumps. More than 200 intervals raise an error. Default:
    about 10 intervals.

`empty`
:   Meaning of an empty cell in the variable of `event`. `"no"`: the event did not occur. Left out:
    unknown. The subject is excluded, and a note counts them.

`time_unit`
:   Unit of the time in the data: `"days"`, `"weeks"`, `"months"` or `"years"`. It labels both axes and
    sets suitable ticks. Default: the axis shows the label of the variable.

`display_unit`
:   Unit to convert the times to, for example `time_unit="days", display_unit="months"`. Requires
    `time_unit`. The hazard is then the number of events per subject and month.

`confidence`
:   Confidence level, between 0 and 1: `confidence=0.90` gives 90% intervals. It applies to the method
    `.error_bars()` and `.bands()`. Default: 0.95.

## Examples

`lung` contains 228 subjects with advanced lung cancer. `adsl` and `adtte` come from a simulated cancer
trial with two treatments. The time in `AVAL` is in months, and `CNSR` is 0 for a death.

```python
import pandas as pd
import tabsummary as ts

lung = pd.read_csv("data/lung.csv")
adsl = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
```

### `time=` and `event=`: when do the events occur?

The hazard in an interval is the number of events, divided by the time that the subjects spent in the
interval. A hazard of 0.002 per day means about 2 deaths for 1000 subjects observed for a day:

```python
ts.plot.hazard(lung, time="days", event={"died": 1})
```

### `time_unit=` and `display_unit=`: another unit of time

`time_unit` is the unit in the data, and `display_unit` the one in the figure. The hazard is then also per month:
0.05 means about 5 deaths for 100 subjects observed for a month.

```python
ts.plot.hazard(
    lung, time="days", event={"died": 1}, time_unit="days", display_unit="months"
)
```

The next examples use the same words, so they stand in a dictionary once:

```python
died = {"time": "days", "event": {"died": 1}, "time_unit": "days", "display_unit": "months"}
```

### `by=`: one line for each group

```python
ts.plot.hazard(lung, by="sex", **died)
```

In the last intervals few subjects are left, so the lines jump. The numbers at risk below the axis show this.

### `width=`: longer intervals

Longer intervals give a calmer line:

```python
sexes = ts.plot.hazard(lung, by="sex", width=6, **died)
sexes
```

### `.error_bars()`: the confidence intervals

The interval is a normal approximation, and it is cut at 0. An interval of time without an event has a
hazard of 0 and no confidence interval. It also has none if all subjects at risk had the event:

```python
sexes.error_bars()
```

### `.bands()`: the confidence intervals as shaded areas

The area goes in steps like the line. It has a gap where an interval of time has no confidence interval:

```python
sexes.bands()
```

### `confidence=`: the confidence level

```python
ts.plot.hazard(lung, width=6, confidence=0.90, **died).error_bars()
```

### With `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment. `where` selects the rows of `adtte`:

```python
efficacy = ts.subject_data(
    adsl, id="USUBJID", by="TRT01P", levels={"TRT01P": ["Chemotherapy", "New drug"]}
)
death = efficacy.plot.hazard(
    adtte,
    time="AVAL",
    event={"CNSR": 0},
    where={"PARAMCD": "OS"},
    time_unit="months",
    width=6,
)
death
```

### `.axis_table()`: the numbers below

`"at risk"` is the number of subjects just before this time. `"events"` and `"censored"` are the numbers up
to and including this time:

```python
death.axis_table("at risk", "events")
```

### `empty=`: count empty cells as no event

`DCSREAS` is the reason why a subject stopped. It is empty for subjects who completed the trial. `empty="no"`
states that they did not have the event. Without it, the figure would exclude them:

```python
trial = pd.read_csv("data/adsl.csv")
ts.plot.hazard(
    trial,
    time="TRTDURD",
    event={"DCSREAS": "Adverse event"},
    empty="no",
    by="TRT01A",
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    time_unit="days",
    width=28,
)
```

### A log axis

On a log axis, equal distances are equal ratios. A line leaves the plot where an interval has no event,
because 0 has no place there, and a note says so:

```python
sexes.y_axis(scale="log")
```

### The numbers behind the figure

```python
death.numbers
```

The time in an interval is estimated as in a life table: a subject with the event, or censored, in the
interval counts for half of it. In the first 6 months of chemotherapy, 80 subjects start, 5 die and nobody
is censored. The time is 6 × (80 - 5 / 2) = 465 months, and the hazard 5 / 465 = 0.011 per month.

### Errors

An interval needs a width above 0:

```{.python .error}
ts.plot.hazard(lung, width=0, **died)
```

A shaded area belongs to the whole line of a group, so it has no times to choose:

```{.python .error}
sexes.bands(at=[6, 12])
```

The figure prints no statistics:

```{.python .error}
sexes.add_stats("events")
```
