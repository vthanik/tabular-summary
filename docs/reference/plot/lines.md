{{signature}}

## See also

| | |
|---|---|
| [`plot.means`](means.md) | Mean of each group over time |
| [`plot.spider`](spider.md) | Change from baseline, one line for each subject |
| [`plot.profile`](profile.md) | Values, doses and events of one subject |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Values over time](../../guide/figures/over-time.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject and visit. Two values of a subject at the same visit raise an
    error. Select one with `where`, or use `panels` for one plot for each measurement.

`y`
:   Numeric variable to draw. A change from baseline is not calculated for you.

`x`
:   Variable with the visit, or with the conditions that you compare, such as before and after.

    - Numbers, dates and names with a time, such as `"Week 8"`: drawn to scale. The actual day of each
      subject is possible too, unless you use `stats`.
    - Other names, such as `"Visit 2"` or `"Before"`: at equal distances, in the order of `levels`.

    [Order and distance of the visits](means.md#order-and-distance-of-the-visits).

`lln`
:   Lower limit of normal: a variable of `data`, or a number for all values, for example `lln=3.5`. Each panel
    gets a dashed line at its own limit, and a note explains it. Values that are not shown do not count.
    If some of the values have no limit, a note says how many.

`uln`
:   Upper limit of normal, written as in `lln`, for example `uln="ANRHI"`.

    A panel can show only one lower and one upper limit. If its values have several, for example by sex, this
    is an error: a single line would be wrong for some of them.

`highlight`
:   Subjects to emphasize, with their ids as in the data, for example `highlight=[24, 35]`, or a single id.
    Their lines are thicker and have their name, all others are gray.

`stats`
:   Summary of each group, drawn as a thick line over the lines of the subjects. Default: none.

    - `"mean"`: mean at each visit.
    - `"median"`: median at each visit, not sensitive to extreme values.
    - `"geometric mean"`: for positive, skewed values. A group with a value of 0 or below has none at that
      visit, and a note says so.

    Each visit includes only the subjects with a value, so the line can change because subjects drop out.
    For error bars, use [`ts.plot.means`](means.md).

`apart`
:   Visits that are not a point in time, such as the highest value of each subject. They stand at the right,
    behind a dotted line, and no line leads to them. At least one visit must remain on the axis.

    - One visit, for example `apart="Highest"`, or a list of visits, for example `["Lowest", "Highest"]`.
    - A dictionary also gives a new name, for example `apart={"Highest": "Highest value"}`. The new name
      comes first.

## Examples

`chicks` holds the weights of 50 chicks on four diets, from day 0 to day 21. The other data come from a
public CDISC study: `adsl` has one row for each subject, and `adlb` holds the laboratory values at each
visit.

```python
import pandas as pd
import tabsummary as ts

chicks = pd.read_csv("data/chicks.csv")
adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
names = {"weight": "Weight (g)", "day": "Day", "diet": "Diet"}
```

### `y=`, `x=` and `id`: one line for each subject

`day` is a number, so the days are drawn to scale:

```python
ts.plot.lines(chicks, y="weight", x="day", id="chick", labels=names)
```

### `by=`: a color for each group

```python
two = {"diet": ["Diet 1", "Diet 3"]}
ts.plot.lines(
    chicks, "weight", x="day", id="chick", by="diet", where=two, labels=names
)
```

### `highlight=`: emphasize subjects

Give the ids. These lines are thick and have their name, and the others are gray:

```python
ts.plot.lines(
    chicks, "weight", x="day", id="chick", highlight=[24, 35], labels=names
)
```

With `by`, each highlighted line has the color of its group:

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    by="diet",
    where=two,
    highlight=[10, 35],
    labels=names,
)
```

### `stats=`: add the mean of each group

`"mean"` draws the mean at each visit:

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    by="diet",
    where=two,
    stats="mean",
    labels=names,
)
```

`"median"` is hardly affected by single extreme values:

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    where={"diet": "Diet 1"},
    stats="median",
    labels=names,
)
```

`"geometric mean"` suits skewed positive values, usually on a log axis:

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    where={"diet": "Diet 1"},
    stats="geometric mean",
    labels=names,
).y_axis(scale="log")
```

### `.means()` and `.medians()`: the look of the thick line

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    by="diet",
    where=two,
    stats="mean",
    labels=names,
).means(linewidth=3.5, linestyle="dashed")
```

With `stats="median"`, the method is `.medians()`:

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    by="diet",
    where=two,
    stats="median",
    labels=names,
).medians(linewidth=3.5, linestyle="dashed")
```

### `panels=`: a plot for each group

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    panels="diet",
    stats="mean",
    labels=names,
)
```

`panels` can also be the variable of the subjects, for one plot for each subject:

```python
ts.plot.lines(
    chicks,
    "weight",
    x="day",
    id="chick",
    where={"chick": [21, 24, 35]},
    panels="chick",
    labels=names,
)
```

### Before and after

Hours of sleep of ten people, without and with a drug. `x` has two names, and `levels` puts them in order:

```python
sleep = pd.DataFrame(
    {
        "person": [*range(1, 11)] * 2,
        "drug": ["Without"] * 10 + ["With"] * 10,
        "hours": [6.1, 5.2, 6.6, 7.0, 4.8, 5.9, 6.4, 5.5, 6.2, 5.0]
        + [6.8, 6.0, 6.5, 8.1, 6.2, 6.3, 7.7, 5.4, 7.2, 6.6],
    }
)
ts.plot.lines(
    sleep,
    "hours",
    x="drug",
    id="person",
    levels={"drug": ["Without", "With"]},
    labels={"hours": "Sleep (hours)", "drug": "Drug"},
).layout(width=3.5)
```

### Laboratory values, with `ts.subject_data`

The subjects and their groups are known from `subject_data`. Names such as `Week 8` hold a time, so the
visits are drawn to scale. `levels` sets their order. These are the subjects with a high ALT, a liver
enzyme:

```python
high = adlb[(adlb["PARAMCD"] == "ALT") & (adlb["AVAL"] > 50)]["USUBJID"]
few = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"USUBJID": list(high)},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AVISIT": "Visit", "AVAL": "ALT (U/L)"},
)
visits = ["Baseline", "Week 8", "Week 16", "Week 24"]
few.plot.lines(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "ALT"},
    levels={"AVISIT": visits},
)
```

Other tests of the same subjects, with a plot for each test and its own scale:

```python
few.plot.lines(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": ["BILI", "CREAT", "K"]},
    panels="PARAM",
    labels={"AVAL": "Value"},
)
```

### `lln=` and `uln=`: the limits of normal

Each test gets the upper limit that stands in its rows:

```python
limits = {"where": {"PARAMCD": ["BILI", "CA", "K"]}, "panels": "PARAM"}
few.plot.lines(adlb, "AVAL", x="AVISIT", uln="ANRHI", labels={"AVAL": "Value"}, **limits)
```

Numbers are limits too, if there is one test:

```python
potassium = {"where": {"PARAMCD": "K"}, "labels": {"AVAL": "Potassium (mmol/L)"}}
few.plot.lines(adlb, "AVAL", x="AVISIT", lln=3.5, uln=5.4, **potassium)
```

The laboratory has four limits for ALT, by age and sex. One line for all would be wrong, so this is an error. `where`
chooses subjects with the same limit, and `panels` or `pages` can separate them:

```{.python .error}
few.plot.lines(adlb, "AVAL", x="AVISIT", where={"PARAMCD": "ALT"}, uln="ANRHI")
```

### `apart=`: a visit that is no point in time

This example adds a visit with the name `Highest`: the highest value of each subject at any visit. It does
not follow week 24 in time, so it stands apart:

```python
alt = adlb[adlb["PARAMCD"] == "ALT"]
highest = alt.groupby("USUBJID", as_index=False)["AVAL"].max()
with_highest = pd.concat([alt, highest.assign(AVISIT="Highest")])
few.plot.lines(
    with_highest,
    "AVAL",
    x="AVISIT",
    levels={"AVISIT": [*visits, "Highest"]},
    apart="Highest",
)
```

A list sets several visits apart:

```python
lowest = alt.groupby("USUBJID", as_index=False)["AVAL"].min()
few.plot.lines(
    pd.concat([with_highest, lowest.assign(AVISIT="Lowest")]),
    "AVAL",
    x="AVISIT",
    levels={"AVISIT": [*visits, "Lowest", "Highest"]},
    apart=["Lowest", "Highest"],
)
```

### `.lines(missing=)`: a visit without a value

If a subject missed a visit, its line has a gap, and a note names the subject and the visit.
`missing="join"` leads the line over the gap:

```python
without = alt[~((alt["AVISIT"] == "Week 16") & (alt["AVAL"] > 30))]
few.plot.lines(without, "AVAL", x="AVISIT", levels={"AVISIT": visits})
```

```python
few.plot.lines(without, "AVAL", x="AVISIT", levels={"AVISIT": visits}).lines(
    missing="join"
)
```

### `.points()`: a symbol at each value

Up to 12 lines have symbols. With more lines, ask for them:

```python
ts.plot.lines(
    chicks, "weight", x="day", id="chick", by="diet", where=two, labels=names
).points(markersize=3)
```

### `.axis_table()`: the numbers below

`"n"` is the number of subjects with a value at each visit. More rows are possible, as in
[`means`](means.md#axis_table-the-numbers-below):

```python
few.plot.lines(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "ALT"},
    levels={"AVISIT": visits},
).axis_table("n", "median")
```

### `.group()`: color, line and symbol of a group

```python
few.plot.lines(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "BILI"},
    labels={"AVAL": "Bilirubin (umol/L)"},
).group("Placebo", color="gray", linestyle="dotted").group(
    "Xanomeline High Dose", color="#C8372D", marker="circle"
)
```

### `.x_axis()`, `.y_axis()` and `.add_refline()`

```python
(
    ts.plot.lines(
        chicks, "weight", x="day", id="chick", where={"diet": "Diet 4"}
    )
    .x_axis(label="Day of life", ticks="every 7")
    .y_axis(label="Weight (g)", limits=(0, 350), ticks="every 50")
    .add_refline(x=14, label="Two weeks")
    .add_refline(y=200, label="Goal")
)
```

All methods: [change a figure](../figure.md).

### Errors

The thick line has no error bars, so `stats` takes only the mean, the median or the geometric mean:

```{.python .error}
ts.plot.lines(chicks, "weight", x="day", id="chick", stats="mean (sd)")
```

An id that is not in your data. The message suggests the closest one:

```{.python .error}
ts.plot.lines(chicks, "weight", x="day", id="chick", highlight=[240])
```
