{{signature}}

Most tables do not need this step: by default the decimals follow [the usual rules for clinical
tables](../../guide/precision.md#default-decimal-places) and the decimals in your data.

| Format | Meaning | Example |
|---|---|---|
| `".1f"` | One decimal. `".0f"` means none, and up to 99 are possible | 61.6 |
| `",.1f"` | One decimal, and a comma between the thousands. `",.0f"` means no decimals | 1,234.5 |
| `".1%"` | One decimal and a percent sign. Only for percentages | 61.6% |
| `".3g"` | Three significant figures, from `".1g"` to `".9g"` | 1230, 12.3, 0.0123 |
| `"data"` | As many decimals as the data have. Only for statistics of measured values | 75 |
| `"data+1"`, `"data+2"` | One or two decimals more than the data have, up to `"data+9"` | 75.2, 75.21 |
| `"xx.x"` | One decimal, written as in a table shell. `"xx.x%"` adds the percent sign | 61.6 |

If several places name the decimals of one number, the most exact one wins, in any order of the steps:

1. decimals in `stats`, for example `stats="{mean:.1f}"`
2. a step with `rows`
3. a step with the name of the statistic, for example `precision(mean=".2f")`
4. a step with one format for all, for example `precision(".1f")`


## See also

| | |
|---|---|
| [`Table.add_summary`](add_summary.md) | Choose the statistics |
| [All statistics, with formula and default format](../../guide/precision.md#all-statistics-with-formula-and-default-format) | The default decimals of each statistic |
| [Set the decimal places](../../guide/precision.md) | User guide |

## Parameters

`format`
:   One format for all statistics that come from your numbers, such as means, SDs and medians, for example
    `precision(".1f")`. Counts, percentages, ratios and p-values do not change. Default: each statistic keeps its own.

`rows`
:   Only these rows, so that one laboratory test or one variable gets its own decimals. Default: all rows.

    - The printed label, for example `rows="Weight (kg)"`. The rows below a label belong to it.
    - A dictionary with a variable of your data and its value, for example `rows={"PARAM": "Potassium (mmol/L)"}`. The
      variable must be one that the table shows.

`statistics`
:   The format of single statistics, by name, for example `precision(mean=".2f", sd=".3f")`. The others keep theirs.

    - `mean`, `sd`, `se`, `median`, `q1`, `min` and all other statistics of the table. A name of two words has an
      underscore, for example `geometric_mean=".3g"`. `mean` also changes the
      interval of the mean and the difference of the means.
    - `percent`: percentages and their differences. If you set it, 100 percent also has the decimals, `86 (100.0)`.
      Otherwise it is `86 (100)`. A difference never has a percent sign.
    - `difference`: every difference, of means and of percentages. By default it has the decimals of the numbers that
      are compared.
    - `ratio`: every ratio. Default: two decimals.
    - `ci`: the limits of all intervals. It has precedence over the names above.
    - `p`: p-values. Default: three decimals, with `<0.001` for smaller values. With `".2f"` the smallest is `<0.01`,
      with `".4f"` it is `<0.0001`.

    A count has no decimals, so `n` raises an error. A statistic that the table does not show stops too, because the
    step would change nothing.

## Examples

The data come from a public CDISC study. `adsl` has one row for each subject, and `adlb` one row for each laboratory
result.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adlb = pd.read_csv("data/adlb.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)", "SEX": "Sex"},
)
```

### The default

Without this step, the mean of the weight has one decimal, its SD two, and a percentage one:

```python
table = (
    safety.table()
    .add_summary("WEIGHTBL", stats=["mean (sd)", "min, max"])
    .add_count("SEX")
)
table
```

### Single statistics, for example `mean=`

The mean and the SD get two decimals. All other numbers stay as they are:

```python
table.precision(mean=".2f", sd=".2f")
```

### `percent=`: percentages

Percentages without decimals:

```python
table.precision(percent=".0f")
```

With a percent sign:

```python
table.precision(percent=".1%")
```

### `format=`: all statistics of the numbers

The word `format` can be left out, because it is the first one. Counts and percentages do not change:

```python
table.precision(format=".2f")
```

Significant figures suit concentrations, and tables with both large and small numbers:

```python
adpp = pd.read_csv("data/adpp.csv")
on_drug = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"TRT01A": ["Xanomeline Low Dose", "Xanomeline High Dose"]},
)
(
    on_drug.table(
        adpp,
        where={"PARAMCD": ["AUCLST", "CMAX"]},
        row_groups="PARAM",
        labels={"PARAM": "Parameter", "AVAL": "Result"},
    )
    .add_summary("AVAL", stats=["mean (sd)", "median"])
    .precision(".3g")
)
```

### `"data"`: decimals from your data

ALT has no decimals in the data and potassium has one. `"data"` is applied to each test:

```python
labs = safety.table(
    adlb,
    where={"AVISIT": "Week 8", "PARAMCD": ["ALT", "K"]},
    row_groups="PARAM",
    labels={"PARAM": "Laboratory test", "AVAL": "Result"},
).add_summary("AVAL", stats=["mean (sd)", "min, max"])
labs.precision(mean="data", sd="data+1")
```

### `"xx.x"`: as in a table shell

The number of `x` behind the point is the number of decimals:

```python
table.precision(mean="xx.xx", sd="xx.xxx", percent="xx%")
```

### `rows=`: one row or one laboratory test

Write the label as it prints. Only the rows of the weight change:

```python
table.precision(".2f", rows="Weight (kg)")
```

With a dictionary, name a variable of the data and its value:

```python
labs.precision(".1f", rows={"PARAM": "Potassium (mmol/L)"})
```

### Comparisons and p-values

A difference, its interval and the p-value have names of their own:

```python
compared = table.add_comparison(
    "difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose"
)
compared.precision(difference=".2f", ci=".1f", p=".4f")
```

`ratio` is for risk ratios, odds ratios and hazard ratios:

```python
(
    safety.table()
    .add_count("SEX")
    .add_comparison(
        "risk ratio (ci)", reference="Placebo", groups="Xanomeline High Dose"
    )
    .precision(ratio=".3f")
)
```

### Decimals in the word of one cell

`stats` takes them too, for one place in the table:

```python
safety.table().add_summary("WEIGHTBL", stats="{mean:.1f} [{sd:.1f}]")
```

These decimals have precedence over `.precision()`. If a step could only change decimals that are fixed like this, it
stops with a message.

### Errors

The names are statistics. For one variable of your data, use `rows`:

```{.python .error}
table.precision(WEIGHTBL=".2f")
```

A format is a text, also for two decimals:

```{.python .error}
table.precision(mean=2)
```

A row that the table does not have:

```{.python .error}
table.precision(".1f", rows="Height (cm)")
```
