{{signature}}

## See also

| | |
|---|---|
| [`plot.dots`](dots.md) | Percents of the groups, with the difference between them |
| [`plot.bars`](bars.md) | Percent of subjects in each category, as bars |
| [`plot.scatter`](scatter.md) | Two numeric variables against each other |
| [`correlations`](../correlations.md) | The same correlations as a table |
| [Change a figure](../figure.md) | Colors, axes, texts and size: a method for each part |
| [Counts and distributions](../../guide/figures/counts.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame. Its rows depend on the type of heat map:

    - Means: one row for each measured value, for example `heatmap(adlb, "CHG", rows="PARAM")` for the
      mean change in each laboratory test.
    - Percentages: one row for each event or subject, for example `heatmap(adae, "AEBODSYS")` for the
      classes of adverse events. For events, all subjects are also needed, from
      [`ts.subject_data`](../subject_data.md) or `subject_data`.
    - Correlations: one row for each subject, one variable for each measurement.

`value`
:   What the cells show. It sets the type of heat map.

    - A numeric variable, together with `rows`: its mean in each cell.
    - A variable without `rows`: the percent of subjects with each of its values. Empty cells have the
      row [`Missing`](bars.md#missing-values).
    - A list of variables, for example `["AGE", "WEIGHT", "BMI"]`: their pairwise correlations.
      `.numbers` also contains the p-value and the 95% confidence interval of each correlation.

`rows`
:   Variable that defines the rows of a heat map of means: `rows="PARAM"`. The order comes from the
    data or from `levels`.

`columns`
:   Variable that defines the columns of a heat map of means: `columns="AVISIT"`. Default: the groups
    in `by`. With `columns`, a cell contains all groups together. For one heat map for each group,
    add `panels`.

`stat`
:   Statistic of a heat map of means, `"mean"` (default) or `"median"`. Requires `rows`.

`correlation`
:   Correlation coefficient.

    - `"pearson"`: linear association. Sensitive to extreme values.
    - `"spearman"`: based on ranks, for monotonic associations and data with extreme values.
    - `"kendall"`: based on pairs, for small samples and many ties. Usually closer to 0 than the
      others.

`sort`
:   Order of the rows, by a rule.

    - `"frequency"`: most subjects first. The default.
    - `"events"`: most rows first. A subject can count several times.
    - `"alphabetical"`: from A to Z.
    - A list of these, for example `["frequency", "alphabetical"]`: the second rule decides where the first one
      finds no difference.

    This is for a heat map of percentages. For means, use `levels`.

`sort_by`
:   Order of the rows, by something that you name. Write it in place of `sort`, not beside it.

    - The name of a group, for example `"Placebo"`: the highest percent in this group first.
    - The name of a variable of your data: the smallest value first, and texts by the alphabet.
    - A list of these, for example `["Placebo", "AEDECOD"]`: first by the group, and equal rows by their name.

`ascending`
:   Direction of `sort` or `sort_by`, as in pandas. Without it, each rule has the direction described above.

    - `True`: smallest number first, or A to Z.
    - `False`: largest number first, or Z to A.
    - A list with one value for each name, if `sort_by` is a list: `sort_by=["Placebo", "Xanomeline High Dose"],
      ascending=[False, True]`.

    For percentages only.

`at_least`
:   Shows only rows that reach this frequency in at least one group: a percent, `at_least="5%"`, or
    a number of subjects, `at_least=10`. For percentages only.

`top`
:   Shows only the most frequent rows over all groups, for example `top=8` for eight of them. Those
    as frequent as the last one are shown too, and a note says so. For percentages only.

`per_page`
:   Number of rows in one picture, for example `per_page=15`. The other rows are in further pictures with the
    same columns and colors, and a report puts each picture on its own page. Default: up to 20 rows, divided
    evenly.

## Examples

`adsl`, `adae` and `adlb` come from a public CDISC study and contain the subjects, adverse
events and laboratory values. Only events that began after the first dose are used. `liver` has
one row for each subject of a trial in a liver disease.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
adae = adae[adae["TRTEMFL"] == "Y"]
adlb = pd.read_csv("data/adlb.csv")
liver = pd.read_csv("data/liver.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AEBODSYS": "System organ class", "AEDECOD": "Adverse event"},
)
```

### `value=`: the percent of subjects

One variable with events is enough. Each cell shows the percent of subjects in the group with the
event. `value` is the second parameter, so its name can be left out, as in the next examples.

```python
safety.plot.heatmap(adae, value="AEBODSYS", at_least="15%")
```

The number of subjects beside the percent:

```python
safety.plot.heatmap(adae, value="AEBODSYS", at_least="15%").data_labels("n (%)")
```

### `rows=`: the mean in each cell

The laboratory tests have different units, so the values are first converted to percent of the
baseline value. Blue is a decrease, and red an increase. The two colors meet at 0. The color bar explains them:

```python
adlb["PCHG"] = 100 * adlb["CHG"] / adlb["BASE"]
adlb = adlb.replace({"PARAM": r" \(.*"}, "", regex=True)
names = {"PCHG": "Change from baseline (%)", "PARAM": "Test", "AVISIT": "Visit"}
safety.plot.heatmap(
    adlb, "PCHG", rows="PARAM", where={"AVISIT": "Week 8"}, labels=names
)
```

### `columns=`: your own columns

By default, the groups are the columns, as above. Here, the visits are the columns:

```python
high = {"TRT01A": "Xanomeline High Dose", "AVISITN": ">1"}
ts.plot.heatmap(
    adlb.merge(adsl[["USUBJID", "TRT01A"]]),
    "PCHG",
    rows="PARAM",
    columns="AVISIT",
    where=high,
    labels=names,
)
```

With `columns`, the groups are no longer separate. `panels` shows a heat map for each one:

```python
ts.plot.heatmap(
    adlb.merge(adsl[["USUBJID", "TRT01A"]]),
    "PCHG",
    rows="PARAM",
    columns="AVISIT",
    panels="TRT01A",
    where={"AVISITN": ">1"},
    levels={"TRT01A": ["Placebo", "Xanomeline High Dose"]},
    labels={**names, "TRT01A": "Treatment"},
)
```

### `stat=`: the median

The default is `"mean"`. The median is less affected by single high values.

```python
safety.plot.heatmap(
    adlb,
    "PCHG",
    rows="PARAM",
    stat="median",
    where={"AVISIT": "Week 8"},
    labels=names,
)
```

### Correlations: which variables go together?

A list of variables shows their correlations. 1 is a perfect positive relation, -1 a perfect
negative one, and 0 no linear relation. Each cell uses all subjects with both values, so the
number of subjects can differ between the cells. The note gives the range.

```python
values = ["bilirubin", "albumin", "cholesterol", "copper", "platelets"]
ts.plot.heatmap(liver, values)
```

`.numbers` has one row for each pair, including `p_value` and the limits of the 95% confidence interval,
`conf_low` and `conf_high`, as calculated by `ts.stat.correlation`:

```python
ts.plot.heatmap(liver, values).numbers.query("row != column")
```

The names come from the variables. `labels` writes them out:

```python
ts.plot.heatmap(
    liver,
    values,
    labels={"bilirubin": "Bilirubin (mg/dL)", "albumin": "Albumin (g/dL)"},
)
```

### `correlation=`: the correlation method

The default is `"pearson"`, which measures a linear relation. `"spearman"` uses the ranks, so it
is less affected by extreme values:

```python
ts.plot.heatmap(liver, values, correlation="spearman")
```

`"kendall"` compares all pairs of subjects. Its values are usually closer to 0:

```python
ts.plot.heatmap(liver, values, correlation="kendall")
```

### `at_least=`: frequent rows only

A percent, as in the first figure, or a number of subjects that at least one group must reach:

```python
safety.plot.heatmap(adae, "AEDECOD", at_least=12)
```

### `top=`: the most frequent rows

The ten terms that the most subjects have, all groups together:

```python
safety.plot.heatmap(adae, "AEDECOD", top=10)
```

### `sort=` and `sort_by=`: sort the rows

The default is `"frequency"`, the number of subjects. `"alphabetical"` sorts by name:

```python
safety.plot.heatmap(adae, "AEDECOD", at_least=12, sort="alphabetical")
```

The name of a group sorts by this group:

```python
safety.plot.heatmap(adae, "AEDECOD", at_least=12, sort_by="Placebo")
```

### `ascending=`: turn the order around

`ascending=True` puts the smallest first:

```python
safety.plot.heatmap(adae, "AEDECOD", at_least=12, ascending=True)
```

### `per_page=`: several pictures

```python
safety.plot.heatmap(adae, "AEDECOD", at_least="10%", per_page=5)
```

### `panels=`: one panel for each value

In a heat map of percentages, the n above each column and the 100% are the group in this panel. With
`at_least`, a row that is frequent in one panel is shown in all of them. The cell is 0.0 if nobody
had the event, and empty if the group has no subjects in this panel.

```python
safety.plot.heatmap(adae, "AEBODSYS", at_least="25%", panels="SEX")
```

```python
ts.plot.heatmap(liver, ["bilirubin", "albumin", "copper"], panels="treatment")
```

### Set the range of the colors

By default, the largest number has the strongest color. With the same `limits` in
[`colorbar`](../figure/legend-and-texts.md#colorbar), the colors of two figures can be compared:

```python
change = safety.plot.heatmap(
    adlb, "PCHG", rows="PARAM", where={"AVISIT": "Week 8"}, labels=names
)
change.colorbar(limits=(-30, 30))
```

A value beyond the limits has the color of the end. Its printed number does not change, and a note says how many
cells this concerns.

The same distance from 0 is always equally strong on both sides. With `limits=(-10, 40)`, -10 is therefore as pale
as 10, and only 40 has the strongest color:

```python
change.colorbar(limits=(-10, 40))
```

### Your own colors

Two colors for numbers without negative values, three with them:

```python
change.colorbar(colors=["#5E3C99", "white", "#E66101"], label="Mean change (%)")
```

### Without the numbers

```python
change.data_labels(visible=False)
```

### Turn the names of the columns

```python
ts.plot.heatmap(liver, values).x_axis(rotation=45)
```

### Errors

`columns` alone is not enough. The figure also requires the rows:

```{.python .error}
safety.plot.heatmap(adlb, "PCHG", columns="AVISIT")
```

`sort` and `at_least` are for percentages:

```{.python .error}
safety.plot.heatmap(adlb, "PCHG", rows="PARAM", sort="alphabetical")
```

A list needs at least two variables:

```{.python .error}
ts.plot.heatmap(liver, ["bilirubin"])
```
