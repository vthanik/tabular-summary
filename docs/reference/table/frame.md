{{signature}}

Use it to go on with the finished table in Python, or to compare what prints on two days. It has the rows and columns
as they print, and every cell is text, such as `2 (66.7)`. The name of a column is its header on one line, such as
`Placebo (N=86)`. It is a property, so write it without brackets:
`table.frame`. To calculate, use [`table.numbers`](numbers.md), which is not rounded.

The type of the data frame is the one of your data: Polars gives Polars. A page or a row group is a row of its own with
only its name. With `layout="tabular"` the row groups have a column of their own. Titles and footnotes are not part
of the data frame.

## See also

| | |
|---|---|
| [`Table.numbers`](numbers.md) | Every number without rounding, one in each row |
| [`save`](look.md#save) | Write the table to a file, with `data=True` also its texts and numbers |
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
table = safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
table
```

### The finished table

```python
table.frame
```

### With the row groups in a column of their own

```python
(
    safety.table(row_groups="SEX", layout="tabular")
    .add_summary("AGE", stats=["n", "mean (sd)"])
    .frame
)
```

### Save it

Write the data frame to a file, as any other one:

```{.python .skip}
table.frame.to_csv("table-1.csv", index=False)
```
