{{signature}}

## See also

| | |
|---|---|
| [`theme`](look.md#theme) | Ready styles for a whole table |
| [`ts.subject_data`](../subject_data.md) | Define the subjects once, for many tables |
| [Apply a house style](../../guide/style.md) | User guide |

## Parameters

`function`
:   A function that gets the table as its first argument. Write its name without brackets, for example
    `.pipe(house_style)`, or a lambda. `.pipe()` returns what the function returns: a table, so that the chain goes on,
    or something else such as a sentence.

`args`
:   More arguments for the function, after the table: `.pipe(show, "AGE", "SEX")` is the same as
    `show(table, "AGE", "SEX")`.

`words`
:   Arguments with a name: `.pipe(decimals, mean=2)` is the same as `decimals(table, mean=2)`.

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
    labels={"AGE": "Age (years)", "WEIGHTBL": "Weight (kg)", "SEX": "Sex"},
)
table = safety.table().add_summary("AGE", stats="mean (sd)").add_count("SEX")
```

### `function`: your house style

Write a function that takes a table and returns a table:

```python
def house_style(table):
    return (
        table.precision(percent=".0f")
        .row_labels(header="Characteristic")
        .borders("above column headers", "below column headers", "below table")
    )

table.pipe(house_style)
```

`.pipe(house_style)` is the same as `house_style(table)`, and more steps can follow:

```python
table.pipe(house_style).title("Table 1", "Demographic data")
```

### `args`: pass more arguments

What stands after the name of the function goes to the function, in the same order. Here these are two variables:

```python
def show(table, *variables):
    return table.add_summary(list(variables), stats=["mean (sd)", "median"])

safety.table().pipe(show, "AGE", "WEIGHTBL")
```

### `words`: pass arguments by name

Here `mean` and `sd` are parameters of your own function:

```python
def decimals(table, mean=1, sd=2):
    return table.precision(mean=f".{mean}f", sd=f".{sd}f")

table.pipe(decimals, mean=2, sd=3)
```

### Something else than a table

`.pipe()` returns what your function returns. This one makes a sentence from the numbers of the table:

```python
def sentence(table, treatment):
    numbers = table.numbers
    here = (numbers["statistic"] == "mean") & (numbers["group"] == treatment)
    return f"The mean age on {treatment} was {numbers.loc[here, 'text'].item()} years."

table.pipe(sentence, "Placebo")
```

### Errors

The function must return the table. Here, `return` is missing:

```{.python .error}
def forgotten(table):
    table.precision(percent=".0f")

table.pipe(forgotten)
```
