# Order, names and combined groups

`levels` changes the rows and the columns of a table, and your data stay as they are. It sets the order of the
values, gives them names, combines them, and makes categories of a number. Write it in `ts.subject_data` for all
tables, or in `.table()` for one table.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")
patients = ts.subject_data(adsl, id="USUBJID", by="TRT01A")
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

## Set the order of the values

Write a list. The table prints these values, in this order:

```python
patients.table(
    levels={
        "TRT01A": ["Xanomeline High Dose", "Xanomeline Low Dose", "Placebo"],
        "SEX": ["M", "F"],
    }
).add_count("SEX")
```

Without `levels`, the order is the first of these that applies:

1. The order stored in the variable, such as a pandas `Categorical`.
2. A second variable that holds a number for each value. Its name ends in N or NUM: `TRT01A` follows `TRT01AN`, and
   `VISIT` follows `VISITNUM`. A long name is shortened: `AVALCAT1` follows `AVALCA1N`. If a value has several
   numbers, the most frequent one is used.
3. Alphabetical order, with numbers sorted by size: Week 2 comes before Week 10.

If the numbers are in a variable with another name, write that name: `levels={"VISIT": "DAY"}` sorts the visits by the
variable `DAY`. This works in `.table()` and in `ts.subject_data`.

**The most frequent value first.** This belongs to one step, so it is written there. `"frequency"` counts the
subjects of all treatments together. A label, such as `sort_by="Xanomeline High Dose"`, sorts by that column only:

```python
patients.table(adae).add_count("AEDECOD", sort="frequency", at_least="15%")
```

## Change the names of the values

Use a dictionary: the name to print first, then the value in the data.

```python
patients.table(levels={"SEX": {"Women": "F", "Men": "M"}}).add_count("SEX")
```

For one scale for many variables, or names for the grades 1 to 5: [Do this in Python](python.md).

## Combine two values

A list of values combines them under one name:

```python
patients.table(
    levels={
        "RACE": {
            "White": "White",
            "Another": [
                "Black or African American",
                "American Indian or Alaska Native",
            ],
        }
    },
    labels={"RACE": "Race"},
).add_count("RACE")
```

The same works for the columns of the table. Name a value twice to keep its own column beside the combined one:

```python
patients.table(
    levels={
        "TRT01A": {
            "Placebo": "Placebo",
            "Low dose": "Xanomeline Low Dose",
            "High dose": "Xanomeline High Dose",
            "Any dose": ["Xanomeline Low Dose", "Xanomeline High Dose"],
        }
    },
    total=True,
).add_summary("AGE", stats="mean (sd)")
```

`total=True` adds a column with all subjects of the groups in the table. A subject in two columns counts once in it.

## Make categories of a number

A comparison turns a number into a category. `range(65, 75)` means from 65 to below 75, so 74.5 belongs to it:

```python
ages = {"Below 65": "<65", "65 to 74": range(65, 75), "75 or older": ">=75"}
patients.table(levels={"AGE": ages}, labels={"AGE": "Age (years)"}).add_count("AGE")
```

- A subject may fit only one category. If two overlap, such as `<=65` and `>=65`, the table stops with an error.
- A note below the table counts the subjects who fit no category.
- `None` stands for a missing value: `{"Unknown": None, "Below 65": "<65"}`.
- Texts have conditions too: `{"White": "White", "Another race": "!=White"}`, or `{"Died": "not missing"}`.
  [All conditions](#select-rows-with-where)
- The same categories work in `columns`, `row_groups`, `subgroups` and `pages`.
- `add_summary("AGE")` in the same table still uses the numbers.

## Show a category without subjects

Every value in `levels` is printed, with 0 if no subject has it:

```python
patients.table(
    levels={
        "RACE": [
            "White",
            "Black or African American",
            "American Indian or Alaska Native",
            "Asian",
        ]
    }
).add_count("RACE")
```

A value that is in the data and not in the list is left out, and a note below the table says how many subjects have
one.

## Put the missing values first or last

The row "Missing" stands at the bottom, whatever `sort` says about the other rows. To give it another place, write
`None` in `levels`, for example `["Y", None]`. In a dictionary it also gets a name:

```python
patients.table(
    levels={"DTHFL": {"Alive": None, "Died": "Y"}},
    labels={"DTHFL": "Status at the end"},
).add_count("DTHFL")
```

Here, an empty cell means that the subject did not die.

Missing values have a percent, because 100% is N. With `denominator="with_value"` in `add_count`, 100% is the number
of subjects with a value. A note below the table says so, and the row "Missing" is not printed:

```python
patients.table(labels={"DCSREAS": "Reason for leaving the study"}).add_count(
    "DCSREAS", sort="frequency", denominator="with_value"
)
```

## Select rows with `where`

The same conditions work in `ts.subject_data`, in `.table()` and in every step with `where`.
[What `where` does in each place](subjects.md#what-changes-n)

| Condition | Meaning |
|---|---|
| `{"SEX": "F"}` | Equal to this value |
| `{"RACE": ["White", "Black or African American"]}` | One of these values |
| `{"AGE": ">=65"}` | At least 65 |
| `{"AGE": ">=18, <65"}` | Both comparisons are true |
| `{"AGE": range(18, 65)}` | The same: from 18 to below 65 |
| `{"AGE": ["<18", ">=65"]}` | One of the comparisons is true |
| `{"AVAL": ">3*ANRHI"}` | More than 3 times the other variable. [Limits in the data](#limits-that-stand-in-the-data) |
| `{"SEX": "F", "AGE": ">=65"}` | Both variables meet their condition |
| `{"DTHFL": None}` | The value is missing |
| `{"DCSREAS": ["Death", None]}` | This value, or missing |
| `{"DTHFL": "not missing"}` | There is a value |
| `{"RACE": "!=White"}` | Any other value, also a missing one. A note says how many of them are counted |
| `{"RACE": ["!=White", "!=Black"]}` | None of these values |
| `{"TRTSDT": "2013-06-15"}` | On this day, at any time |
| `{"TRTSDT": ">=2013-01-01"}` | On or after this date. [More on dates and times](#select-dates-and-times) |
| `{"CLOCK": ">=2024-03-04 08:30"}` | From this date and time |
| `{"TIME": ">=08:30"}` | From this time of the day |

- In one text, a comma means "and". In a list, the parts mean "or". A list can hold comparisons of numbers, dates
  and times. A list of `!=` leaves out all of its values, and it cannot also hold values to select.
- The comparisons are `>`, `>=`, `<` and `<=`. For an equal number, write the number: `{"AGE": 65}`.
- `where` reads the values of the data, and the names from `levels` do not matter. Upper and lower case differ. If
  the data hold both `F` and `f`, a note names them. Join them with `levels={"SEX": {"Women": ["F", "f"], "Men": "M"}}`.
- A missing value does not meet a comparison. A partial date in the data, such as `2013`, does not meet a limit with
  a month or a day of the same year, and a warning says so.

This table counts the races of the subjects who are at least 65 years old:

```python
patients.table(labels={"RACE": "Race"}).add_count("RACE", where={"AGE": ">=65"})
```

### Limits that stand in the data

The upper limit of a laboratory value can differ between laboratories, so it stands in a variable of its own, here
`ANRHI`. Write a number, `*` and this variable:

```python
adlb = pd.read_csv("data/adlb.csv")
classes = {
    "Up to ULN": "<=1*ANRHI",
    "Above ULN to 3 x ULN": ">1*ANRHI, <=3*ANRHI",
    "Above 3 x ULN": ">3*ANRHI",
}
patients.table(
    adlb, where={"PARAMCD": "ALT", "AVISIT": "Week 24"}, levels={"AVAL": classes}
).add_count("AVAL", label="ALT at week 24")
```

- It works in `where`, in the conditions of `rows` and in the classes of `levels`. The groups in `by` of
  `ts.subject_data` and the classes of a figure need a variable with the classes.
- Only a number times a variable works. For the limit itself, write `">1*ANRHI"`.
- The variable stands in the same data frame as the value.
- A value without a limit does not count, and a note says how many there are.

If a subject has several values, `per_subject={"AVAL": "highest"}` takes the highest value, and then its class. That is
not always the highest class. Subject 01 has 60 beside a limit of 30, and 50 beside a limit of 10. The 60 is counted, and
a note says how many subjects have a record in a higher class:

```python
values = pd.DataFrame({
    "USUBJID": ["01", "01", "02", "02"],
    "AVAL": [60, 50, 20, 25],
    "ANRHI": [30, 10, 30, 30],
})
classes = {"Up to 3 x ULN": "<=3*ANRHI", "Above 3 x ULN": ">3*ANRHI"}
ts.table(
    values, id="USUBJID", levels={"AVAL": classes}, per_subject={"AVAL": "highest"}
).add_count("AVAL", label="ALT")
```

To count the highest class of each subject, write the names of the classes in a list, the lowest first:

```python
ts.table(
    values, id="USUBJID", levels={"AVAL": classes},
    per_subject={"AVAL": ["Up to 3 x ULN", "Above 3 x ULN"]},
).add_count("AVAL", label="ALT")
```

N stays as it is: 100% is still all subjects of the column. To have only these subjects in N, write the condition in
`ts.subject_data`.

A value that the variable never holds stops the table, because it is usually a typing error:

```{.python .error}
patients.table().add_count("SEX", where={"RACE": "white"})
```

If the value is right and nobody has it yet, name it in `levels`, for example
`levels={"RACE": ["White", "Black or African American", "American Indian or Alaska Native", "Asian"]}`. The count is then 0.

### Select dates and times

The variable can hold real dates and times, or text such as `2024-03-04`, `2024-03-04 08:30` or `08:30`.
Write the year first, and the time with 24 hours. In these conditions, `TRTSDT` is a variable with dates, `CLOCK` one
with dates and times, and `TIME` one with times:

| Condition | Rows that are kept |
|---|---|
| `{"TRTSDT": "2013-06-15"}` | On this day |
| `{"TRTSDT": "2013-06"}` | In June 2013. `"2013"` is the whole year |
| `{"TRTSDT": ">=2013-01-01"}` | On this day or later |
| `{"TRTSDT": ">=2013-01-01, <2013-07-01"}` | From January to June 2013 |
| `{"TRTSDT": "<=2013-06"}` | Up to the end of June 2013 |
| `{"CLOCK": "2024-03-04"}` | The whole day, from 00:00 to the end |
| `{"CLOCK": "2024-03-04 08:30"}` | In this minute |
| `{"CLOCK": "!=2024-03-04"}` | On any other day, and the missing values |
| `{"CLOCK": ">=2024-03-04 08:30"}` | From 08:30 on this day |
| `{"CLOCK": ">=2024-03-04 08:30, <2024-03-04 12:00"}` | Between two times on this day |
| `{"TIME": ">=08:30"}` | From 08:30 on any day. The variable holds only the time |

A date without a sign means all of the day, month, year, hour or minute that you write. This is the same in `where`, in
`rows` and in `levels`. In a list, `["2013-06-15", "2013-07"]` is this day or this month. A `datetime.date` works too.

Text counts as a date if the variable holds dates. At least half of its different values are then dates in this form,
and at least one is a whole day. In a variable of years or of patient numbers, `"2024"` or `"1001-01"` means exactly
this text.

This table shows the drug levels between 08:30 and 09:30 on the first day:

```python
doses = pd.read_csv("data/twodoses.csv")
drug = ts.table(
    doses,
    id="SUBJECT",
    columns="FORM",
    row_groups="HOUR",
    where={"CLOCK": ">=2024-03-04 08:30, <=2024-03-04 09:30"},
    labels={"HOUR": "Hours after the dose", "LEVEL": "Drug level"},
)
drug.add_summary("LEVEL", stats="mean (sd)")
```

The same conditions make a class in `levels`. This table counts the subjects with a drug level above 40, by day:

```python
days = {
    "Day 1": "2024-03-04",
    "Day 1, before 10:00": ">=2024-03-04, <2024-03-04 10:00",
    "Day 2 or 3": ">=2024-03-05",
}
(
    ts.table(doses, id="SUBJECT", columns="FORM", levels={"CLOCK": days})
    .add_count("CLOCK", label="Level above 40", where={"LEVEL": ">40"})
)
```

For the same hours on every day, you need a variable with only the time. In this file, `CLOCK` is text, and the time
starts at the 12th character:

=== "pandas"

    ```python
    doses["TIME"] = doses["CLOCK"].str[11:]
    ```

=== "Polars"

    ```python
    doses = doses.with_columns(TIME=pl.col("CLOCK").str.slice(11))
    ```

```python
morning = ts.table(
    doses,
    id="SUBJECT",
    columns="FORM",
    row_groups="HOUR",
    where={"TIME": ">=08:30, <=09:30"},
    labels={"HOUR": "Hours after the first dose", "LEVEL": "Drug level"},
)
morning.add_summary("LEVEL", stats="mean (sd)")
```

If `CLOCK` holds real dates and times, write `doses["CLOCK"].dt.time` instead, or in Polars
`pl.col("CLOCK").dt.time()`.

A limit covers all of the unit that you write. `"<=08:30"` keeps 08:30:45 too, and `">08:30"` starts at
08:31. Write the seconds for an exact limit: `">08:30:00"`.
