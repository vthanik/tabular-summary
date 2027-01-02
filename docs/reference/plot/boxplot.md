{{signature}}

## See also

| | |
|---|---|
| [`plot.means`](means.md) | Mean of each group over time |
| [`plot.histogram`](histogram.md) | Distribution of a numeric variable |
| [`Table.add_summary`](../table/add_summary.md) | Statistics at each visit |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Counts and distributions](../../guide/figures/counts.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each value. Without visits, that is one row for each subject.

`y`
:   Numeric variable with the values, for example `"AGE"`. The box shows the quartiles and the median. A
    group with fewer than 5 values gets a symbol for each value instead of a box, and a note says so.
    A list, `["AGE", "WEIGHTBL"]`, draws a plot for each variable.

`x`
:   Variable with the places on the x axis, for example `x="AVISIT"`. Default: one box for each group.

    - Names, such as `"Week 8"`: at equal distances, in the order of the data or of `levels`.
    - Numbers and dates: drawn to scale. For equal distances, put the variable in `levels` too.

`lln`
:   Lower limit of normal: a variable of `data`, or a number for all values, for example `lln=3.5`. Each panel
    gets a dashed line at its own limit, and a note explains it. Values that are not shown do not count.
    If some of the values have no limit, a note says how many.

`uln`
:   Upper limit of normal, written as in `lln`, for example `uln="ANRHI"`.

    A panel can show only one lower and one upper limit. If its values have several, for example by sex, this
    is an error: a single line would be wrong for some of them.

`whiskers`
:   End of the whiskers.

    - `"1.5 iqr"`: the last value within 1.5 times the interquartile range from the box. This is the
      default. Values beyond are drawn as circles.
    - `"min, max"`: the smallest and the largest value.
    - `"p5, p95"`: the 5th and the 95th percentile, for large groups with many values beyond.

`label_points`
:   Subjects to name in the plot. Requires `id`.

    - `"outliers"`: every value beyond the whiskers.
    - A list of ids, for example `label_points=["01-705-1310"]`: their values beyond the whiskers, at each visit. A
      value within the whiskers has no symbol, so it has a name only with [`.points()`](#points-every-value),
      and a note says so.

    A name stands beside its point, or farther away with a line to it. A note counts the names that do not
    fit. [`.data_labels()`](../figure/legend-and-texts.md#data_labels) changes their look.

`notches`
:   If `True`, draws a notch around the median. If the notches of two boxes do not overlap, the
    medians probably differ. This is a visual guide, not a test. In small groups, the notch ends at
    the end of the box.

`horizontal`
:   Direction of the boxes. `False`: upright. This is the default. `True`: the values go from left to
    right, and the groups or visits stand at the y axis, the first one on top. `y` and `x` name the same
    variables as before. `.x_axis()` is then the axis with the values, and `.y_axis()` the one with the
    names.

## Examples

`liver` contains 312 patients of a trial, one row for each. `adsl`, `adlb` and `advs` come from a public
CDISC study: one row for each subject, and one row for each subject, test and visit. The ECG data
in `adeg` are simulated.

```python
import pandas as pd
import tabsummary as ts

liver = pd.read_csv("data/liver.csv")
adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
advs = pd.read_csv("data/advs.csv")
adeg = pd.read_csv("data/adeg.csv")
```

### `y=` and `by=`: one box for each group

`y` is the variable with the values. `by` is the variable with the groups. Here: the albumin of the patients,
one box for each stage of the disease.

```python
ts.plot.boxplot(liver, y="albumin", by="stage")
```

The box holds the middle half of the values, and the line in it is the median. The number of patients
stands below each box. `y` is the second parameter, so you can leave out its name:

```python
ts.plot.boxplot(
    liver,
    "albumin",
    by="stage",
    labels={"albumin": "Albumin (g/dL)", "stage": "Stage"},
)
```

### `y=`: a plot for each of several variables

Write the variables in a list. Each plot has its own axis, and its label stands above it. A comparison is made
in each plot:

```python
names = {"albumin": "Albumin (g/dL)", "copper": "Urine copper (µg/day)", "platelets": "Platelets"}
ts.plot.boxplot(
    liver, y=["albumin", "copper", "platelets"], by="treatment", labels=names
).add_comparison("p-value", reference="Placebo")
```

If the tests stand below each other in one column, as in `ADLB`, write [`panels`](#panels-a-plot-for-each-value).

### `x=`: groups side by side

`x` is the variable with the places on the axis. At each place, the groups of `by` stand side by side. Here:
the stages on the axis, and the two treatments at each stage.

```python
ts.plot.boxplot(liver, "albumin", x="stage", by="treatment")
```

### Visits, with `ts.subject_data`

`ts.subject_data` contains the subjects and their treatment. `x` is then the variable with the visits, and
`where` selects one laboratory test:

```python
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "AVAL": "Value", "AVISIT": "Visit"},
)
safety.plot.boxplot(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "CA"},
    labels={"AVAL": "Calcium (mmol/L)"},
)
```

For a change from baseline, name the variable with the change. A line marks the zero:

```python
safety.plot.boxplot(
    adeg,
    "CHG",
    x="AVISIT",
    levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
    labels={"CHG": "Change in QTcF (ms)"},
)
```

### `.points()`: every value

The points lie beside each other, so that you can see equal values. The spread to the side has no
meaning.

```python
safety.plot.boxplot("AGE").points()
```

The size, the symbol and the color:

```python
safety.plot.boxplot("AGE").points(marker="open circle", markersize=4, color="gray")
```

### `.means()`: the mean of each group

```python
safety.plot.boxplot("AGE").means()
```

### `.add_comparison()`: p-values

`reference` is the reference group. Each other group has its p-value below the axis:

```python
ages = safety.plot.boxplot("AGE")
tested = ages.add_comparison("p-value", reference="Placebo")
tested
```

The default is the Wilcoxon rank-sum test, which compares the ranks, as a box plot does. `tests="t test"`
compares the means, without equal variances (Welch). The p-values are not adjusted for the number of tests.

`.add_bracket()` prints each p-value above its boxes instead. `.add_bracket("Placebo", "Xanomeline High Dose")` does so
for these two only:

```python
tested.add_bracket()
```

`"all pairs"` compares every two groups. With three or more groups there is no row below the axis, so use
brackets. `plot.results` has all p-values, not rounded:

```python
stages = ts.plot.boxplot(liver, "albumin", by="stage")
results = stages.add_comparison("p-value", reference="all pairs").results
results.loc[results["statistic"] == "p-value", ["versus", "group", "value", "text"]]
```

With groups side by side, the test is done at each place, and with `panels` in each panel:

```python
beside = ts.plot.boxplot(liver, "albumin", x="stage", by="treatment")
compared = beside.add_comparison("p-value", reference="Placebo", tests="t test")
compared.axis_table("n", "p-value")
```

For a bracket, `x` says at which place it stands:

```python
compared.add_bracket("Placebo", "Drug", x=3)
```

### `levels=`: order and names

List the groups in the order that you want. Values that you do not list are left out, and a note says so:

```python
ts.plot.boxplot(
    liver,
    "bilirubin",
    x="sex",
    by="treatment",
    levels={"treatment": ["Placebo", "Drug"], "sex": ["Women", "Men"]},
)
```

A variable of numbers is drawn to scale. In `levels`, its values become names at equal distances:

```python
chicks = pd.read_csv("data/chicks.csv")
ts.plot.boxplot(
    chicks,
    "weight",
    x="day",
    id="chick",
    levels={"day": {"At birth": 0, "Day 10": 10, "Day 21": 21}},
    labels={"weight": "Weight (g)"},
)
```

### `.group()`: the color of a group

```python
ts.plot.boxplot(liver, "albumin", x="stage", by="treatment").group(
    "Placebo", color="lightgray"
).group("Drug", color="#1D4E9E")
```

All boxes in one color:

```python
ts.plot.boxplot(liver, "albumin", by="stage").boxes(color="white")
```

### `.y_axis()`: a log axis, or a part of the axis

A few high values make the boxes small. On a log axis they are easier to read:

```python
alt = {"where": {"PARAMCD": "ALT"}, "labels": {"AVAL": "ALT (U/L)"}}
enzyme = safety.plot.boxplot(adlb, "AVAL", x="AVISIT", **alt)
enzyme.y_axis(scale="log")
```

`limits` shows a part of the axis. The boxes stay the same, because no value is removed. A note counts the
circles outside:

```python
enzyme.y_axis(limits=(0, 60))
```

### `horizontal=`: the values from left to right

Long names have more room at the y axis. The numbers stand in columns at the right. Here: the birth weight
of babies in a hospital, by the smoking and the race of the mother.

```python
births = pd.read_csv("data/births.csv")
ts.plot.boxplot(
    births,
    "birth_weight",
    x="race",
    by="smokes",
    horizontal=True,
    levels={"smokes": {"Does not smoke": "no", "Smokes": "yes"}},
    labels={"birth_weight": "Birth weight (g)", "race": "Mother"},
).axis_table("n", "median (q1, q3)")
```

`y=` and `x=` still name the variables with the values and the visits. The methods mean the axis that you
see: the values are now on the x axis, so a log axis is `.x_axis(scale="log")`, and a limit is
`.add_refline(x=...)`.

```python
lying = safety.plot.boxplot(adlb, "AVAL", x="AVISIT", horizontal=True, **alt)
lying.x_axis(scale="log").add_refline(x=30, label="Upper limit")
```

The brackets stand at the right of the boxes. With groups side by side, `y` says at which place:

```python
stages = ts.plot.boxplot(liver, "albumin", x="stage", by="treatment", horizontal=True)
stages.add_comparison("p-value", reference="Placebo").add_bracket("Placebo", "Drug", y=3)
```

### `whiskers=`: where the whiskers end

From the lowest to the highest value:

```python
safety.plot.boxplot(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "BILI"},
    labels={"AVAL": "Bilirubin (umol/L)"},
    whiskers="min, max",
)
```

From the 5th to the 95th percentile:

```python
safety.plot.boxplot(
    adlb,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "CREAT"},
    labels={"AVAL": "Creatinine (umol/L)"},
    whiskers="p5, p95",
)
```

### `.outliers()`: the values beyond the whiskers

Another symbol. The note names it:

```python
enzyme.outliers(marker="cross", markersize=5)
```

Without them. A note says how many are not shown:

```python
enzyme.outliers(visible=False)
```

### `label_points=`: name the values beyond the whiskers

`"outliers"` names all of them, here at one visit:

```python
safety.plot.boxplot(
    adlb,
    "AVAL",
    where={"PARAMCD": "ALT", "AVISIT": "Week 8"},
    labels={"AVAL": "ALT (U/L)"},
    label_points="outliers",
)
```

A list names some subjects at each visit:

```python
safety.plot.boxplot(
    adlb, "AVAL", x="AVISIT", label_points=["01-705-1310", "01-701-1239"], **alt
)
```

### `.axis_table()`: the numbers below

Every statistic of the tables can stand there, one row for each group:

```python
ts.plot.boxplot(liver, "albumin", x="stage", by="treatment").axis_table(
    "n", "median (q1, q3)"
)
```

For many statistics, `beside=True` puts each number right below its box:

```python
pressure = safety.plot.boxplot(
    advs,
    "AVAL",
    x="AVISIT",
    where={"PARAMCD": "SYSBP"},
    labels={"AVAL": "Systolic blood pressure (mmHg)"},
)
pressure.axis_table("n", "mean", "sd", "min", "median", "max", beside=True)
```

`.axis_table(visible=False)` leaves the numbers out.

### `panels=`: a plot for each value

```python
ts.plot.boxplot(liver, "albumin", x="stage", by="treatment", panels="sex")
```

Tests with different units get their own scales. Here: every vital sign at one visit.

```python
safety.plot.boxplot(advs, "AVAL", where={"AVISIT": "Week 24"}, panels="PARAM")
```

### `lln=` and `uln=`: the limits of normal

Each test gets the upper limit that stands in its rows:

```python
limits = {"where": {"PARAMCD": ["BILI", "CA", "K"]}, "panels": "PARAM"}
safety.plot.boxplot(adlb, "AVAL", x="AVISIT", uln="ANRHI", labels={"AVAL": "Value"}, **limits)
```

Numbers are limits too, if there is one test:

```python
potassium = {"where": {"PARAMCD": "K"}, "labels": {"AVAL": "Potassium (mmol/L)"}}
safety.plot.boxplot(adlb, "AVAL", x="AVISIT", lln=3.5, uln=5.4, **potassium)
```

The laboratory has four limits for ALT, by age and sex. One line for all would be wrong, so this is an error. `where`
chooses subjects with the same limit, and `panels` or `pages` can separate them:

```{.python .error}
safety.plot.boxplot(adlb, "AVAL", x="AVISIT", where={"PARAMCD": "ALT"}, uln="ANRHI")
```

### `total=`: a box for all subjects

```python
safety.plot.boxplot("AGE", total="All subjects")
```

A box for some of the groups together comes from `levels`:

```python
doses = {
    "Placebo": "Placebo",
    "Xanomeline Low Dose": "Xanomeline Low Dose",
    "Xanomeline High Dose": "Xanomeline High Dose",
    "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
}
safety.plot.boxplot("AGE", levels={"TRT01A": doses})
```

### `notches=`: notches around the median

```python
ts.plot.boxplot(liver, "albumin", by="stage", notches=True)
```

### `.add_points()`: mark some values

Give a data frame with the rows to mark. Here: the subjects with more than 60 U/L. The symbols stand at the
box of their group, so the data need the variable with the group.

```python
high = adlb[(adlb["PARAMCD"] == "ALT") & (adlb["AVAL"] > 60)]
high = high.merge(adsl.loc[adsl["SAFFL"] == "Y", ["USUBJID", "TRT01A"]])
enzyme.outliers(visible=False).add_points(
    high, y="AVAL", by="TRT01A", label="More than 60 U/L", marker="cross", color="red"
)
```

### The last value of each subject

Create rows for it, and put its name at the end of `levels`. Shade its place, because it is not a visit:

```python
later = adlb[adlb["AVISITN"] > 1].sort_values("AVISITN")
last = later.drop_duplicates(["USUBJID", "PARAMCD"], keep="last")
both = pd.concat([adlb, last.assign(AVISIT="Last value")])
visits = ["Baseline", "Week 8", "Week 16", "Week 24", "Last value"]
plot = safety.plot.boxplot(both, "AVAL", x="AVISIT", levels={"AVISIT": visits}, **alt)
plot.y_axis(scale="log").add_shading(x=("Last value", "Last value"))
```

### Errors

The data have several visits, so a subject has several values. Name the variable with the visits, or select
one visit:

```{.python .error}
safety.plot.boxplot(adlb, "AVAL", **alt)
```

A value that does not exist. The message lists the possible ones:

```{.python .error}
safety.plot.boxplot("AGE", whiskers="2 iqr")
```

P-values without a group to compare with:

```{.python .error}
safety.plot.boxplot("AGE").axis_table("n", "p-value")
```

Names need the variable with the ids:

```{.python .error}
ts.plot.boxplot(liver, "albumin", by="stage", label_points="outliers")
```

A bracket for two groups that were not compared:

```{.python .error}
tested.add_bracket("Xanomeline Low Dose", "Xanomeline High Dose")
```

In a horizontal figure the visits stand at the y axis, so a line at a value needs `x`:

```{.python .error}
lying.add_refline(y=30)
```
