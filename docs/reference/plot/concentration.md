{{signature}}

## See also

| | |
|---|---|
| [`plot.means`](means.md) | Mean of each group over time, for any other value |
| [`plot.lines`](lines.md) | One line for each subject |
| [`plot.dose_response`](dose_response.md) | Mean or percent at each dose, with a fitted curve |
| [`Table.add_summary`](../table/add_summary.md) | Table of statistics at each time |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Values over time](../../guide/figures/over-time.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject and time. If it holds several analytes, select one with
    `where`.

`y`
:   Numeric variable with the concentration, for example `"AVAL"`. A text such as `<BLQ` cannot stand
    there. Leave the cell empty, and name the text in `below_lloq_where`.

`x`
:   Variable with the planned time after the dose, for example 0.5, 1 and 2 hours. Do not use the actual
    time of the sample: it differs between the subjects, so there would be no means.

`stats`
:   Estimate, and in parentheses what the error bar shows. A note below the figure says it too.

    - `"mean (sd)"`: mean, and one standard deviation in each direction. This is the default.
    - `"mean (se)"`, `"mean (ci)"`: one standard error, or the confidence interval. Its level can stand in
      the word: `"mean (90% ci)"`.
    - `"geometric mean (ci)"`: the usual summary of a concentration. All values of a group at a time must
      be above 0. If not, there is no point at this time, and a note says so. See `below_lloq`.
    - `"median (q1, q3)"`: median and quartiles.
    - `"mean"`, `"median"` or `"geometric mean"`: no error bar.

`lloq`
:   Lower limit of quantification, in the unit of the data, for example `lloq=0.5`. What a lower value
    counts is set in `below_lloq`. A value equal to the limit is not below it. A log axis shows a line at the
    limit. Default: all values are used as they are.

`below_lloq`
:   What a value below the limit of quantification counts. There is no default, because the choice
    changes the means. A note gives the number of these values.

    - `"zero"`: 0. A geometric mean is then not possible.
    - `"half"`: half of the limit. Requires `lloq`.
    - `"limit"`: the limit. Requires `lloq`.
    - `"exclude"`: nothing. The mean is then too high if many values are below the limit.

`below_lloq_where`
:   Rows with a value below the limit, if a text in the data says so, for example
    `below_lloq_where={"AVALC": "<BLQ"}`. Requires `below_lloq`. You can use it together with `lloq`.

`error_bars`
:   `"both"` is the default. `"upper"` draws only the upper half of the error bars.

## Examples

In `twodoses`, 24 subjects took a tablet or a capsule twice, 24 hours apart. The data are simulated.
`adpc` comes from a public CDISC study: the concentration from 0 to 16 hours after the dose. The values of
the high dose are [partly simulated](../../data.md).

```python
import pandas as pd
import tabsummary as ts

twodoses = pd.read_csv("data/twodoses.csv")
adsl = pd.read_csv("data/adsl.csv")
adpc = pd.read_csv("data/adpc.csv")
```

### `y=`, `x=` and `by=`: the mean over time

`y` is the variable with the concentration, `x` the variable with the planned time, and `by` the variable with
the groups. With `id`, it is checked that a subject has one value at each time:

```python
names = {"HOUR": "Hours after the first dose", "LEVEL": "Drug (ng/mL)"}
ts.plot.concentration(
    twodoses,
    y="LEVEL",
    x="HOUR",
    by="FORM",
    id="SUBJECT",
    where={"HOUR": "<=12"},
    labels=names,
)
```

The error bars are one standard deviation long in each direction. The axis starts at 0. A bar that would
go below it has an arrow. The next examples use the same parameters, so they stand in a dictionary once:

```python
tablets = {"y": "LEVEL", "x": "HOUR", "by": "FORM", "id": "SUBJECT", "labels": names}
first_day = {"where": {"HOUR": "<=12"}}
```

### `.y_axis(scale="log")`: a log axis

A straight decline on a log axis means that the same share of the drug leaves the blood every hour. Before
the dose, the mean is 0. That has no place on a log axis, so an arrow at the edge stands for it:

```python
ts.plot.concentration(twodoses, **tablets, **first_day).y_axis(scale="log")
```

### `lloq=` and `below_lloq=`: values below the limit of quantification

`lloq` is the lower limit of quantification, and `below_lloq` says what lower values count. A subject
of `adpc` belongs to one of two doses, which [`ts.subject_data`](../subject_data.md) knows. To show the
effect, the limit is set to 0.2 here. At hour 16, all subjects on the low dose are below it.

`"half"` uses half of the limit, here 0.1. The log axis shows a line at the limit:

```python
patients = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"HOUR": "Hours after the dose", "AVAL": "Concentration (ug/mL)"},
)
half = patients.plot.concentration(
    adpc, "AVAL", x="HOUR", where={"HOUR": "<=16"}, lloq=0.2, below_lloq="half"
).y_axis(scale="log")
half
```

`"zero"` uses 0. The mean of the low dose at hour 16 is then 0:

```python
low = {"y": "AVAL", "x": "HOUR", "where": {"HOUR": "<=16"}, "lloq": 0.2}
patients.plot.concentration(adpc, **low, below_lloq="zero").y_axis(scale="log")
```

`"limit"` uses the limit itself:

```python
patients.plot.concentration(adpc, **low, below_lloq="limit").y_axis(scale="log")
```

`"exclude"` uses only the values that were measured. The low dose has none at hour 16, so its line ends
before:

```python
patients.plot.concentration(adpc, **low, below_lloq="exclude").y_axis(scale="log")
```

`.replace_text()` changes the word at the line:

```python
half.replace_text({"Limit": "LLOQ"})
```

### `below_lloq_where=`: values marked with a text

Often, the data hold a text instead of a number. Say which rows these are:

```python
no_zero = adpc.assign(AVAL=adpc["AVAL"].where(adpc["AVALC"] != "<BLQ"))
patients.plot.concentration(
    no_zero,
    "AVAL",
    x="HOUR",
    lloq=0.01,
    below_lloq="half",
    below_lloq_where={"AVALC": "<BLQ"},
)
```

### `stats=`: choose estimate and error bar

`"geometric mean (ci)"`: the usual average of concentrations, with its 95% confidence interval. Single high
values change it less. Before the first dose, all values are 0, so these rows are left out:

```python
after = {"where": {"HOUR": ">0, <=12"}}
ts.plot.concentration(twodoses, **tablets, **after, stats="geometric mean (ci)")
```

`"mean (se)"`: the standard error measures the precision of the mean.

```python
ts.plot.concentration(twodoses, **tablets, **after, stats="mean (se)")
```

`"median (q1, q3)"`: the bar holds the middle half of the subjects.

```python
ts.plot.concentration(twodoses, **tablets, **after, stats="median (q1, q3)")
```

`"mean"`: no bars.

```python
ts.plot.concentration(twodoses, **tablets, **after, stats="mean")
```

### `error_bars=`: only the upper half of the error bars

```python
ts.plot.concentration(twodoses, **tablets, **first_day, error_bars="upper")
```

### `.bands()`: a shaded area instead of the error bars

`.bands().error_bars()` shows both:

```python
ts.plot.concentration(twodoses, **tablets, **first_day).bands()
```

On a log axis, an area with a lower limit of 0 or below goes down to the edge of the plot, and a note says so.

### `stats=`: the confidence level

Write it before `ci`:

```python
ts.plot.concentration(twodoses, **tablets, **after, stats="geometric mean (90% ci)")
```

### `panels=`: a plot for each group

```python
ts.plot.concentration(twodoses, **tablets, panels="FORM").legend(visible=False)
```

### `.x_axis()` and `.add_refline()`: the hours and the doses

`"every 6"` puts a mark every 6 hours. A line shows when the drug was taken:

```python
(
    ts.plot.concentration(twodoses, **tablets)
    .x_axis(ticks="every 6")
    .add_refline(x=0, label="Dose 1")
    .add_refline(x=24, label="Dose 2")
)
```

The numbers of subjects stand below the marks. More about axes: [`.x_axis()`](../figure/axes-and-grid.md).

### `.error_bars(visible=False)`: groups exactly at their time

The groups stand slightly beside each other, so that their error bars can be seen. Without the bars, each
point stands exactly at its time:

```python
ts.plot.concentration(twodoses, **tablets, **first_day).error_bars(visible=False)
```

### `.axis_table()`: the numbers below

```python
(
    ts.plot.concentration(twodoses, **tablets, **first_day)
    .x_axis(ticks=[0, 4, 8, 12])
    .axis_table("n", "mean (sd)")
)
```

### Errors

`below_lloq` has no default, because the choice changes the result:

```{.python .error}
patients.plot.concentration(adpc, **low)
```

The variable must hold numbers. Leave the cell of a text empty, and use `below_lloq_where`:

```{.python .error}
patients.plot.concentration(adpc, "AVALC", x="HOUR")
```

An area needs an interval, and `stats="mean"` has none:

```{.python .error}
ts.plot.concentration(twodoses, **tablets, **after, stats="mean").bands()
```
