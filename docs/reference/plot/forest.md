{{signature}}

## See also

| | |
|---|---|
| [`.add_comparison()`](../table/add_comparison.md) | Compare the groups of a table: differences and ratios |
| [`.add_model()`](../table/add_model.md) | Regression models, with odds ratios, hazard ratios or adjusted means |
| [`ts.table(subgroups=)`](../table.md) | Repeat a table for each sex, stage or age class |
| [`plot.survival`](survival.md) | The curves behind a hazard ratio |
| [Change a figure](../figure.md) | Columns of text, axes, colors and size: a method for each part |
| [Size of an effect](../../guide/figures/effects.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   The estimates, in one of two forms:

    - A data frame with one row for each estimate. Name its variables in `label`, `estimate`, `conf_low`
      and `conf_high`.
    - A table of this package with an estimate and its interval, from
      [`.add_comparison("hazard ratio (ci)", reference="Placebo")`](../table/add_comparison.md) or from
      [`.add_model(...)`](../table/add_model.md). The table knows its rows and columns, so only `measure`,
      `line` and `favors` go with it.

`label`
:   Variable with the names of the rows, such as `Women`. Default: the variable `label`, `level` or
    `group`. If a name occurs twice, `row_groups` or `panels` must tell the rows apart.

`estimate`
:   Variable with the estimate, such as the hazard ratio, as a number and not as text. An empty cell
    is printed as `NE` (not estimable). Default: the variable `estimate`.

`conf_low`
:   Variable with the lower confidence limit. Default: the variable `conf_low`.

`conf_high`
:   Variable with the upper confidence limit. Default: the variable `conf_high`. An estimate outside its
    limits raises an error that names the row.

`row_groups`
:   Variable that groups the rows, for example `row_groups="part"`. It contains the name of the row group of
    each row, such as `Sex` for the rows `Women` and `Men`. Each new value is a bold name with its rows
    indented below. Sort the data by this variable first. A row with an empty cell has no row group, for
    example the row with all subjects.

`by`
:   Variable that says which result a row of your data is, if each row of the figure has several, for example
    `by="model"` with `Crude` and `Adjusted`. The results stand below each other in the row. Each has its own
    color, symbol and numbers, and a legend names them. The name of the row, and a text that is the same for all
    results, are printed once. If a row has no such result, its line stays empty and a note names it.

`per_page`
:   Number of rows in one picture, with the labels, for example `per_page=30`. The other rows are in the next
    pictures, with the same axis. A label whose rows go on there comes again. Default: all in one picture.

`overall`
:   Name of the row with the overall estimate, for example `overall="All patients"`, or a list of
    names. It gets a diamond and a bold name; other rows get squares. A table with `subgroups=`
    has its diamond already. With `by`, only the name is bold, because the symbols show the results.

`columns`
:   Further variables of your data, as columns between the names and the plot. They are printed as they are.

    - A dictionary with the variable and its label, for example `{"patients": "Patients"}`.
    - One variable, for example `"patients"`, or a list of variables. The text above it is the
      label of the variable, or its name.

    [`.text_columns()`](../figure/legend-and-texts.md#text_columns) puts a column at the right of the
    plot, renames it or leaves it out.

`p_value`
:   Variable with the p-values, printed at the right of the estimates. Numbers are rounded as in the
    tables: `0.0262` is printed as `0.026`, and `0.0004` as `<0.001`. Texts are printed as they are.

`weight`
:   Variable that sets the size of the squares, such as the number of subjects or events:
    `weight="patients"`. A larger number gives a larger square, and a note says so. Default: squares of
    equal size. A table with `subgroups=` uses the number of subjects.

`levels`
:   Order and names of the results of `by`, for example `{"model": ["Crude", "Adjusted"]}`, or with your own names
    `{"model": {"Not adjusted": "Crude", "Adjusted": "Adjusted"}}`. Default: from A to Z, and numbers in their order.
    The rows of the figure stand as in your data.

`measure`
:   Name of the estimate: `measure="Hazard ratio"`. It labels the axis and the printed numbers.
    Default: the measure of the table, or `Estimate`. If a table has several, such as a difference and a
    risk ratio, the name chooses one of them. The name also sets the axis: with `difference`
    in it, the reference line is at 0. Any other name gives a log axis with the line at 1, so a
    change or a slope also needs `line=0`. The level of your limits can stand here too:
    `measure="Hazard ratio (90% ci)"`.

`line`
:   Position of the reference line for no effect: 1 for a ratio, 0 for a difference. Default: 0 if
    `measure` contains `difference`, otherwise 1. With 1, the axis is logarithmic.

`favors`
:   Two texts below the axis, for the left and the right of the line, for example
    `favors=("New drug better", "Chemotherapy better")`. The arrows are added. Check the direction: a
    hazard ratio of death below 1 speaks for the new drug, a ratio of responses below 1 against it.

`confidence`
:   Confidence level of your limits, for the label only, if `measure` does not name it: `confidence=0.90`
    prints `90% CI`.
    Nothing is calculated. For a table of this package, write the level in the table:
    `.add_comparison("hazard ratio (90% ci)", reference="Placebo")`.

## Examples

A forest plot shows results that you have already. `numbers` contains hazard ratios of death in a
cancer trial, one row for each group of patients:

```python
import pandas as pd
import tabsummary as ts

numbers = pd.DataFrame({
    "part": ["", "Sex", "Sex", "Stage", "Stage"],
    "who": ["All patients", "Women", "Men", "III", "IV"],
    "patients": [160, 84, 76, 60, 100],
    "ratio": [0.42, 0.42, 0.41, 0.42, 0.38],
    "from": [0.25, 0.20, 0.20, 0.14, 0.21],
    "to": [0.70, 0.90, 0.84, 1.23, 0.69],
    "p": [0.0007, 0.026, 0.015, 0.113, 0.002],
})
```

### `label=`, `estimate=`, `conf_low=` and `conf_high=`: the variables

Name the variables with the row name, the estimate and its limits. Each square is an estimate, and the
line its confidence interval. An interval that includes 1 is compatible with no difference:

```python
ts.plot.forest(numbers, label="who", estimate="ratio", conf_low="from", conf_high="to")
```

If your variables are called `label`, `estimate`, `conf_low` and `conf_high`, the figure finds them:

```python
found = pd.DataFrame({
    "label": ["Age (per 10 years)", "Smoker", "Diabetes"],
    "estimate": [1.31, 1.84, 1.12],
    "conf_low": [1.10, 1.22, 0.71],
    "conf_high": [1.56, 2.77, 1.77],
})
ts.plot.forest(found, measure="Odds ratio")
```

The next examples use the same variables, so they stand in a dictionary once.

### `row_groups=`: the rows below a name

`part` has the row group of each row. The row with an empty cell has none:

```python
columns = {"label": "who", "estimate": "ratio", "conf_low": "from", "conf_high": "to"}
ts.plot.forest(numbers, **columns, row_groups="part")
```

### `overall=`: the overall estimate

It gets a diamond and a bold name:

```python
ts.plot.forest(numbers, **columns, row_groups="part", overall="All patients")
```

### `measure=`: what the estimate is

The name stands at the axis and above the printed numbers:

```python
columns = {**columns, "row_groups": "part", "overall": "All patients"}
ts.plot.forest(numbers, **columns, measure="Hazard ratio")
```

It also chooses the axis:

| Name in `measure` | Axis | Line of no effect |
|---|---|---|
| Contains `difference` | Linear | 0 |
| Contains `ratio` | Log | 1 |
| Any other name, or none | Log | 1 |

For a change, a slope or a mean, set [`line=0`](#line-the-line-of-no-effect). The axis is then linear.

### `favors=`: what each side of the line means

The first text is for the left side, the second for the right:

```python
columns = {**columns, "measure": "Hazard ratio"}
ts.plot.forest(numbers, **columns, favors=("New drug better", "Chemotherapy better"))
```

### `columns=`: more columns

The key is the variable of your data, and the value its label in the figure:

```python
ts.plot.forest(numbers, **columns, columns={"patients": "Patients"})
```

### `p_value=`: the p-values

They stand at the right of the estimates, rounded as in the tables:

```python
plot = ts.plot.forest(numbers, **columns, columns={"patients": "Patients"}, p_value="p")
plot
```

### `.text_columns()`: move, rename and leave out columns

The names are `"estimate"`, `"p-value"` and the variables of your data. This puts all three at the right, in
the order given, with other labels:

```python
plot.text_columns(
    {"patients": "No. of patients", "estimate": "HR (95% CI)", "p-value": "p"},
    loc="right",
)
```

Only the estimates, without the other two columns:

```python
plot.text_columns("estimate")
```

[`.text_columns`](../figure/legend-and-texts.md#text_columns) explains all its settings.

### `weight=`: the size of the squares

A row with more patients gets a larger square:

```python
ts.plot.forest(numbers, **columns, weight="patients")
```

### `.precision()`: decimals of the estimates

One decimal instead of two:

```python
ts.plot.forest(numbers, **columns).precision(estimate=".1f")
```

### `line=`: the line of no effect

The line is at 1 for a ratio and at 0 for a difference. The figure recognizes the usual measures. For
any other name, set the position:

```python
pressure = pd.DataFrame({
    "visit": ["Week 8", "Week 16", "Week 24"],
    "change": [-3.9, -3.3, -5.4],
    "from": [-8.8, -10.0, -12.3],
    "to": [1.0, 3.4, 1.5],
})
visits = {"label": "visit", "estimate": "change", "conf_low": "from", "conf_high": "to"}
ts.plot.forest(
    pressure,
    **visits,
    measure="Blood pressure against placebo (mmHg)",
    line=0).precision(estimate=".1f")
```

### `confidence=`: the confidence level

`confidence` changes only the label, not your numbers. Two formulations of a drug are considered
equivalent if the whole 90% interval lies between 0.80 and 1.25. `.add_shading()` shows this range:

```python
equal = pd.DataFrame({
    "value": ["Cmax", "AUC to the last value", "AUC to infinity"],
    "ratio": [0.96, 1.02, 1.03],
    "from": [0.87, 0.95, 0.96],
    "to": [1.06, 1.10, 1.11],
})
ts.plot.forest(
    equal,
    label="value",
    estimate="ratio",
    conf_low="from",
    conf_high="to",
    measure="Ratio of geometric means",
    confidence=0.90,
).x_axis(limits=(0.7, 1.4), ticks=[0.8, 1, 1.25]).add_shading(x=(0.8, 1.25))
```

### `panels=`: two results side by side

```python
both = pd.DataFrame({
    "result": ["Overall survival"] * 3 + ["Time without tumor growth"] * 3,
    "who": ["All patients", "Women", "Men"] * 2,
    "ratio": [0.42, 0.42, 0.41, 0.48, 0.46, 0.52],
    "from": [0.25, 0.20, 0.20, 0.33, 0.28, 0.30],
    "to": [0.70, 0.90, 0.84, 0.69, 0.77, 0.88],
})
ratios = {"label": "who", "estimate": "ratio", "conf_low": "from", "conf_high": "to"}
ts.plot.forest(both, **ratios, measure="Hazard ratio", panels="result")
```

### `by=`: several results in one row

`models` has two odds ratios for each risk factor: one of the factor alone, and one adjusted for the others. They
stand below each other, so they are easy to compare:

```python
models = pd.DataFrame({
    "factor": ["Age (per 10 years)", "Smoker", "Diabetes"] * 2,
    "patients": [512, 148, 67] * 2,
    "model": ["Alone"] * 3 + ["Adjusted"] * 3,
    "odds": [1.42, 2.10, 1.38, 1.31, 1.84, 1.12],
    "from": [1.21, 1.43, 0.90, 1.10, 1.22, 0.71],
    "to": [1.67, 3.08, 2.12, 1.56, 2.77, 1.77],
})
words = {"label": "factor", "estimate": "odds", "conf_low": "from", "conf_high": "to"}
ts.plot.forest(models, **words, by="model", measure="Odds ratio")
```

### `levels=`: the order and the names of the results

By default, the results stand from A to Z, so `Adjusted` comes first. `levels` sets the order:

```python
compared = ts.plot.forest(
    models,
    **words,
    by="model",
    levels={"model": ["Alone", "Adjusted"]},
    columns={"patients": "Patients"},
    measure="Odds ratio",
)
compared
```

A dictionary also sets names, for example `{"model": {"Not adjusted": "Alone", "Adjusted": "Adjusted"}}`.

`.group()` changes one of the results, and `.legend()` the legend:

```python
compared.group("Alone", color="gray", marker="open circle").legend("right", title="Model")
```

### Two models in one figure

Results of two models come into one figure the same way. Each model is a table. `.numbers` of its forest plot has the
estimates and limits, and a further variable says which model they are from:

```python
births = pd.read_csv("data/births.csv")
factors = {"age": "Age (years)", "smokes": "Smokes", "race": "Race"}
data = ts.table(births, id="mother", labels=factors)
first = data.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes"],
    reference={"smokes": "no"},
)
second = data.add_model(
    "logistic",
    event={"low_weight": "yes"},
    predictors=["age", "smokes", "race"],
    reference={"smokes": "no", "race": "White"},
)
both_models = pd.concat([
    ts.plot.forest(first).numbers.assign(model="Without race"),
    ts.plot.forest(second).numbers.assign(model="With race"),
])
ts.plot.forest(
    both_models,
    row_groups="row_group",
    by="model",
    levels={"model": ["Without race", "With race"]},
    measure="Odds ratio",
)
```

Race is only in the second model, so the other line of these rows is empty and the note names them.

### From a table with subgroups

`ts.plot.forest(table)` draws the estimates of a table, so table and figure show the same numbers.
`adsl` and `adtte` come from a simulated cancer trial with two treatments:

```python
adsl = pd.read_csv("data/cancer_adsl.csv")
adtte = pd.read_csv("data/cancer_adtte.csv")
efficacy = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01P",
    where={"ITTFL": "Y"},
    levels={"TRT01P": ["Chemotherapy", "New drug"]},
    labels={"SEX": "Sex", "STAGE": "Stage", "ECOG": "ECOG score"},
)
survival = {"time": "AVAL", "time_unit": "months", "event": {"CNSR": 0}}
groups = (
    efficacy.table(adtte, where={"PARAMCD": "OS"}, subgroups=["SEX", "STAGE"])
    .add_survival(**survival)
    .add_comparison("hazard ratio (ci)", reference="Chemotherapy")
)
ts.plot.forest(groups, favors=("New drug better", "Chemotherapy better"))
```

The left columns show the first row of the table for each subgroup, here the number of deaths.

### `per_page=`: many rows on several pages

A page holds about 30 rows. Here, the short table above is divided after 3 rows, to show what happens. The label
of a group that goes on comes again:

```python
ts.plot.forest(groups, per_page=3, favors=("New drug better", "Chemotherapy better"))
```

### p-values and the test for interaction

The p-value for interaction tests whether the effect differs between the groups of one variable.
`"interaction p-value"` in [`.add_comparison()`](../table/add_comparison.md) calculates it, and the figure
prints it beside the name of the variable:

```python
tested = (
    efficacy.table(adtte, where={"PARAMCD": "OS"}, subgroups=["SEX", "STAGE"])
    .add_survival(**survival)
    .add_comparison("hazard ratio (ci)", "interaction p-value", reference="Chemotherapy")
)
ts.plot.forest(tested)
```

### From a model

`second` is the table of the logistic model above. The figure shows its odds ratios, with the number of births and
events of each row:

```python
ts.plot.forest(second)
```

### One panel for each comparison

Two doses are compared with placebo, so there are two panels. The effects are differences, so the line is at 0:

```python
trial = ts.subject_data(
    pd.read_csv("data/adsl.csv"),
    id="USUBJID",
    by="TRT01P",
    where={"EFFFL": "Y"},
    levels={"TRT01P": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)
memory = (
    trial.table(
        pd.read_csv("data/adqs.csv"),
        row_groups="AVISIT",
        levels={"AVISIT": ["Week 8", "Week 16", "Week 24"]},
        labels={"CHG": "Change in cognitive score", "AVISIT": "Visit"},
    )
    .add_summary("CHG", stats="mean (sd)")
    .add_comparison("difference (ci)", reference="Placebo")
)
ts.plot.forest(memory)
```

### `.x_axis()`: cut long intervals

A small group has a wide interval that takes the space of the others. Limit the axis. An arrow then shows
that an interval goes on, and the printed numbers stay complete:

```python
every = (
    efficacy.table(adtte, where={"PARAMCD": "OS"}, subgroups=["SEX", "STAGE", "ECOG"])
    .add_survival(**survival)
    .add_comparison("hazard ratio (ci)", reference="Chemotherapy")
)
ts.plot.forest(every).x_axis(limits=(0.2, 1.5), ticks=[0.25, 0.5, 1])
```

### Missing and infinite numbers

A small group often has no estimate or no upper limit:

```python
few = pd.DataFrame({
    "who": ["All patients", "Women", "Men", "Other"],
    "ratio": [0.60, 0.50, 0.80, None],
    "from": [0.40, 0.20, None, None],
    "to": [0.90, float("inf"), None, None],
})
ts.plot.forest(few, **ratios, measure="Hazard ratio")
```

| Number | Plot | Text |
|---|---|---|
| Both limits are empty | Square without a line | `0.80 (NE, NE)` |
| Upper limit is infinite | Line with an arrow at the end of the axis | `0.50 (0.20, ∞)` |
| Estimate is empty | Nothing | `NE` |
| Estimate is outside the axis | Only the part of the interval inside the axis | The estimate, and a note |

### Highlight a row

Use the name of the row. `.group()` changes its square and interval, `.add_shading()` puts a color
behind them:

```python
plain = ts.plot.forest(numbers, **columns).stripes(visible=False)
plain.group("Women", color="#c8553d").add_shading(y=("Women", "Women"))
```

If two rows have the same name, write the label first, for example `"Smoker, Yes"`.

`.group("Women", visible=False)` hides the square and the interval, but the row and its texts stay. To leave out the
whole row, take it out of the data:

```python
ts.plot.forest(numbers[numbers["who"] != "Women"], **columns)
```

### Symbols, stripes and grid

```python
plot.points(marker="circle", color="black").stripes(visible=False).grid(axis="x")
```

### Errors

The estimate must lie between its limits. Here, two variables are swapped:

```{.python .error}
ts.plot.forest(numbers, label="who", estimate="ratio", conf_low="to", conf_high="from")
```

Two results have the same name, and no variable tells them apart:

```{.python .error}
ts.plot.forest(models, **words)
```

A table without a comparison:

```{.python .error}
ts.plot.forest(efficacy.table().add_summary("AGE"))
```

A table has its texts already:

```{.python .error}
ts.plot.forest(groups, decimals=1)
```

The rows are names, so there is no `y` axis to change:

```{.python .error}
plot.y_axis(label="Group")
```
