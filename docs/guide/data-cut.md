# What changed since the last data cut

A data cut is a copy of the study data on one day. At the next cut you run the same programs again, and somebody asks
which numbers are different. Save the numbers each time, then compare the two files in five lines.

## 1. Save the numbers with the table

Write `data=True` in `.save()`, and the month of the data cut into the name of the file. With the same name, the new
file would replace the old one.

The example data have only one cut. To get an older one, keep the events that began up to day 45:

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
)


def event_table(events):
    return (
        safety.table(events, where={"TRTEMFL": "Y"})
        .add_count(rows={"Any adverse event": {}, "Serious": {"AESER": "Y"}})
        .add_count("AEDECOD", label="Preferred term", at_least="15%")
    )
```

`def event_table(events):` gives a name to the steps of the table. So you can make the same table from the old and from
the new data: `event_table(march)`. The lines below it begin with four spaces, and `return` says what you get.

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

=== "pandas"

    ```python
    march = adae[adae["ASTDY"] <= 45]
    ```

=== "Polars"

    ```python
    march = adae.filter(pl.col("ASTDY") <= 45)
    ```

```python
event_table(march).save("events-march.docx", "events-march.pdf", data=True)
event_table(adae).save("events-june.docx", "events-june.pdf", data=True)
```

Each call writes two files beside the documents. `events-march.csv` has the printed table. `events-march-numbers.csv` has
the numbers without rounding, one in each row, and this is the file to compare.

## 2. Compare the two files

=== "pandas"

    ```python
    old = pd.read_csv("events-march-numbers.csv", dtype=str, keep_default_na=False)
    new = pd.read_csv("events-june-numbers.csv", dtype=str, keep_default_na=False)
    names = [name for name in old.columns if name != "value"]
    both = old.merge(
        new, on=names, how="outer", suffixes=("_march", "_june"), validate="1:1"
    )
    changed = both[both["value_march"] != both["value_june"]]
    ```

=== "Polars"

    ```python
    old = pl.read_csv("events-march-numbers.csv", infer_schema=False)
    new = pl.read_csv("events-june-numbers.csv", infer_schema=False)
    names = [name for name in old.columns if name != "value"]
    both = old.join(
        new, on=names, how="full", coalesce=True, suffix="_june", validate="1:1"
    )
    changed = both.filter(pl.col("value").ne_missing(pl.col("value_june")))
    ```

- The first two lines read all numbers as text. So two numbers are equal only if every digit is.
- `names` are the columns that say which number it is: the row, the column and the statistic, and the page and the
  row group if the table has them.
- `merge`, in Polars `join`, puts the old and the new value beside each other. In Polars, the old one keeps the name `value`.
  `validate="1:1"` stops the program if a number stands twice in a file.
- The last line keeps the rows where they differ.

The list has the percentages too. Look at the numbers of subjects first:

=== "pandas"

    ```python
    changed[changed["statistic"] == "n"]
    ```

=== "Polars"

    ```python
    changed.filter(pl.col("statistic") == "n")
    ```

An empty value means that the row is in one of the two files only. pandas prints it as `NaN`, Polars as `null`. Here
`at_least="15%"` is the reason: in March, fewer than 15% of each group had erythema or an application site erythema,
so the March table did not have these two rows. To compare all terms, save a second table without `at_least`.

If nothing changed, the list is empty.

## 3. Find the subjects behind a new number

Who are the subjects on placebo that now have pruritus, and had none in March? `.explain()` takes the row and the
column as they are printed, and `.records` holds the rows of the data behind the number:

```python
before = event_table(march).explain("Pruritus", "Placebo").records
after = event_table(adae).explain("Pruritus", "Placebo").records
sorted(set(after["USUBJID"]) - set(before["USUBJID"]))
```

`set` keeps each subject once, and the minus sign takes away those who were there before.

## What the list does not show

- **A new N.** N stands in the column headers and not in the file with the numbers. If N changes, the percentages change
  with it and are in the list, but the list does not say why.
- **Two changes that cancel each other.** If one subject is added to a row and another one leaves it, the number stays
  the same.
- **A new name.** If you change a label of a row or a treatment between the two cuts, its numbers are in the list
  twice: once without a new value, once without an old one.

## Next step

- [Save the numbers beside the table](files.md#save-the-numbers-beside-the-table)
- [Results as a data frame](numbers.md)
- [Check study data](check-data.md)
