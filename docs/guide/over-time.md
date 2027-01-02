# Values over time

Laboratory values, vital signs and scores are measured at several visits. This page makes tables with one
row group for each visit. The data need one row for each subject, test and visit.

In the example data, `AVAL` is the value, `CHG` the change from baseline, `PARAM` the test and `AVISIT` the
visit. `AVISITN` is the number of the visit.

```python
import pandas as pd
import tabsummary as ts

adsl = pd.read_csv("data/adsl.csv")
advs = pd.read_csv("data/advs.csv")
safety = ts.subject_data(
    adsl,
    id="USUBJID",
    by="TRT01A",
    where={"SAFFL": "Y"},
    levels={"TRT01A": ["Placebo", "Xanomeline Low Dose", "Xanomeline High Dose"]},
    labels={
        "AVAL": "Value",
        "CHG": "Change from baseline",
        "PARAM": "Test",
        "AVISIT": "Visit",
        "TRT01A": "Treatment",
    },
)
```

Polars works the same: write `import polars as pl` and `pl.read_csv`. Where the programs differ, you
see two tabs.

## Summarize one test at each visit

Choose the test in `where`, and put the visit into `row_groups`. Then summarize the value:

```python
(
    safety.table(
        advs,
        where={"PARAMCD": "SYSBP"},
        row_groups="AVISIT",
        levels={"AVISIT": "AVISITN"},
    )
    .add_summary("AVAL")
)
```

`levels={"AVISIT": "AVISITN"}` sorts the visits by their number. `n` decreases from visit to visit because
subjects leave the study. N in the column header is the number of subjects in the treatment and does not change.

If you forget to choose a test, a subject has several rows at a visit, and the table stops:

```{.python .error}
safety.table(advs, row_groups="AVISIT").add_summary("AVAL")
```

## Summarize every test at each visit

Name two variables in `row_groups`, the test first. Each test gets a row group, with its visits inside:

```python
(
    safety.table(
        advs, row_groups=["PARAM", "AVISIT"], levels={"AVISIT": "AVISITN"}
    )
    .add_summary("AVAL", stats="mean (sd)")
)
```

With the visit first, all tests of a visit stand together. `where` also chooses the visits:

```python
(
    safety.table(
        advs,
        where={"AVISIT": ["Baseline", "Week 24"]},
        row_groups=["AVISIT", "PARAM"],
    )
    .add_summary("AVAL", stats="mean (sd)")
)
```

Laboratory data work in the same way. The number of decimals follows the data of each test.
`"AVAL": "not missing"` leaves out the records of a visit without a value:

```python
adlb = pd.read_csv("data/adlb.csv")
(
    safety.table(
        adlb,
        where={"AVISIT": ["Baseline", "Week 24"], "AVAL": "not missing"},
        row_groups=["PARAM", "AVISIT"],
    )
    .add_summary("AVAL", stats="mean (sd)")
)
```

## Print each test on its own page

With many tests, put `PARAM` into `pages`. `{PARAM}` in the title is replaced by the test of the page:

```python
(
    safety.table(
        advs,
        pages="PARAM",
        row_groups="AVISIT",
        levels={"AVISIT": "AVISITN"},
    )
    .add_summary("AVAL", stats=["n", "mean (sd)"])
    .title("Vital signs by visit", "{PARAM}")
)
```

A file from `.save()` then has one page for each test, or [one file for each
test](files.md#one-file-for-each-page-value).

## Show the value and the change from baseline

Name both variables, one below the other:

```python
(
    safety.table(
        advs,
        where={"PARAMCD": "SYSBP"},
        row_groups="AVISIT",
        levels={"AVISIT": "AVISITN"},
    )
    .add_summary("AVAL", "CHG", stats=["n", "mean (sd)"])
)
```

The change from baseline must be a variable of your data. The package does not calculate it, because the
definition of baseline is part of the analysis plan.

To show the two side by side, write `variables_in_columns=True`. The example
[Change beside the value](../examples/lab-change-beside.md) prints a whole laboratory table in this way:

```python
(
    safety.table(
        advs,
        where={"PARAMCD": ["SYSBP", "DIABP"]},
        columns="TRT01A",
        variables_in_columns=True,
        row_groups=["PARAM", "AVISIT"],
        levels={"AVISIT": "AVISITN"},
        labels={"CHG": "Change"},
    )
    .add_summary("AVAL", "CHG", stats="mean (sd)")
)
```

| You write | Shown in columns |
|---|---|
| `columns="TRT01A"` | The treatments |
| `columns="TRT01A", variables_in_columns=True` | The value and the change, within each treatment |
| `columns="TRT01A", stats_in_columns=True` | The statistics, within each treatment |
| `stats_in_columns=True`, and the treatment in `row_groups` | The statistics only |

## Show the statistics in columns

With `stats_in_columns=True` and the treatment in `row_groups`, the treatments stand in the rows:

```python
(
    safety.table(
        advs,
        where={"PARAMCD": ["SYSBP", "DIABP"], "AVISIT": ["Baseline", "Week 24"]},
        stats_in_columns=True,
        row_groups=["PARAM", "TRT01A", "AVISIT"],
        layout="tabular",
    )
    .add_summary("AVAL", stats=["n", "mean", "sd", "median", "min", "max"])
    .row_labels(header="Visit")
)
```

`layout="tabular"` gives each row group a column of its own. To add a block for all treatments
together, give it a name in `levels`: [the complete example](../examples/vital-statistics.md).

## Compare with placebo at each visit

```python
visits = safety.table(
    advs,
    where={"PARAMCD": "SYSBP", "AVISITN": ">1", "CHG": "not missing"},
    row_groups="AVISIT",
    levels={"AVISIT": "AVISITN"},
).add_summary("CHG", stats="mean (sd)")

visits.add_comparison("difference (ci)", "p-value", reference="Placebo")
```

Each visit has its own p-value. The change usually depends on the value at baseline. `covariates` adds it to
a linear model for each visit (ANCOVA):

```python
visits.add_comparison(
    "adjusted mean (se)",
    "difference (ci)",
    "p-value",
    reference="Placebo",
    covariates=["BASE"],
)
```

Both tables use only the subjects with a value at the visit. A mixed model for repeated measures (MMRM)
analyzes all visits of a test together, so subjects who leave early still contribute the visits they had:
see [Models](models.md).

## Count categories at each visit

For a variable with text, use `add_count`. `denominator="with_value"` takes the subjects with a result at
the visit as 100%. Here each subject has an ECG finding, and its change from baseline:

```python
adegint = pd.read_csv("data/adegint.csv")
(
    safety.table(
        adegint,
        where={"AVISIT": ["Baseline", "Week 24"]},
        row_groups="AVISIT",
        denominator="with_value",
        levels={
            "AVALC": [
                "Normal",
                "Abnormal, not clinically significant",
                "Abnormal, clinically significant",
            ],
            "CHGCAT": ["Worse", "No change", "Better"],
        },
        labels={"AVALC": "Finding", "CHGCAT": "Change of the finding"},
    ).add_count("AVALC", "CHGCAT")
)
```

[The complete example](../examples/ecg-findings.md) also has the worst finding on treatment.

## Use it for an article

Any repeated measurement works. This example has 50 chicks on four diets, weighed on 12 days. The data
have no separate file for the chicks, so start with `ts.table` and name the chick in `id`:

```python
chicks = pd.read_csv("data/chicks.csv")
(
    ts.table(
        chicks,
        id="chick",
        where={"day": [0, 6, 12, 18]},
        columns="diet",
        row_groups="day",
        labels={"weight": "Weight (g)", "diet": "Diet", "day": "Day"},
    )
    .add_summary("weight", stats=["n", "mean (sd)"])
)
```

## Several rows for one visit

If a subject has two rows for the same visit, the package does not choose one of them. It stops with a
message:

=== "pandas"

    ```python
    twice = pd.concat([chicks, chicks.query("chick == 1 and day == 6")])
    ```

=== "Polars"

    ```python
    twice = pl.concat([chicks, chicks.filter(chick=1, day=6)])
    ```

```{.python .error}
ts.table(twice, id="chick", columns="diet", row_groups="day").add_summary("weight")
```

- The rows are different tests: choose one in `where`, or name the variable in `row_groups` or `pages`.
- The rows are time points within the visit: name both variables, for example `row_groups=["AVISIT", "ATPT"]`.
- One of the rows is for the analysis: choose it with `where`, for example `where={"ANL01FL": "Y"}`.

## All arguments

- [`table`](../reference/table.md): `row_groups`, `pages` and `columns`
- [`add_summary`](../reference/table/add_summary.md): the statistics
- [`add_comparison`](../reference/table/add_comparison.md): differences and p-values
