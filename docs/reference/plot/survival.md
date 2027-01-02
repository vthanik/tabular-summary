{{signature}}

## See also

| | |
|---|---|
| [`.add_survival()`](../table/add_survival.md) | Kaplan-Meier estimates as a table |
| [`plot.cumulative_incidence`](cumulative_incidence.md) | Cumulative incidence with a competing event |
| [`plot.forest`](forest.md) | Forest plot: estimates with their intervals |
| [`.add_comparison()`](../figure/put-something-in.md#add_comparison) | Hazard ratio and p-value, also in strata |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Time to an event](../../guide/figures/time-to-event.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. If it has several rows for each, such as one for each endpoint,
    choose the rows with `where={"PARAMCD": "OS"}`.

`time`
:   Variable with the time to the event, or to the last contact for subjects without the event. A
    subject without a time is excluded, and a note counts them.

    - One variable, for example `time="days"`. The axis shows the label of the variable.
    - A dictionary with your own label, for example `time={"days": "Days since randomization"}`.

`event`
:   Condition that defines the event, for example `event={"died": 1}`. All other subjects are censored.
    Compare the number of events with your data: if the values are the wrong way round, the curve is
    wrong, but no error is raised.

    - If several values are the event, use a list, for example `{"DCSREAS": ["Death", "Lack of
      efficacy"]}`.
    - If you name several variables, all conditions must be true, and a note says so: "An event needs
      death = 1 and stroke = 1."
    - In ADaM data, the variable `CNSR` is 0 for an event, so write `{"CNSR": 0}`.

`empty`
:   Meaning of an empty cell in the variable of `event`. `"no"`: the event did not occur, for example
    an empty reason for discontinuation. Left out: unknown. The subject is excluded, and a note
    counts them.

`times`
:   Time, or list of times, at which the figure prints the percent without the event with its interval, for
    example `times=[12, 24]`. The times are in the unit of the axis, so in months with `display_unit="months"`. The
    texts are those of a table with [`.add_survival(times=)`](../table/add_survival.md). Where no subject was
    followed for that long, it prints `NE`. If everybody had the event before, it prints 0. `times` needs
    `time_unit`, so that no one takes 12 days for 12 months. With `display_unit`, a time after the last one in
    the data is an error, because it is often in the wrong unit.

    With `curve="events"`, it is the percent with the event. More than four times have no room beside the
    names: a warning says how to choose some of them.

`curve`
:   `"survival"`, the default, draws the percent without the event, which falls from 100%. `"events"` draws the
    percent with the event, which rises from 0%. This is easier to read for rare events. If another event can occur first, use
    [`ts.plot.cumulative_incidence`](cumulative_incidence.md), because this curve would be too high.

`time_unit`
:   Unit of the time in the data: `"days"`, `"weeks"`, `"months"` or `"years"`. It labels the axis
    and sets suitable ticks, such as every 6 months. Default: the axis shows the label of the
    variable. `times` needs it.

`display_unit`
:   Unit to convert the times to, for example `time_unit="days", display_unit="months"`. Requires
    `time_unit`. A month has 30.4375 days, a year 365.25 days. The median in the legend is converted
    too.

`method`
:   Transformation used for the confidence intervals of the curve and the median. The curve does not
    change. When a curve reaches 0%, its band continues with the limits of the step before, as in R.

    - `"log-log"`: the default, as in SAS. The limits stay between 0% and 100%.
    - `"log"`: the default of the R package `survival`. An upper limit above 100% is cut.
    - `"plain"`: a symmetric interval. Not recommended near 0% and 100%.

`confidence`
:   Confidence level, between 0 and 1: `confidence=0.90` gives 90% intervals. It applies to the
    band, the median and the hazard ratio. Default: 0.95. The level can also stand in a word:
    `.add_stats("median (90% ci)")`. A figure has one level, so two different ones raise an error.

## Examples

`lung` contains 228 subjects with advanced lung cancer, one row for each. `adsl` and `adtte`
come from a simulated cancer trial with two treatments.

```python
import pandas as pd
import tabsummary as ts

lung = pd.read_csv("data/lung.csv")
adsl = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
```

### `time=` and `event=`: one curve

`time` is the variable with the time. `event` states which value means that the event occurred.
All other subjects were alive when last seen. They are censored and marked on the curve:

```python
ts.plot.survival(lung, time="days", event={"died": 1})
```

### `by=`: one curve for each group

```python
ts.plot.survival(lung, time="days", event={"died": 1}, by="sex")
```

### `.add_comparison()`: hazard ratio and p-value

`reference` is the reference group. The hazard ratio compares the risk of the event at any time in the
other group with that in the reference group. The p-value comes from the log-rank test:

```python
sexes = ts.plot.survival(lung, time="days", event={"died": 1}, by="sex")
sexes.add_comparison("hazard ratio (ci)", "p-value", reference="Men")
```

A hazard ratio below 1 means fewer events than in the reference group. With more than two groups, each one
is compared with the reference on its own: a Cox model and a log-rank test with the subjects of these two
groups. The p-values are not adjusted for the number of comparisons:

```python
status = ts.plot.survival(lung, time="days", event={"died": 1}, by="ecog")
status.add_comparison("hazard ratio (ci)", "p-value", reference="0")
```

`levels` can combine groups. This compares all other groups together with the reference:

```python
ts.plot.survival(
    lung,
    time="days",
    event={"died": 1},
    by="ecog",
    levels={"ecog": {"0": 0, "1 or more": [1, 2, 3]}},
).add_comparison("hazard ratio (ci)", "p-value", reference="0")
```

Without `reference`, one log-rank test compares all groups at once. Its p-value stands below the groups:

```python
status.add_comparison("p-value")
```

### `strata=`: a comparison within strata

`strata` names a variable, or a list of variables, for example the factors that a trial was randomized by. The groups
are then compared only within each value of this variable. Here, women are compared with men who have the same ECOG
score. The notes say that the Cox model and the log-rank test are stratified, and the curves do not change:

```python
ts.plot.survival(
    lung, time="days", event={"died": 1}, by="sex"
).add_comparison("hazard ratio (ci)", "p-value", reference="Men", strata="ecog")
```

### `times=`: survival at fixed times

The percent of subjects who are alive after 6, 12 and 24 months, with its 95% interval:

```python
ts.plot.survival(
    lung,
    time="days",
    event={"died": 1},
    by="sex",
    time_unit="days",
    display_unit="months",
    times=[6, 12, 24],
).y_axis(label="Alive (%)")
```

[`.add_stats()`](#add_stats-which-results-are-printed) chooses among the times and writes other labels.

### `time_unit=` and `display_unit=`: another unit of time

`time_unit` is the unit in the data, and `display_unit` the one in the figure:

```python
ts.plot.survival(
    lung, time="days", event={"died": 1}, by="sex", time_unit="days", display_unit="months"
)
```

The time in weeks:

```python
ts.plot.survival(
    lung, time="days", event={"died": 1}, by="sex", time_unit="days", display_unit="weeks"
)
```

### With `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment. `where` selects the rows of
`adtte`:

```python
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"ITTFL": "Y"},
    levels={"TRT01P": ["Chemotherapy", "New drug"]},
)
death = {"time": "AVAL", "time_unit": "months", "event": {"CNSR": 0}}
overall = efficacy.plot.survival(adtte, where={"PARAMCD": "OS"}, **death)
compared = overall.add_comparison("hazard ratio (ci)", "p-value", reference="Chemotherapy")
compared
```

### The same numbers as a table

Figure and table calculate the same way. With the same time, event and comparison, the medians, the hazard ratio and
the p-value are equal:

```python
(
    efficacy.table(
        adtte, where={"PARAMCD": "OS"}, labels={"AVAL": "Overall survival"}
    )
    .add_survival(**death)
    .add_comparison("hazard ratio (ci)", "p-value", reference="Chemotherapy")
)
```

### `.axis_table()`: the numbers below

`"at risk"` is the number of subjects just before this time, so a subject with an event at time 10 is still
counted at 10. `"events"` and `"censored"` are the numbers up to and including this time. The rows
therefore do not always add up to the size of the group. Here, two of five subjects have the time 10, one
of them with the event:

```python
five = pd.DataFrame({"time": [5, 10, 10, 20, 30], "died": [1, 1, 0, 1, 0]})
ts.plot.survival(five, time="time", event={"died": 1}).axis_table(
    "at risk", "events", "censored", at=[0, 10, 20, 30]
)
```

`"at risk (events)"` puts both numbers in one row for each group, so the table stays small. The events in
brackets are all events up to and including this time, and the label says so:

```python
curves = overall.x_axis(ticks="every 6")
curves.axis_table("at risk (events)")
```

`"at risk (censored)"` does the same with the censored subjects. In journals, a bracket can also mean the events
between two times, so keep the word "cumulative" if you write your own label:

```python
curves.axis_table({"at risk (events)": "No. at risk (cumulative deaths)"})
```

By default, only the number at risk stands below the curve, as most journals ask for.

### `.add_stats()`: which results are printed

Without a comparison, the figure prints the number of events and the median, the time at which
half of the subjects have had the event. A curve that stays above 50% has no median. Possible names are
`"events"`, `"median"`, `"hazard ratio"` and `"p-value"`, in the order that you want. A time of `times=[12, 24]` is
called `"at 12"` or `"at 24"`. What `.add_comparison()` added stays in any case, so the p-value is printed here
too:

```python
compared.add_stats("median", "hazard ratio")
```

A dictionary writes your own label:

```python
ts.plot.survival(
    lung, time="days", event={"died": 1}, by="sex", time_unit="days", times=365
).add_stats("events", {"at 365": "Alive after 1 year, % (95% CI)"})
```

In a corner of the plot, with the legend below it:

```python
compared.add_stats("hazard ratio", "p-value", loc="upper right")
```

`.add_stats(visible=False)` prints none of them. `plot.results` always has all, not rounded.

### `.censored()` and `.medians()`: the marks on the curves

```python
curves.censored(marker="open circle", markersize=4).replace_text({"Censored": "Lost to follow-up"})
```

Without a setting, each mark is a plus. Its meaning is explained in the lower left corner of the plot, or in the
legend if a curve or a line lies there.

Without the marks and without the lines to the medians:

```python
curves.censored(visible=False).medians(visible=False)
```

A symbol for each group. A note then explains them, because there is no common key:

```python
curves.group("Chemotherapy", marker="circle").group("New drug", marker="triangle")
```

### `.bands()` and `.error_bars()`: the confidence intervals

A band for each curve. With more than two or three groups the bands overlap:

```python
curves.bands()
```

Vertical lines at a few times are easier to read then. The lines of the groups stand beside each other:

```python
curves.error_bars(times=[6, 12, 18, 24]).censored(visible=False)
```

### `confidence=`: the confidence level

The level applies to the bands and to the interval of the median:

```python
efficacy.plot.survival(
    adtte,
    time="AVAL",
    event={"CNSR": 0},
    where={"PARAMCD": "PFS"},
    confidence=0.90,
).bands()
```

### `method=`: the interval method

Three methods are available. They differ most in small groups. The default is `"log-log"`, as in
SAS:

```python
few = {"time": "days", "event": {"died": 1}, "where": {"ecog": 2}}
ts.plot.survival(lung, method="log-log", **few).bands()
```

`"log"` is the default of the R package survival:

```python
ts.plot.survival(lung, method="log", **few).bands()
```

`"plain"` is the interval without a transformation:

```python
ts.plot.survival(lung, method="plain", **few).bands()
```

### `curve=`: the probability of an event

The curve starts at 0% and rises:

```python
efficacy.plot.survival(adtte, where={"PARAMCD": "OS"}, curve="events", **death)
```

### Show only some curves

Hide a group. The estimates do not change, and the comparison with the reference group stays:

```python
compared_status = status.add_comparison("hazard ratio (ci)", reference="0")
compared_status.group("1", visible=False).group("3", visible=False)
```

### `empty=`: count empty cells as no event

In this trial, `DCSREAS` is the reason why a subject stopped. It is empty for subjects who
completed the trial. `empty="no"` states that these subjects did not have the event:

```python
trial = pd.read_csv("data/adsl.csv")
reasons = [*trial["DCSREAS"].dropna().unique()]
ts.plot.survival(
    trial,
    time="TRTDURD",
    event={"DCSREAS": reasons},
    empty="no",
    by="TRT01A",
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    time_unit="days",
).y_axis(label="Still in treatment (%)")
```

### Errors

A number that requires a comparison:

```{.python .error}
overall.add_stats("median", "hazard ratio")
```

A percent at a certain time requires the time:

```{.python .error}
overall.add_stats("median", "at 12")
```

The variable of the groups cannot be a stratum as well:

```{.python .error}
overall.add_comparison("p-value", reference="Chemotherapy", strata="TRT01P")
```

A part that this figure does not have:

```{.python .error}
overall.boxes(color="gray")
```
