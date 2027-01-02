{{signature}}

Use it to check a table against another program, or to calculate further. It is a property, so write it without
brackets: `table.numbers`.

| Column | What it holds |
|---|---|
| `page` | The page, for example `Sex: F`. Empty without `pages` |
| `kind` | The kind of number: `summary`, `count`, `rate`, `survival`, `comparison`, `adjusted mean`, `p-value`, `interaction`, `correlation`, for a model also `effect` and `mean`, `missing` for the column of `add_missing`, and `number` for those of `add_numbers` |
| `row` | The printed row with all its labels, for example `Sex, n (%) > F`, as [`explain`](explain.md) calls it. Empty for a number that was calculated and does not print, such as a term below `at_least` |
| `column`, `level` | The variable of your data and its category. `level` is empty for a number |
| `within` | The row group or subgroup, for example `SEX = F` |
| `group`, `versus` | The column of the table, such as the treatment, and for a comparison its reference. Several labels stand in one text: `Placebo \| F` |
| `statistic` | Name of the statistic, such as `mean`, `percent` or `p`. An interval has two rows, `mean ci low` and `mean ci high` |
| `value`, `text` | The number that is not rounded, and the text in the table |
| `count`, `denominator` | Numerator and denominator of a percentage or a rate |
| `method`, `confidence` | Method of an interval or a p-value, and the level, such as 0.95 |

The type of the data frame is the one of your data: Polars gives Polars. A number that is missing is `NaN` in pandas
and `null` in Polars.

`page`, `kind`, `row`, `column`, `level`, `within`, `group`, `versus` and `statistic` together name one number. For two
intervals of one statistic, add `confidence`. If a row has the same statistic in two columns, such as a difference and
an adjusted difference, `statistic` also names the label: `difference, Adjusted for AGE`. Two rows that print the same
name have the same text in `row`, so give them labels.

## See also

| | |
|---|---|
| [`Table.frame`](frame.md) | The finished table as a data frame of text |
| [`Table.explain`](explain.md) | Where one cell comes from, with its records |
| [`Table.precision`](precision.md) | Decimals of the printed table |
| [Get the numbers](../../guide/numbers.md) | User guide |

## Examples

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "SEX": "Sex"},
)
table = (
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_count("SEX")
    .add_comparison("difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose")
)
table
```

### All numbers

The data frame has one row for each number. These are the first four:

```python
table.numbers.head(4)
```

### The numbers of one printed row

Write the row as it prints, with the labels above it and ` > ` between them:

```python
numbers = table.numbers
numbers.loc[
    numbers["row"] == "Sex, n (%) > F",
    ["row", "group", "statistic", "value", "text"],
]
```

These are the names of all rows:

```python
numbers["row"].unique().tolist()
```

### One statistic of all rows

All percentages, with the numerator and the denominator:

```python
numbers.loc[
    numbers["statistic"] == "percent",
    ["level", "group", "value", "text", "count", "denominator"],
]
```

### One number for a sentence

`text` is the number as it stands in the table:

```python
found = numbers.query("statistic == 'mean' and group == 'Placebo'")
f"The mean age on placebo was {found['text'].item()} years."
```

### Intervals and p-values

The rows of a comparison have its reference in `versus`:

```python
numbers.loc[
    numbers["versus"] == "Placebo",
    ["column", "level", "statistic", "value", "method", "confidence"],
]
```

### Statistics in columns of their own

With `columns="TRT01A", stats_in_columns=True`, `group` holds both labels with ` | ` between them:

```python
wide = (
    safety.table(columns="TRT01A", stats_in_columns=True)
    .add_summary("AGE", stats=["n", "mean (sd)"])
    .numbers
)
wide[["row", "group", "statistic", "value"]].head(3)
```

Take one column by its whole name:

```python
wide.loc[wide["group"] == "Placebo | Mean (SD)", ["row", "group", "statistic", "value"]]
```

Or take all columns of a treatment by the start of the name:

```python
wide.loc[wide["group"].str.startswith("Placebo | "), ["row", "group", "statistic", "value"]]
```

### Compare with the numbers of another program

The numbers are not rounded, so a small tolerance is enough:

```python
other = adsl.groupby("TRT01A")["AGE"].mean()
mine = numbers.query("statistic == 'mean'").set_index("group")["value"]
(mine - other).abs().max() < 1e-9
```

### Polars

If your data are a Polars data frame, the numbers are one too:

```python
import polars as pl

subjects = ts.table(pl.read_csv("data/adsl.csv"), id="USUBJID", columns="TRT01A")
subjects.add_count("SEX").numbers.filter(pl.col("statistic") == "percent").select(
    "level", "group", "value"
)
```

### Save them

Write the data frame to a file, as any other one:

```{.python .skip}
table.numbers.to_csv("table-1.csv", index=False)
```
