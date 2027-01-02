{{signature}}

## See also

| | |
|---|---|
| [`plot.means`](means.md) | Mean of each group over time or for categories |
| [`stat.emax`](../stat/models.md#emax) | The Emax model as numbers |
| [Change a figure](../figure.md) | Legend, axes, colors, texts and size: a method for each part |
| [Relationship between two variables](../../guide/figures/two-numbers.md) | User guide |

## Parts

{{parts}}

## Parameters

`data`
:   Data frame with one row for each subject. If a subject has several rows, select one with
    `where`, for example the row of one visit with `where={"AVISIT": "Week 24"}`.

`y`
:   Numeric variable, for example `"CHG"`, the change from baseline. The figure shows its mean at each
    dose. Leave it out if you use `event`.

`x`
:   Numeric variable with the dose, drawn to scale. Its values are numbers such as `0.5`, not texts such as
    `"0.5 mg"`. Placebo is 0. Required.

`event`
:   Condition that defines a response, for example `event={"AVALC": "Y"}`, a variable with yes or no, or
    `event={"CHG": "<=-4"}`, a decrease of at least 4. The figure then shows the percent with a
    response at each dose instead of a mean. The conditions are written as in `where`. Not available
    with `y` or `fit`.

`empty`
:   Meaning of an empty cell in the variable of `event`. `"no"`: no response, and the subject stays in
    the denominator. Default: unknown, and the subject is excluded.

    Use `"no"` for a variable that is filled only for some subjects, such as the reason for
    discontinuation. Otherwise the percentages are far too high.

`fit`
:   Dose-response model, fitted to the individual values. Default: none, with straight lines between
    the means.

    - `"emax"`: Emax model. Requires at least 3 different doses.
    - `"sigmoid emax"`: Emax model with a slope parameter, the Hill exponent. Requires at least 4
      different doses and more subjects.

    The figure also prints the ED50, the dose with half of the maximum effect. If the data do not
    determine the maximum, or if there are too few doses, no curve is drawn, and a note says why.

`apart`
:   Condition for subjects without a place on the dose axis, such as an active control, for example
    `apart={"drug": "Metformin"}`. They stand at the right, behind a line, and are not part of
    the fit. Their dose may be empty.

`by`
:   Variable with the groups, for example `by="SEX"`. Each group has its own line or curve. If each group
    received a single dose, as with treatment groups, all of them make one line.

`confidence`
:   Confidence level, between 0 and 1: `confidence=0.90` gives 90% intervals. It applies to the
    points, to the curve and to the ED50. Means use the t distribution, percentages the Wilson method.

## Examples

`teeth` has one row for each of 60 guinea pigs. They received one of three doses of vitamin C,
as orange juice or as ascorbic acid.

```python
import pandas as pd
import tabsummary as ts

teeth = pd.read_csv("data/teeth.csv")
names = {
    "dose": "Dose (mg/day)",
    "length": "Length of the tooth cells",
    "given_as": "Given as",
}
```

### `y=` and `x=`: the mean at each dose

The bars are 95% confidence intervals of the means. The numbers below the axis count the subjects at each
dose. `y` is the second parameter, so its name can be left out, as in the next examples.

```python
growth = ts.plot.dose_response(teeth, y="length", x="dose", labels=names)
growth
```

### `by=`: one line for each group

```python
both = ts.plot.dose_response(teeth, "length", x="dose", by="given_as", labels=names)
both
```

### `event=` and `empty=`: a binary outcome

For percentages, leave out `y` and define the event. Here, it is a stop of the treatment
because of an adverse event in a public CDISC study. The dose must be numeric, with 0 for
placebo. `DCSREAS` is the reason for stopping and is empty for subjects who completed the study.
`empty="no"` states that they did not have the event, so they are part of the denominator.

```python
adsl = pd.read_csv("data/adsl.csv")
adsl["dose"] = adsl["TRT01A"].map(
    {"Placebo": 0, "Xanomeline Low Dose": 54, "Xanomeline High Dose": 81}
)
safety = ts.subject_data(adsl, id="USUBJID", where={"SAFFL": "Y"})
safety.plot.dose_response(
    x="dose",
    event={"DCSREAS": "Adverse event"},
    empty="no",
    labels={"dose": "Dose (mg)"},
).y_axis(label="Discontinued due to an adverse event (%)", limits=(0, None))
```

### `fit=`: an Emax curve

A curve requires more doses. These are 210 simulated subjects with diabetes. They received
placebo, one of five doses of a new drug, or the established drug metformin.

```python
import numpy as np

chance = np.random.default_rng(7)
dose = np.repeat([0, 1, 3, 10, 30, 100, 0], 30)
drug = np.repeat(["New drug", "Metformin"], [180, 30])
effect = np.where(drug == "Metformin", 1.0, 1.4 * dose / (dose + 8))
diabetes = pd.DataFrame({
    "drug": drug,
    "dose": dose,
    "change": (-0.1 - effect + chance.normal(0, 0.7, 210)).round(1),
})
units = {"dose": "Dose (mg)", "change": "Change in HbA1c (%)"}
```

The effect increases with the dose and approaches a maximum. The ED50 is the dose with half of the
maximum effect.

```python
hba1c = ts.plot.dose_response(
    diabetes,
    "change",
    x="dose",
    where={"drug": "New drug"},
    fit="emax",
    labels=units,
)
hba1c
```

The low doses are close together, so not each of them has room for its number. The note names those
without one. All numbers are in `plot.numbers`:

```python
hba1c.numbers
```

### `.x_axis(scale="log")`: spread out the low doses

Dose 0 cannot be shown on a log axis, so it is placed at the left end, as a note states. The curve starts at
the lowest dose above 0.

```python
hba1c.x_axis(scale="log")
```

### `apart=`: separate an active control

The subjects on metformin have no dose of the new drug. They are separated by a line and not
used for the curve.

```python
ts.plot.dose_response(
    diabetes, "change", x="dose", apart={"drug": "Metformin"}, fit="emax", labels=units
).x_axis(scale="log")
```

### `fit=`: a sigmoid Emax curve

This curve has an additional parameter for its steepness, the Hill exponent, so it can start flat and
rise later. It requires more doses and more subjects.

```python
steep = ts.plot.dose_response(
    diabetes,
    "change",
    x="dose",
    where={"drug": "New drug"},
    fit="sigmoid emax",
    labels=units,
).x_axis(scale="log")
steep
```

### `.add_stats()`: the estimates of the model

Possible names are `"e0"`, the effect at dose 0, `"emax"`, the maximum effect, `"ed50"` and, for a sigmoid
curve, `"hill"`:

```python
steep.add_stats("emax", "ed50", "hill")
```

Look at the intervals first. A lower limit of the ED50 below 0, or a very wide interval, means that these
doses do not determine it. `.add_stats(visible=False)` prints none of them, and `plot.results` has all of them.

### `.add_points()`: show each subject

Without a data frame, the points come from the data of the figure. They stand beside the interval of their
group:

```python
both.add_points(y="length", alpha=0.4, markersize=3)
```

### `.lines()`, `.bands()` and `.axis_table()`: show or hide a part

The means joined by lines, a curve without its band, and no numbers below the axis:

```python
hba1c.lines(color="gray", linestyle="dotted").bands(visible=False).axis_table(
    visible=False
)
```

### `.group()`: the look of a group

```python
both.group("Orange juice", color="darkorange", marker="square").group(
    "Vitamin C", color="black", linestyle="dashed"
)
```

### `.add_refline()`: a relevant effect

```python
hba1c.add_refline(y=-0.5, label="Smallest relevant effect")
```

### `panels=`: one panel for each value

```python
ts.plot.dose_response(teeth, "length", x="dose", panels="given_as", labels=names)
```

### `confidence=`: the confidence level

```python
ts.plot.dose_response(
    teeth, "length", x="dose", by="given_as", confidence=0.8, labels=names
)
```

### Errors

The names of the groups are not doses. First create a numeric variable with the dose, as above:

```{.python .error}
ts.plot.dose_response(adsl, "AGE", x="TRT01A")
```

A curve requires numeric values and is not available for percentages:

```{.python .error}
safety.plot.dose_response(x="dose", event={"DCSREAS": "Adverse event"}, fit="emax")
```

Without `fit`, there is no ED50 to print:

```{.python .error}
growth.add_stats("ed50")
```
