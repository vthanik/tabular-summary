# Set the decimal places

`.precision()` sets the number of decimal places. Most tables do not need it, because the package follows the usual
rules for clinical tables and the decimal places of your data.

| Term | Meaning |
|---|---|
| Decimal places | The digits after the decimal point. 75.2 has one |
| Significant figures | The digits of a number from the first one that is not zero. 1230, 12.3 and 0.0123 are all written with three |

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")

safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)", "SEX": "Sex"},
)
table = safety.table().add_summary("AGE", "WEIGHTBL", stats="mean (sd)").add_count("SEX")
table
```

Age is recorded without decimal places, so its mean has one and its SD has two.

## Change one statistic

Name the statistic. All others keep their format:

```python
table.precision(sd="data+1", percent=".0%")
```

If the name of a statistic has a space, write `_`: `geometric_mean=".3g"`.

A step that changes nothing stops with an error. This happens if no row shows the statistic, or if its decimal places
stand in the cell already, as in `stats="{mean:.1f}"`:

```{.python .error}
table.precision(geometric_mean=".3g")
```

## Four types of format

| Type | Format | Typical use |
|---|---|---|
| Fixed | `".1f"` for one decimal place, `".1%"` to add a percent sign, `",.1f"` to separate the thousands | Percentages, p-values, ratios, costs: 1,234.5 |
| Relative to the data | `"data"`, `"data+1"`, `"data+2"` | Measurements. Each variable gets its own number of decimal places |
| Significant figures | `".3g"` | Drug concentrations: 1230, 12.3, 0.0123 |
| Table shell | `"xx.x"`, the same as `".1f"` | Formats copied from a table shell |

For 53 of 86 subjects, the cell looks like this:

| Format | Cell |
|---|---|
| Nothing, or `.precision(percent=".1f")` | 53 (61.6) |
| `.precision(percent=".1%")` | 53 (61.6%) |
| `.precision(percent=".0%")` | 53 (62%) |

A difference between two percentages gets the same number of decimal places as the percentages:

```python
(
    safety.table()
    .add_count("SEX")
    .add_comparison("difference", reference="Placebo", groups=["Xanomeline High Dose"])
    .precision(percent=".0%")
)
```

## Change one row

`rows` names the row by its label, without the statistic behind it:

```python
table.precision(".2f", rows="Weight (kg)")
```

If the table has row groups, name the variable and the value of the row group:

```python
week_8 = safety.table(
    adlb,
    row_groups="PARAM",
    where={"AVISIT": "Week 8", "PARAMCD": ["ALT", "K"]},
    labels={"AVAL": "Value"},
).add_summary("AVAL", stats="mean (sd)")
week_8.precision("data+1", rows={"PARAM": "Potassium (mmol/L)"})
```

## Change all measurements

A format without a name is for every statistic of your measurements. Counts, percentages and p-values keep theirs:

```python
week_8.precision(".3g")
```

`".3g"` differs from the format `.3g` in Python. It always prints three significant figures and never an exponent:

| Value | Here | Python |
|---|---|---|
| 1234.56 | 1230 | 1.23e+03 |
| 2.5 | 2.50 | 2.5 |
| 0.9996 | 1.00 | 1 |
| 1.005 | 1.01 | 1 |

## Default decimal places

The minimum and the maximum are printed as they stand in the data, up to three decimal places.
The mean has one decimal place more than the data, and the SD two more. There is one limit: values
that were converted to another unit can have many decimal places, such as 2.2954 for calcium. The mean
is then shown with as many decimal places as three significant figures need, and at least one. **A
format that you set yourself is never shortened.** `.precision(mean="data+1")` prints all of them.

Each value is rounded once, from full precision, and a half is rounded away from zero, as in SAS. For 1 of 16
subjects (6.25%), Python prints 6.2, while SAS and this package print 6.3.

| Case | Shown as |
|---|---|
| A percentage close to 0 or 100 | `1 (<0.1)` and `2499 (>99.9)`, never 0.0 or 100.0 |
| A very small p-value | `<0.001`, never 0.000 |
| A ratio above 999.99, such as an odds ratio | `>999.99`, as in SAS. Means and other numbers are never cut |
| Negative zero | `0.0`, never `-0.0` |

## All statistics, with formula and default format

The examples use the baseline weight of the 86 subjects on placebo, in kilograms, recorded with one
decimal place.

{{words}}

`x` is a value, `n` the number of values, `ln` the natural logarithm and `t` the quantile of the t
distribution with n - 1 degrees of freedom. `SAS rule 5` is the empirical distribution function with averaging, the
default definition of percentiles in SAS (`PCTLDEF=5`) and `type = 2` in R. R has a different default, so
its quartiles can differ in small groups.

**The logarithm of zero and of negative values is not defined.** The geometric statistics are then shown
as `NE`, and a footnote gives the number of these values. The package never excludes them silently. To
exclude them, select the positive values with `where`, for example `where={"AVAL": ">0"}`.

### Counts, percentages and comparisons

{{other_words}}

`difference` sets the decimal places of all differences, `ratio` those of all ratios and `p` those of p-values, for
example `.precision(ratio=".3f")`. `ci` sets only the limits of the confidence intervals.

A p-value needs one decimal place more than your significance level. The three places of the default fit a level
of 0.05. For 0.025 write `.precision(p=".4f")`, and the smallest value is then printed as `<0.0001`. Figures have
the same step, so a figure and its table can agree: [`precision`](../reference/figure/the-whole-figure.md#precision).

## Common errors

The name of a variable in place of a statistic. Write `rows` instead, as above:

```{.python .error}
table.precision(AGE=".1f")
```

A number in place of a format. Write `".2f"`:

```{.python .error}
table.precision(mean=2)
```
