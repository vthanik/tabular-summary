# Common questions and errors

First the questions that people ask most often about such tables, then the most common errors. The examples use these
data:

```python
import pandas as pd
import tabsummary as ts

lung = pd.read_csv("data/lung.csv")
adsl = pd.read_csv("data/adsl.csv")
adae = pd.read_csv("data/adae.csv")

patients = ts.subject_data(lung, id="patient", by="sex")
safety = ts.subject_data(adsl, id="USUBJID", by="TRT01A", where={"SAFFL": "Y"})
```

## How do I show a value that nobody has?

Write all values in `levels`, in the order of the table. A value without subjects gets a row with 0. Here nobody has
the ECOG score 4:

```python
patients.table(levels={"ecog": [0, 1, 2, 3, 4]}).add_count("ecog")
```

## How do I put one row with n above the categories?

Add a row that counts the subjects with a value:

```python
(
    patients.table()
    .add_count(rows="n", stats="n", where={"ecog": "not missing"})
    .add_count("ecog")
)
```

## How do I count the missing values of a number?

Ask for the statistic `missing`. Without it, the table says nothing about missing numbers:

```python
patients.table().add_summary("weight_loss", stats=["mean (sd)", "missing"])
```

## Why do my percents not add up to what I expect?

100% is N, the subjects in the column, also those without a value. They stand in the row "Missing", and all rows
together are 100%. To count only the subjects with a value, write so:

```python
patients.table().add_count("ecog", denominator="with_value")
```

In a table of adverse events, the percents add up to more than 100, because a subject can have several events.

## Why is N smaller than the number of rows in my data?

N counts subjects, and a subject can have several rows. If N is smaller than the number of subjects in your study, the
table probably started from the events: `ts.table(adae, id="USUBJID")` knows only the subjects with an event. Start
with `ts.subject_data` and the data frame of all subjects.

## How do I see which subjects are behind a number?

Give the row and the column to `.explain()`:

```python
events = safety.table(adae).add_count("AEDECOD", at_least="20%")
print(events.explain("Pruritus", "Placebo"))
```

## How do I write mean ± SD, or only the median?

```python
(
    patients.table()
    .add_summary("age", stats="mean ± sd")
    .add_summary("weight_loss", stats="median (q1, q3)")
)
```

## How do I change the number of decimal places?

```python
patients.table().add_summary("age").precision(mean=".2f", sd=".3f")
```

[More on decimal places](precision.md)

## How do I leave out one p-value?

Write `False` for the test of this variable:

```python
(
    safety.table()
    .add_summary("AGE", stats="mean (sd)")
    .add_count("SEX")
    .add_comparison("p-value", tests={"SEX": False})
)
```

## How do I put the most frequent category first?

```python
safety.table().add_count("RACE", sort="frequency")
```

## How do I count each subject once for each adverse event?

`add_count` does it by itself. `inside` prints the terms below their class:

```python
safety.table(adae).add_count("AEDECOD", inside="AEBODSYS", at_least="15%")
```

[Adverse events](events.md)

## How do I count the subjects who are in my data at all?

Name no variable, and write the text of the row in `rows`. `add_count` then counts the unique values of `id` in the
data, so each subject once, however many rows they have:

```python
safety.table(adae).add_count(rows="Any adverse event")
```

For the number of rows, write `stats="events"`. [More about it](../reference/table/add_count.md#without-a-variable-the-number-of-unique-subjects)

## How do I add a column for all subjects?

```python
patients.table(total="All patients").add_summary("age", stats="mean (sd)")
```

## How do I get the table into Word, Excel or on a slide?

The end of the file name decides. A picture needs one more package: `pip install pypdfium2`.

```{.python .skip}
(
    patients.table()
    .add_summary("age")
    .title("Table 1", "Baseline characteristics")
    .save("table-1.docx", "table-1.pdf", "table-1.rtf", "table-1.xlsx", "table-1.png")
)
```

[Files](files.md)

## How do I write m² or CO₂ in a figure?

Put the raised part between `^` and the lowered part between `~`, in `tr.markdown`. It works in every text of a
figure:

```python
import tabreport as tr

safety.plot.boxplot("BMIBL").y_axis(label=tr.markdown("BMI (kg/m^2^)"))
```

## How do I print an incomplete date, such as DEC2004?

`.formats(dates="%d%b%Y")` prints complete dates. An incomplete date is text in the data: `2004-12` if the day is
unknown, `2008---10` if the month is unknown. The package does not change text, because a guess could be wrong. This
function makes the text that listings often show:

```python
from datetime import date


def print_date(text):
    year, month, day = (text + "--").split("-", 2)
    if month.isdigit():
        month = f"{date(2000, int(month), 1):%b}".upper()
    day = day.strip("-")
    return f"{day}{month or ('UNK' if day else '')}{year}"


visits = pd.DataFrame(
    {"patient": [1, 2, 3, 4], "start": ["2004-12-01", "2004-12", "2008---10", "2008"]}
)
visits["printed"] = visits["start"].map(print_date)
ts.subject_data(visits, id="patient").listing(visits, columns=["start", "printed"])
```

## Does the package work with Polars?

Yes. Read the file with Polars instead of pandas. The rest of the program is the same:

```python
import polars as pl

table = ts.table(pl.read_csv("data/lung.csv"), id="patient", columns="sex").add_summary(
    "age"
)
table
```

The results have the same type as your data. `.numbers` holds every result without rounding, here as a Polars data
frame:

```python
table.numbers.filter(pl.col("statistic") == "mean").select("group", "value")
```

[What `.numbers` contains](names.md#the-numbers-behind-a-table)

## Common errors

The package stops with an error when the input can be read in two ways or the table could be wrong. The message says
what is wrong and what to write.

### A variable name is not in the data

```{.python .error}
patients.table().add_summary("Age")
```

Upper and lower case matter: `Age` is not `age`.

### An unknown statistic

```{.python .error}
patients.table().add_summary("age", stats="mean (stdev)")
```

[All statistics](precision.md#all-statistics-with-formula-and-default-format)

### An unknown group to compare with

```{.python .error}
safety.table().add_summary("AGE").add_comparison("difference", reference="placebo")
```

Write the group exactly as its column header prints it, here `"Placebo"`.

### Two numbers for one subject

```{.python .error}
adlb = pd.read_csv("data/adlb.csv")
safety.table(adlb, where={"PARAMCD": "ALT"}).add_summary("AVAL")
```

The subjects have a value at each visit, and a mean over all of them would count some subjects more often than
others. Show each visit with `row_groups="AVISIT"`, or choose one with `where`.

### Several rows for one subject

```{.python .error}
ts.subject_data(pd.concat([adsl, adsl.head(2)]), id="USUBJID", by="TRT01A")
```

The subject data must have one row for each subject. Look at the duplicate rows first. `.drop_duplicates()` is
right only if they are identical.

### A missing value in the outcome

```{.python .error}
ts.table(adsl, id="USUBJID").add_model(
    "logistic", event={"DTHFL": "Y"}, predictors="AGE"
)
```

A missing value can mean "did not happen" or "unknown". Only you can decide which one is right.

## More questions

**Why does my p-value differ from R?** Some defaults of R and SAS differ, and this package follows SAS. [See the list
of differences](proof.md#where-we-differ-from-sas-or-r).

**Can I change the test after I have seen the data?** The code allows it, but the p-value then no longer has its
stated meaning. Choose the test in advance and write it in the analysis plan.

**Does the package change my data?** No. It only reads them.

**How do I report a problem?** Open an issue on [GitHub](https://github.com/vthanik/tabsummary/issues) with the
program, the output and the result that you expected. Use a small made-up data frame. Never send data of real
patients.
