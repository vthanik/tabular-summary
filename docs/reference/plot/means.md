{{signature}}

## See also

| | |
|---|---|
| [`plot.boxplot`](boxplot.md) | Median, quartiles and outliers |
| [`plot.lines`](lines.md) | One line for each subject |
| [`plot.concentration`](concentration.md) | Mean drug concentration, on a linear and a log scale |
| [`Table.add_summary`](../table/add_summary.md) | The same statistics as a table |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Values over time](../../guide/figures/over-time.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each value. With visits, that is one row for each subject and visit. If it
    holds several tests, select one with `where`, or use `panels` for one plot each.

`y`
:   Numeric variable with the values, for example `"AVAL"`, or with the change from baseline, for example
    `"CHG"`. The change is not calculated for you.

`x`
:   Variable with the places on the x axis, for example `x="AVISIT"`. Any variable works, also an age group.
    Default: one mean for each group.

    - Numbers, dates and names with a time, such as `"Week 8"`: drawn to scale.
    - Other names, such as `"Visit 2"` or `"North"`: at equal distances.

    Use the planned visit, not the actual day: each point would then be the mean of very few subjects.
    [Order and distance of the visits](#order-and-distance-of-the-visits).

`lln`
:   Lower limit of normal: a variable of `data`, or a number for all values, for example `lln=3.5`. Each panel
    gets a dashed line at its own limit, and a note explains it. Values that are not shown do not count.
    If some of the values have no limit, a note says how many.

`uln`
:   Upper limit of normal, written as in `lln`, for example `uln="ANRHI"`.

    A panel can show only one lower and one upper limit. If its values have several, for example by sex, this
    is an error: a single line would be wrong for some of them.

`stats`
:   Estimate, and in parentheses what the error bar shows. A note below the figure says it too.

    - `"mean (ci)"`: mean and confidence interval. This is the default.
    - `"mean (se)"`, `"mean (sd)"`: one standard error or one standard deviation in each direction. Also
      `"mean (min, max)"` and `"mean (q1, q3)"`.
    - `"median (q1, q3)"`: median and quartiles. Also `"median (ci)"`, `"median (min, max)"`, or
      percentiles, `"median (p10, p90)"`.
    - `"geometric mean (ci)"`: for positive, skewed values such as liver enzymes. A group with a value of
      0 or below has no point at that visit, and a note says so. With `"geometric mean (geometric sd)"`,
      the bar is the mean divided and multiplied by the geometric SD.
    - `"mean"`, `"median"` or `"geometric mean"`: no error bar.

    The level of an interval stands in the word: `"mean (90% ci)"`. Without it, the level is 95%.

`reference`
:   Reference group, for example `reference="Placebo"`. The figure then shows how much each other group
    differs from it at each visit, always with a confidence interval. The measure depends on `stats`:

    - Mean: difference of the means, with an interval from Welch's t test.
    - Median: Hodges-Lehmann estimate of the difference.
    - Geometric mean: ratio of the geometric means.

    `True` uses the first group. A group of `total`, or one of `levels` that contains others, shares subjects with the
    reference. It is not drawn, and a note says so. Each visit is analyzed separately and without covariates. For
    differences adjusted for the baseline value, use a table with
    [`.add_comparison(covariates=)`](../table/add_comparison.md). A mixed model for all visits is
    [`.add_model("mmrm")`](../table/add_model.md).

`error_bars`
:   `"both"` is the default. `"upper"` draws only the upper half of the error bars.

`apart`
:   Visits that are not a point in time, such as the last value of each subject. They stand at the right,
    behind a dotted line, and no line leads to them.

    - One visit, for example `apart="End of treatment"`, or a list of visits.
    - A dictionary also gives a new name, for example `apart={"Last value": "End of treatment"}`. The new
      name comes first.

`confidence`
:   Confidence level of the comparison with `reference`, between 0 and 1, if `stats` names no interval, for
    example `stats="mean", confidence=0.90`. Default: 0.95.

## Examples

The data come from a public CDISC study, except the ECG data, which are simulated. Each has one row for each
subject, test and visit: `advs` the vital signs, `adlb` five laboratory tests, and `adeg` the QTcF interval
of the ECG. `AVAL` is the value, `CHG` the change from baseline, and `PARAM` the name of the test. `chicks`
holds the weights of 50 chicks on different diets.

```python
import pandas as pd
import tabsummary as ts

chicks = pd.read_csv("data/chicks.csv")
adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
adlb = pd.read_csv("data/adlb.csv")
adeg = pd.read_csv("data/adeg.csv")
```

### `y=`, `x=` and `by=`: the mean over time

`y` is the variable with the values, `x` the variable with the times, and `by` the variable with the groups. With
`id`, it is checked that a subject has one value at each time:

```python
ts.plot.means(
    chicks,
    y="weight",
    x="day",
    by="diet",
    id="chick",
    where={"diet": ["Diet 1", "Diet 3"]},
    labels={"weight": "Weight (g)", "day": "Day"},
)
```

The vertical bars are 95% confidence intervals of the means. The numbers below are the numbers of chicks.

### Visits, with `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment. `where` selects one test:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AVISIT": "Visit"},
)
pressure = {
    "where": {"PARAMCD": "SYSBP"},
    "labels": {"AVAL": "Systolic blood pressure (mmHg)"},
}
safety.plot.means(advs, "AVAL", x="AVISIT", **pressure)
```

For the change from baseline, name the variable with the change. A line marks the zero:

```python
change = {
    "y": "CHG",
    "x": "AVISIT",
    "levels": {"AVISIT": ["Week 8", "Week 16", "Week 24"]},
    "labels": {"CHG": "Change in QTcF (ms)"},
}
safety.plot.means(adeg, **change)
```

### Categories instead of times

`x` can be any variable. Here: the albumin of 312 patients by the stage of their disease. The variable `stage`
holds numbers, so the means are joined. `.lines(visible=False)` leaves out the lines:

```python
liver = pd.read_csv("data/liver.csv")
albumin = {"albumin": "Albumin (g/dL)", "stage": "Stage"}
ts.plot.means(liver, "albumin", x="stage", by="treatment", labels=albumin).lines(
    visible=False
)
```

Names without an order are never joined:

```python
ts.plot.means(liver, "albumin", x="sex", by="treatment", labels=albumin)
```

Without `x`, each group has one mean:

```python
ts.plot.means(liver, "albumin", by="treatment", labels=albumin)
```

### `stats=`: choose estimate and error bar

`"mean (sd)"`: the standard deviation measures the variation between subjects.

```python
safety.plot.means(adeg, **change, stats="mean (sd)")
```

`"mean (se)"`: the standard error measures the precision of the mean.

```python
safety.plot.means(adeg, **change, stats="mean (se)")
```

`"median (q1, q3)"`: the bar holds the middle half of the subjects.

```python
safety.plot.means(adeg, **change, stats="median (q1, q3)")
```

`"mean"`: no bars.

```python
safety.plot.means(adeg, **change, stats="mean")
```

`"geometric mean (ci)"` suits skewed positive values such as liver enzymes:

```python
enzyme = {"where": {"PARAMCD": "ALT"}, "labels": {"AVAL": "ALT (U/L)"}}
safety.plot.means(adlb, "AVAL", x="AVISIT", stats="geometric mean (ci)", **enzyme)
```

### `reference=`: the difference from a reference group

The figure shows the difference between each dose and placebo. If the bar includes 0, the difference at
this visit is not significant:

```python
versus = safety.plot.means(adeg, **change, reference="Placebo")
versus
```

`plot.results` has the p-values, not rounded:

```python
results = versus.results
results.loc[results["statistic"] == "p-value", ["x", "group", "value", "text"]]
```

`stats` determines the measure. For a geometric mean, it is a ratio, and 1 means no difference:

```python
safety.plot.means(
    adlb,
    "AVAL",
    x="AVISIT",
    stats="geometric mean (ci)",
    reference="Placebo",
    **enzyme,
)
```

`.axis_table("n", "p-value")` prints them below each visit:

```python
versus.axis_table("n", "p-value")
```

### `.add_comparison()`: p-values below each visit

The figure keeps the means of all groups. Each dose has a row with its p-values against placebo:

```python
plot = safety.plot.means(adeg, **change)
plot.add_comparison("p-value", reference="Placebo")
```

The test fits `stats`: Welch's t test for a mean, the same test of the logarithms for a geometric mean, and
the Wilcoxon rank-sum test for a median. For another one, write `tests`:

```python
plot.add_comparison("p-value", reference="Placebo", tests="wilcoxon")
```

The p-values are not adjusted for the number of tests, and a note says so. `reference` has its own
p-values, so it does not go together with this step.

P-values of your own, such as those of a model, come from a data frame with a row for each group and visit.
A group without a number gets no row:

```python
model = pd.DataFrame(
    {
        "TRT01A": ["Xanomeline Low Dose"] * 3 + ["Xanomeline High Dose"] * 3,
        "AVISIT": ["Week 8", "Week 16", "Week 24"] * 2,
        "p": ["0.412", "0.087", "0.033", "0.120", "0.009", "<0.001"],
    }
)
safety.plot.means(adeg, **change).add_table(model, text="p", label="p-value (model)")
```

### `panels=`: a plot for each test

Every test has its own scale:

```python
safety.plot.means(adlb, "AVAL", x="AVISIT", panels="PARAM", labels={"AVAL": "Value"})
```

`levels` selects some of the tests, sets their order and gives them shorter names. With
`.y_axis(shared=True)`, they have one scale:

```python
safety.plot.means(
    advs,
    "CHG",
    x="AVISIT",
    levels={
        "AVISIT": ["Week 8", "Week 16", "Week 24"],
        "PARAMCD": {"Systolic (mmHg)": "SYSBP", "Pulse (beats/min)": "PULSE"},
    },
    panels="PARAMCD",
    labels={"CHG": "Change from baseline"},
).y_axis(shared=True)
```

### `lln=` and `uln=`: the limits of normal

Each test gets the upper limit that stands in its rows:

```python
limits = {"where": {"PARAMCD": ["BILI", "CA", "K"]}, "panels": "PARAM"}
safety.plot.means(adlb, "AVAL", x="AVISIT", uln="ANRHI", labels={"AVAL": "Value"}, **limits)
```

Numbers are limits too, if there is one test:

```python
potassium = {"where": {"PARAMCD": "K"}, "labels": {"AVAL": "Potassium (mmol/L)"}}
safety.plot.means(adlb, "AVAL", x="AVISIT", lln=3.5, uln=5.4, **potassium)
```

The laboratory has four limits for ALT, by age and sex. One line for all would be wrong, so this is an error. `where`
chooses subjects with the same limit, and `panels` or `pages` can separate them:

```{.python .error}
safety.plot.means(adlb, "AVAL", x="AVISIT", where={"PARAMCD": "ALT"}, uln="ANRHI")
```

### Order and distance of the visits

The order comes from `levels`. Without `levels`, it is the order stored in the variable, then the order of a
numeric variable with the same name and an N, such as `AVISITN` for `AVISIT`, then the alphabet, with
Week 2 before Week 10 ([details](../../guide/order.md)).

A name has a time if it contains a number and a unit. The figure reads the places from the names:

| Visits, in this order | Places |
|---|---|
| `Baseline`, `Week 8`, `Week 24` | 0, 8, 24 |
| `Predose`, `0.5 h`, `1 h`, `4 h` | 0, 0.5, 1, 4 |
| `Day 1`, `Day 8`, `Day 15` | 1, 8, 15 |
| `Baseline`, `Day 15`, `Week 4`, `Month 3` | 0, 15, 28, 91.3. Several units: the smallest one counts, here days |
| `Screening`, `Baseline`, `Week 4`, `Week 12` | -4, 0, 4, 12. A first or last visit without a time stands one step before or after the others, and a note says so |
| `Baseline`, `Week 4`, `Unscheduled`, `Week 8` | At equal distances, because a visit in the middle has no time |
| `Week 8`, `Week 4`, `Baseline` | At equal distances, because the times do not go up |
| `Visit 1`, `Visit 2`, `Visit 9` | At equal distances, because there is no unit |

If some visits are too close to each other, for example day 1 and day 2 before week 52, all visits stand at
equal distances, and a note says so. `scale="equal"` asks for it:

```python
three = {"levels": {"AVISIT": ["Baseline", "Week 8", "Week 24"]}}
safety.plot.means(advs, "AVAL", x="AVISIT", **pressure, **three).x_axis(scale="equal")
```

`scale="linear"` keeps the true distances, also for close visits. A place between two visits is a number.
Here, 12 is week 12:

```python
safety.plot.means(advs, "AVAL", x="AVISIT", **pressure).add_refline(
    x=12, label="Interim analysis"
)
```

### `apart=`: a visit that is no point in time

This example adds rows with the name `End of treatment`: the last value of each subject at any visit.

```python
last = adeg[adeg["AVISIT"] != "Baseline"].sort_values("AVISITN")
last = last.groupby("USUBJID", as_index=False).last()
with_end = pd.concat([adeg, last.assign(AVISIT="End of treatment")])
visits = ["Week 8", "Week 16", "Week 24", "End of treatment"]
at_end = {**change, "levels": {"AVISIT": visits}}
safety.plot.means(with_end, **at_end, apart="End of treatment")
```

A dictionary gives it another name:

```python
safety.plot.means(with_end, **at_end, apart={"Last value": "End of treatment"})
```

### `.lines(missing=)`: a visit without values

If a group has no values at a visit, its line has a gap, and a note names the visit. Here, the values of the
low dose at week 16 are removed:

```python
weeks = {"AVISIT": ["Baseline", "Week 8", "Week 16", "Week 24"]}
low = adsl.loc[adsl["TRT01A"] == "Xanomeline Low Dose", "USUBJID"]
lost = advs[~(advs["USUBJID"].isin(low) & (advs["AVISIT"] == "Week 16"))]
gap = safety.plot.means(lost, "AVAL", x="AVISIT", levels=weeks, **pressure)
gap
```

`missing="join"` draws the line across it:

```python
gap.lines(missing="join")
```

### `error_bars=`: only the upper half of the error bars

```python
safety.plot.means(adeg, **change, stats="mean (sd)", error_bars="upper")
```

### `.bands()`: a shaded area instead of the error bars

With many visits, an area is calmer than error bars. It ends where the error bars would end:

```python
ts.plot.means(
    chicks,
    "weight",
    x="day",
    by="diet",
    id="chick",
    where={"diet": ["Diet 1", "Diet 3"]},
    labels={"weight": "Weight (g)", "day": "Day"},
).bands()
```

`.bands().error_bars()` shows both. A visit that no line joins to another one, such as one in `apart`, keeps
its error bar. The area has a gap where the line has one.

### `.axis_table()`: the numbers below

By default, the number of subjects is shown. Every statistic of the tables can stand there:

```python
safety.plot.means(adeg, **change).axis_table("n", "mean (sd)")
```

`.axis_table(visible=False)` leaves the numbers out.

### `.group()`: color, line and symbol of a group

```python
(
    safety.plot.means(adeg, **change)
    .group("Placebo", color="gray", linestyle="dotted")
    .group("Xanomeline Low Dose", color="#86AEDD", linestyle="dashed")
    .group("Xanomeline High Dose", color="#1D4E9E", marker="square")
)
```

### `.add_points()`: the value of each subject

Use this for few subjects. In `teeth`, 60 guinea pigs received one of three doses of vitamin C. The open
circles are the animals:

```python
teeth = pd.read_csv("data/teeth.csv")
ts.plot.means(
    teeth,
    "length",
    x="dose",
    by="given_as",
    id="animal",
    labels={"dose": "Dose (mg a day)", "length": "Length of the tooth cells"},
).add_points(teeth, y="length", by="given_as", marker="open circle", alpha=0.5)
```

### `total=`: a line for all subjects

`adqs` holds a cognitive score, the ADAS-Cog, at each visit:

```python
adqs = pd.read_csv("data/adqs.csv")
safety.plot.means(
    adqs,
    "AVAL",
    x="AVISIT",
    total="All patients",
    labels={"AVAL": "ADAS-Cog (11)"},
)
```

### `levels=`: combine groups

A group of `levels` that contains others has its own line, beside theirs:

```python
safety.plot.means(
    adqs,
    "AVAL",
    x="AVISIT",
    levels={
        "TRT01A": {
            "Placebo": "Placebo",
            "Xanomeline Low Dose": "Xanomeline Low Dose",
            "Xanomeline High Dose": "Xanomeline High Dose",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
    labels={"AVAL": "ADAS-Cog (11)"},
)
```

### `confidence=`: the confidence level

The level of the error bars stands in `stats`:

```python
safety.plot.means(adeg, **change, stats="mean (90% ci)")
```

`confidence` is for a comparison whose `stats` names no interval:

```python
safety.plot.means(adeg, **change, stats="median", reference=True, confidence=0.9)
```

### `.x_axis()` and `.y_axis()`: ticks and limits

```python
growth = ts.plot.means(chicks, "weight", x="day", id="chick")
growth.x_axis(label="Day of life", ticks="every 7").y_axis(
    label="Weight (g)", limits=(0, 250)
).add_refline(y=200, label="Goal")
```

### Errors

Without `panels` or `where`, each subject has three values at a visit: systolic, diastolic and pulse. The
message shows the ways out:

```{.python .error}
safety.plot.means(advs, "CHG", x="AVISIT")
```

An area needs an interval, and `stats="mean"` has none:

```{.python .error}
safety.plot.means(adeg, **change, stats="mean").bands()
```

A statistic that this figure does not support:

```{.python .error}
safety.plot.means(adeg, **change, stats="median (sd)")
```

A group that does not exist:

```{.python .error}
safety.plot.means(adeg, **change, reference="Placebos")
```

P-values without a group to compare with:

```{.python .error}
safety.plot.means(adeg, **change).axis_table("n", "p-value")
```
