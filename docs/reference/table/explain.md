{{signature}}

It answers the question of a reviewer: who is counted here, and out of how many?

## See also

| | |
|---|---|
| [`Table.numbers`](numbers.md) | All numbers of the table as a data frame |
| [Get the numbers](../../guide/numbers.md) | User guide |

## Parameters

`row`
:   The text of the row, for example `explain("F", "Placebo")`. If several rows have the same text, put the text above
    it in front, with ` > ` between them: `"Sex, n (%) > F"`. In a table with several pages, the page comes first:
    `"Sex: F > Age (years)"`. A text that you changed with [`.replace_text()`](look.md#replace_text) works too. The
    error message lists the rows you can choose from.

`column`
:   The label, for example `"Placebo"`. With labels in two levels, write both: `"F > Placebo"`. A comparison is
    `"Xanomeline High Dose minus Placebo"`, or the label that prints, `"Risk ratio Xanomeline High Dose / Placebo"`. After
    [`.column_headers()`](look.md#column_headers) or `.replace_text()`, write what prints, or the label from before. Not
    needed in a table with one column.

## Examples

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={"AGE": "Age (years)", "SEX": "Sex"},
)
table = (
    safety.table()
    .add_summary("AGE", stats=["mean (sd)", "median"])
    .add_count("SEX")
    .add_comparison("difference (ci)", "p-value", reference="Placebo", groups="Xanomeline High Dose")
)
table
```

### A percentage

The answer says who is counted, what 100 % is, and gives the numbers that are not rounded:

```python
table.explain("F", "Placebo")
```

### A mean

For a statistic, the answer gives the number of values:

```python
table.explain("Mean (SD)", "Xanomeline High Dose")
```

### `column=`: a comparison or a p-value

`column` is the label above the cell. For a comparison, the answer names the method:

```python
table.explain("Mean (SD)", column="Xanomeline High Dose minus Placebo")
```

```python
table.explain("Sex, n (%)", column="p-value")
```

### `.records`: the rows of your data

They hold all variables of the data. Use them to look up the subjects behind an unexpected number:

```python
events = safety.table(adae, labels={"AEDECOD": "Preferred term"}).add_count(
    "AEDECOD", at_least="20%"
)
answer = events.explain("Pruritus", "Placebo")
answer.records[["USUBJID", "AEDECOD", "AESEV", "ASTDY"]].head(4)
```

A subject can have several records of the same event:

```python
answer
```

### `.text`: the answer as a text

The same answer as a string, for example to write it into a file:

```python
answer.text
```

### `row=`: a row that occurs on several pages

Each page has a row "Age (years)", so the page stands first in `row`:

```python
by_sex = safety.table(pages="SEX").add_summary("AGE", stats="mean (sd)")
by_sex.explain(row="Sex: F > Age (years)", column="Placebo")
```

### Errors

A row that the table does not have. The message lists the rows:

```{.python .error}
table.explain("Average", "Placebo")
```

The same row on two pages:

```{.python .error}
by_sex.explain("Age (years)", "Placebo")
```

A table with several columns needs the label:

```{.python .error}
table.explain("F")
```
