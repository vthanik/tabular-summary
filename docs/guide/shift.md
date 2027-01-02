# Shift tables and cross tables

A shift table compares the category at baseline with the category after baseline: how many subjects were
normal at baseline and high later? The baseline category stands in the rows, and the later one in the
columns. Each subject is counted in one cell.

| You need | Use |
|---|---|
| [One visit](#baseline-against-one-visit) | `where={"AVISIT": "Week 8"}` |
| [Each visit](#baseline-against-each-visit) | `row_groups=["PARAM", "AVISIT"]` |
| [The worst value of all visits](#baseline-against-the-worst-value) | `per_subject={"ANRIND": [...]}` |
| [The lowest and the highest value](#low-and-high-values) | Two steps, each with its own `per_subject` |
| [Toxicity grades](#toxicity-grades) | Numbers in `levels` |
| [Only subjects who got worse](#only-subjects-who-got-worse) | A variable with the worse grade |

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
    labels={"PARAM": "Test", "AVISIT": "Visit", "BNRIND": "Baseline", "TRT01A": "Treatment"},
)
order = {"Low": "LOW", "Normal": "NORMAL", "High": "HIGH"}
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

The laboratory data have one row for each subject, test and visit:

| Variable | Meaning |
|---|---|
| `PARAM`, `PARAMCD` | The laboratory test, with its full name and its short name |
| `AVISIT`, `AVISITN` | The visit, as text and as a number. Baseline is 1 |
| `BNRIND` | The category at baseline: `LOW`, `NORMAL` or `HIGH` |
| `ANRIND` | The category at the visit |

`order` gives the categories their text and their order.

## Baseline against one visit

Put the category at the visit into `columns`, beside the treatment, and the tests into `row_groups`. Then count
the category at baseline:

```python
(
    safety.table(
        adlb,
        where={"AVISIT": "Week 8", "PARAMCD": ["ALT", "BILI"]},
        columns=["TRT01A", "ANRIND"],
        row_groups="PARAM",
        levels={"BNRIND": order, "ANRIND": order},
        labels={"ANRIND": "Week 8"},
    )
    .add_count("BNRIND")
)
```

100% is all subjects of the treatment, also those without a result at Week 8. So it is the N below the treatment, and the
table needs no column N. [Toxicity grades](#toxicity-grades) shows a table with a column N.

## One page for each treatment

Several treatments with three or more categories make a wide table. `pages` gives each treatment a page, and
the columns only hold the categories:

```python
(
    safety.table(
        adlb,
        where={"AVISIT": "Week 8", "PARAMCD": ["ALT", "BILI", "CREAT"]},
        columns="ANRIND",
        row_groups="PARAM",
        pages="TRT01A",
        levels={"BNRIND": order, "ANRIND": order},
        labels={"ANRIND": "Week 8"},
    )
    .add_count("BNRIND")
)
```

## Baseline against each visit

With the tests and the visits in `row_groups`, each test has a row group for each visit:

```python
(
    safety.table(
        adlb,
        where={"AVISITN": ">1", "PARAMCD": "ALT"},
        columns=["TRT01A", "ANRIND"],
        row_groups=["PARAM", "AVISIT"],
        levels={"BNRIND": order, "ANRIND": order, "AVISIT": "AVISITN"},
        labels={"ANRIND": "After baseline"},
        denominator_by="AVISIT",
    )
    .add_count("BNRIND")
)
```

Fewer subjects attend the later visits. `denominator_by="AVISIT"` takes the subjects with a result of the test at
this visit as 100%. `levels={"AVISIT": "AVISITN"}` sorts the visits by their number.

## Baseline against the worst value

Subjects have several visits after baseline. `per_subject` takes one of them, here the highest category. The
categories are text, so list them from the lowest to the highest:

```python
(
    safety.table(
        adlb,
        where={"AVISITN": ">1", "PARAMCD": ["ALT", "BILI"], "ANRIND": "not missing"},
        columns=["TRT01A", "ANRIND"],
        row_groups="PARAM",
        per_subject={"ANRIND": ["LOW", "NORMAL", "HIGH"]},
        levels={"BNRIND": order, "ANRIND": order},
        labels={"ANRIND": "Highest value after baseline"},
    )
    .add_count("BNRIND")
)
```

`"ANRIND": "not missing"` leaves out the visits without a result. Otherwise a subject who has no result at any visit
stands in a column `Missing`. Unscheduled visits count too, as long as their rows are in the data. Without
`per_subject`, a subject could stand in two columns, and the table stops with a message.

## Low and high values

For calcium and potassium, a low and a high value are both abnormal, so there is no single worst value. Write one
step for the lowest value and one for the highest. `"lowest"` and `"highest"` need numbers, so give
the categories a number first:

=== "pandas"

    ```python
    adlb["RANGE"] = adlb["ANRIND"].map({"LOW": 1, "NORMAL": 2, "HIGH": 3})
    ```

=== "Polars"

    ```python
    numbers = {"LOW": 1, "NORMAL": 2, "HIGH": 3}
    adlb = adlb.with_columns(RANGE=pl.col("ANRIND").replace_strict(numbers, default=None))
    ```

```python
(
    safety.table(
        adlb,
        where={"AVISITN": ">1", "PARAMCD": ["CA", "K"]},
        columns=["TRT01A", "RANGE"],
        row_groups="PARAM",
        levels={"BNRIND": order, "RANGE": {"Low": 1, "Normal": 2, "High": 3}},
        labels={"RANGE": "value after baseline"},
    )
    .add_count("BNRIND", label="Lowest value, by baseline", per_subject={"RANGE": "lowest"})
    .add_count("BNRIND", label="Highest value, by baseline", per_subject={"RANGE": "highest"})
)
```

A subject with a low value at one visit and a high value at another is counted in both row groups. `label` also says that
the rows are the baseline, because it prints in place of the name of the variable. If your data have one grade for low
and one for high values, such as `ATOXGRL` and `ATOXGRH`, use these variables in two tables.

## Toxicity grades

Grades are numbers. List them in `levels`, and a grade that no subject has is shown with 0. Here `BTOXGR` is
the grade at baseline and `ATOXGR` the worst grade after baseline:

```python
adlbgr = pd.read_csv("data/adlbgr.csv")
grades = {"Grade 0": 0, "Grade 1": 1, "Grade 2": 2, "Grade 3": 3}
(
    safety.table(
        adlbgr,
        where={"PARAMCD": ["ALT", "WBC"]},
        columns="ATOXGR",
        row_groups="PARAM",
        pages="TRT01A",
        denominator_by="BTOXGR",
        levels={"BTOXGR": grades, "ATOXGR": grades},
        labels={"BTOXGR": "Baseline grade", "ATOXGR": "Worst grade after baseline"},
    )
    .add_count("BTOXGR")
    .add_denominator()
    .precision(percent=".0f")
)
```

`denominator_by="BTOXGR"` takes the subjects with the same grade at baseline as 100%, so each row adds up to 100%.
`.add_denominator()` prints this number in the column N. It needs a 100% that is not N: `denominator_by`, or a
`denominator` other than `"column_n"`. A subject whose later value is empty counts in N and stands in a column `Missing`. A
subject without a record does not count. For another text above the column, write `.add_denominator(label="Patients")`.
`.precision(percent=".0f")` prints the percentages without decimals.

The table has two kinds of N. N beside the treatment counts all its subjects. The column N counts only the subjects of
this row: those with a result of this test and with this grade at baseline.

The same table with more tests and its files: [Laboratory shift by grade](../examples/lab-shift-grade.md).

## Only subjects who got worse

A shift table has many cells with 0. If only a worsening matters, make a variable that holds the grade if it is
higher than at baseline, and 0 if it is not. Then count it:

=== "pandas"

    ```python
    adlbgr["WORSE"] = adlbgr["ATOXGR"].where(adlbgr["ATOXGR"] > adlbgr["BTOXGR"], 0)
    ```

=== "Polars"

    ```python
    higher = pl.col("ATOXGR") > pl.col("BTOXGR")
    adlbgr = adlbgr.with_columns(WORSE=pl.when(higher).then("ATOXGR").otherwise(0))
    ```

```python
(
    safety.table(
        adlbgr,
        where={"PARAMCD": ["ALT", "WBC"]},
        row_groups="PARAM",
        denominator="with_record",
        per_subject={"WORSE": "highest"},
        levels={"WORSE": {"Not worse": 0, "Grade 1": 1, "Grade 2": 2, "Grade 3": 3}},
        labels={"WORSE": "Worst grade"},
    )
    .add_count("WORSE")
)
```

## Set the denominator

| You write | 100% is |
|---|---|
| `denominator="column_n"` | All subjects of the treatment, including those without a value. The default |
| `denominator="row_total"`, or `denominator_by="BNRIND"`, the variable in the rows | The subjects with the same category at baseline. `.add_denominator()` prints their number in a column N |
| `denominator_by="ANRIND"`, the variable beside the treatment | The subjects with the same category later |
| `denominator_by="AVISIT"`, the innermost variable in `row_groups` | The subjects of the treatment with a row in this row group |

`"with_record"` and `"with_value"` look at one variable of the table. In a shift table they would count the
subjects with a later category. For the subjects of a visit, write `denominator_by="AVISIT"`.

A subject without any row after baseline is not in the cells of the table. To count these subjects as
`Missing`, add a row for them to the data, with an empty category:
[an example with missing values](../examples/lab-shift-missing.md).

## Use it for an article

Any two categorical variables work. Without two data sets, start with `ts.table` and name the variable with the
subjects in `id`. `denominator="row_total"` makes each row add up to 100%:

```python
births = pd.read_csv("data/births.csv")
(
    ts.table(
        births,
        id="mother",
        columns="low_weight",
        denominator="row_total",
        labels={"race": "Race", "low_weight": "Low birth weight"},
    )
    .add_count("race")
)
```

## All arguments

- [`table`](../reference/table.md): `columns`, `row_groups`, `pages`, `denominator` and `per_subject`
- [`add_count`](../reference/table/add_count.md): the rows
